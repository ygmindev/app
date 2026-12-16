import re
from typing import Any, TypeVar
from urllib.parse import urlparse

from lib_quant.market.constants import ExtractionTier, SemanticBlockType
from lib_quant.market.models.extractor.base_extractor import (
    BaseExtractor,
    ExtractionResult,
)
from lib_quant.market.models.extractor.rule_extractor import (
    LATEST_DATED_COLUMN,
    normalize_header_token,
)
from lib_quant.market.models.mapping_rule.mapping_rule import MappingRule
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.semantic_block.semantic_block import (
    DistilledDocument,
    SemanticBlock,
)
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

_COMBINED_PX_YLD_RE = re.compile(
    r"^\s*(?P<px>\d{2,3}(?:[-':]\d{1,2}\+?|\.\d+))\s*/\s*(?P<yld>[-+]?\d+\.\d+%?)\s*$"
)

class HeuristicExtractor(BaseExtractor):
    """
    Universal zero-configuration semantic extractor.

    Automatically maps HTML tables, JSON/XML feeds, embedded `<script>` JSON state,
    wide-format curve rows, and single-quote KV blocks onto any `BaseMarketSpec`
    using normalized synonym scoring + deterministic domain validation, and
    synthesizes a reusable `MappingRule` when a clean structural mapping is found.
    """

    async def extract(
        self,
        doc: DistilledDocument,
        spec: BaseMarketSpec[TRecord],
        *,
        source_name: str,
        static_hints: dict[str, str] | None = None,
    ) -> ExtractionResult[TRecord]:
        hints = dict(static_hints or {})
        ranked_blocks = sorted(doc.blocks, key=lambda b: b.signal_score, reverse=True)

        best_records: dict[str, TRecord] = {}
        best_tier: ExtractionTier | None = None
        learned_rule: MappingRule | None = None

        type_indices: dict[tuple[str, str], int] = {}
        per_type_counts: dict[str, int] = {}
        for b in doc.blocks:
            idx = per_type_counts.get(b.block_type, 0)
            type_indices[(b.block_type, b.block_id)] = idx
            per_type_counts[b.block_type] = idx + 1

        for blk in ranked_blocks:
            if blk.block_type == SemanticBlockType.TEXT_SNIPPET:
                continue
            if not spec.is_context_relevant(blk.title):
                continue

            blk_idx = type_indices.get((blk.block_type, blk.block_id), 0)
            ctx_date = blk.context_date or doc.context_date

            if blk.block_type == SemanticBlockType.TABLE:
                recs, rule = self._extract_from_table(
                    doc, blk, blk_idx, spec, source_name, ctx_date, hints
                )
                tier = ExtractionTier.DETERMINISTIC_TABLE
            elif blk.block_type in {
                SemanticBlockType.STRUCTURED_FEED,
                SemanticBlockType.SCRIPT_JSON,
            }:
                tier = (
                    ExtractionTier.DETERMINISTIC_FEED
                    if blk.block_type == SemanticBlockType.STRUCTURED_FEED
                    else ExtractionTier.DETERMINISTIC_SCRIPT_JSON
                )
                recs, rule = self._extract_from_records(
                    doc, blk, blk_idx, spec, source_name, ctx_date, hints
                )
            elif blk.block_type == SemanticBlockType.KEY_VALUE:
                tier = ExtractionTier.DETERMINISTIC_KV
                recs, rule = self._extract_from_kv(
                    doc, blk, blk_idx, spec, source_name, ctx_date, hints
                )
            else:
                continue

            if recs:
                if best_tier is None:
                    best_tier = tier
                if learned_rule is None and rule is not None:
                    learned_rule = rule
                for r in recs:
                    if r.record_key not in best_records:
                        best_records[r.record_key] = r
                    else:
                        merged, _ = best_records[r.record_key].merge_missing_from(r)
                        best_records[r.record_key] = merged

        return ExtractionResult(
            records=list(best_records.values()),
            tier=best_tier,
            learned_rule=learned_rule,
        )

    def _match_field_map(
        self,
        source_columns: list[str],
        synonyms: dict[str, tuple[str, ...]],
    ) -> dict[str, str]:
        """Map canonical field -> best matching source header/key."""
        norm_cols = [(raw, normalize_header_token(raw)) for raw in source_columns]
        used_raw: set[str] = set()
        mapping: dict[str, str] = {}

        for canonical, syn_list in synonyms.items():
            norm_syns = [normalize_header_token(s) for s in syn_list]
            for syn in norm_syns:
                matched_raw = next(
                    (
                        raw
                        for raw, ncol in norm_cols
                        if raw not in used_raw and ncol == syn
                    ),
                    None,
                )
                if matched_raw is not None:
                    mapping[canonical] = matched_raw
                    used_raw.add(matched_raw)
                    break

        for canonical, syn_list in synonyms.items():
            if canonical in mapping:
                continue
            norm_syns = [normalize_header_token(s) for s in syn_list if len(s) >= 3]
            for syn in norm_syns:
                matched_raw = next(
                    (
                        raw
                        for raw, ncol in norm_cols
                        if raw not in used_raw
                        and ncol
                        and (
                            ncol.startswith(f"{syn}_")
                            or ncol.endswith(f"_{syn}")
                            or f"_{syn}_" in f"_{ncol}_"
                        )
                        and not (
                            canonical in {"price", "yield_rate", "rate"}
                            and any(
                                bad in ncol
                                for bad in (
                                    "change",
                                    "chg",
                                    "prev",
                                    "high",
                                    "low",
                                    "open",
                                    "yrhi",
                                    "yrlo",
                                    "yest",
                                    "week",
                                    "month",
                                    "year",
                                    "ago",
                                    "prior",
                                )
                            )
                        )
                    ),
                    None,
                )
                if matched_raw is not None:
                    mapping[canonical] = matched_raw
                    used_raw.add(matched_raw)
                    break

        return mapping

    def _extract_from_table(
        self,
        doc: DistilledDocument,
        blk: SemanticBlock,
        blk_idx: int,
        spec: BaseMarketSpec[TRecord],
        source_name: str,
        ctx_date: Any,
        hints: dict[str, str],
    ) -> tuple[list[TRecord], MappingRule | None]:
        if not blk.rows:
            return [], None

        synonyms = spec.field_synonyms
        key_field = next(iter(synonyms.keys()))
        field_map = self._match_field_map(blk.headers, synonyms)
        col_by_hdr = {h: idx for idx, h in enumerate(blk.headers)}

        inferred_col0 = False
        if key_field not in field_map and blk.rows:
            col0_hits = sum(
                1 for r in blk.rows[:10] if r and spec.normalize_key(r[0]) is not None
            )
            if col0_hits >= 1:
                hdr0 = blk.headers[0] if blk.headers and blk.headers[0] else "__col_0"
                field_map[key_field] = hdr0
                col_by_hdr[hdr0] = 0
                inferred_col0 = True

        latest = None
        if spec.primary_field not in field_map:
            latest = FinancialParser.latest_dated_column(blk.headers)
            if latest is not None:
                field_map[spec.primary_field] = blk.headers[latest[0]]
                col_by_hdr[blk.headers[latest[0]]] = latest[0]

        records: list[TRecord] = []
        seen: set[str] = set()
        for row in blk.rows:
            item: dict[str, Any] = dict(hints)
            for canonical, src_hdr in field_map.items():
                col_idx = col_by_hdr.get(src_hdr)
                if col_idx is not None and 0 <= col_idx < len(row):
                    val = row[col_idx]
                    if canonical in {"price", "yield_rate"} and "/" in val:
                        comb = _COMBINED_PX_YLD_RE.match(val)
                        if comb:
                            item.setdefault("price", comb.group("px"))
                            item.setdefault("yield_rate", comb.group("yld"))
                            continue
                    item[canonical] = val

            rec = spec.build_and_validate(
                item,
                source_name=source_name,
                source_url=doc.url,
                context_date=ctx_date,
            )
            if rec is not None and spec.is_record_usable(rec):
                if rec.record_key not in seen:
                    seen.add(rec.record_key)
                    records.append(rec)

        rule: MappingRule | None = None
        if records and field_map:
            rule_fmap = dict(field_map)
            if inferred_col0 and blk.headers and not blk.headers[0]:
                rule_fmap[key_field] = "__col_0"
            if latest is not None:
                rule_fmap[spec.primary_field] = LATEST_DATED_COLUMN
            rule = MappingRule(
                domain=spec.domain,
                host=urlparse(doc.url).netloc.lower() or doc.url,
                layout_fingerprint=doc.layout_fingerprint,
                block_type=SemanticBlockType.TABLE,
                block_index=blk_idx,
                field_map=rule_fmap,
                static_values=hints,
            )
        return records, rule

    def _extract_from_records(
        self,
        doc: DistilledDocument,
        blk: SemanticBlock,
        blk_idx: int,
        spec: BaseMarketSpec[TRecord],
        source_name: str,
        ctx_date: Any,
        hints: dict[str, str],
    ) -> tuple[list[TRecord], MappingRule | None]:
        if not blk.records:
            return [], None

        all_keys: list[str] = []
        seen_k: set[str] = set()
        for r in blk.records[:10]:
            for k in r:
                if k not in seen_k:
                    seen_k.add(k)
                    all_keys.append(k)

        synonyms = spec.field_synonyms
        field_map = self._match_field_map(all_keys, synonyms)

        records_by_key: dict[str, TRecord] = {}

        for raw_rec in blk.records:
            item: dict[str, Any] = dict(hints)
            for canonical, src_key in field_map.items():
                if src_key in raw_rec:
                    item[canonical] = raw_rec[src_key]

            rec = spec.build_and_validate(
                item,
                source_name=source_name,
                source_url=doc.url,
                context_date=ctx_date,
            )
            if rec is not None and spec.is_record_usable(rec):
                if rec.record_key not in records_by_key:
                    records_by_key[rec.record_key] = rec

            wide_key_cols: dict[str, str] = {}
            for k in raw_rec:
                norm_k = spec.normalize_key(k)
                if norm_k is not None and (
                    not spec.target_keys or norm_k in spec.target_keys
                ):
                    wide_key_cols[norm_k] = k

            if wide_key_cols:
                row_date = (
                    raw_rec.get(field_map["as_of_date"])
                    if "as_of_date" in field_map
                    else ctx_date
                )
                primary_val_field = spec.primary_field
                for key_id, src_col in wide_key_cols.items():
                    if key_id in records_by_key:
                        continue
                    val = raw_rec.get(src_col)
                    if val is None:
                        continue
                    w_item: dict[str, Any] = {
                        **hints,
                        "record_key": key_id,
                        primary_val_field: val,
                        "as_of_date": row_date,
                    }
                    w_rec = spec.build_and_validate(
                        w_item,
                        source_name=source_name,
                        source_url=doc.url,
                        context_date=ctx_date,
                    )
                    if w_rec is not None and spec.is_record_usable(w_rec):
                        records_by_key[w_rec.record_key] = w_rec

        recs = list(records_by_key.values())
        rule: MappingRule | None = None
        if recs and field_map:
            wide_check: dict[str, str] = {}
            for k in all_keys:
                nk = spec.normalize_key(k)
                if nk is not None:
                    wide_check[nk] = k
            primary_val_field = spec.primary_field
            if len(wide_check) >= 3:
                rule = MappingRule(
                    domain=spec.domain,
                    host=urlparse(doc.url).netloc.lower() or doc.url,
                    layout_fingerprint=doc.layout_fingerprint,
                    block_type=blk.block_type,
                    block_index=blk_idx,
                    field_map=field_map,
                    static_values=hints,
                    wide_key_map=wide_check,
                    wide_value_field=primary_val_field,
                )
            elif not wide_check:
                rule = MappingRule(
                    domain=spec.domain,
                    host=urlparse(doc.url).netloc.lower() or doc.url,
                    layout_fingerprint=doc.layout_fingerprint,
                    block_type=blk.block_type,
                    block_index=blk_idx,
                    field_map=field_map,
                    static_values=hints,
                )
        return recs, rule

    def _extract_from_kv(
        self,
        doc: DistilledDocument,
        blk: SemanticBlock,
        blk_idx: int,
        spec: BaseMarketSpec[TRecord],
        source_name: str,
        ctx_date: Any,
        hints: dict[str, str],
    ) -> tuple[list[TRecord], MappingRule | None]:
        if not blk.kv_pairs:
            return [], None

        field_map = self._match_field_map(
            list(blk.kv_pairs.keys()), spec.field_synonyms
        )
        item: dict[str, Any] = dict(hints)
        if "record_key" not in item and doc.page_title:
            inferred = spec.normalize_key(doc.page_title)
            if inferred:
                item["record_key"] = inferred

        for canonical, src_key in field_map.items():
            item[canonical] = blk.kv_pairs[src_key]

        rec = spec.build_and_validate(
            item,
            source_name=source_name,
            source_url=doc.url,
            context_date=ctx_date,
        )
        if rec is None or not spec.is_record_usable(rec):
            return [], None

        rule = MappingRule(
            domain=spec.domain,
            host=urlparse(doc.url).netloc.lower() or doc.url,
            layout_fingerprint=doc.layout_fingerprint,
            block_type=SemanticBlockType.KEY_VALUE,
            block_index=blk_idx,
            field_map=field_map,
            static_values=hints,
        )
        return [rec], rule
