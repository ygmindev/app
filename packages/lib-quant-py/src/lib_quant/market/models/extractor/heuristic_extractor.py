import re
from typing import Any

from lib_quant.datetime.utils.date_parser.date_parser import DateParser
from lib_quant.market.constants import ExtractionTier, SemanticBlockType
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.extractor.base_extractor import (
    BaseExtractor,
    ExtractionResult,
)
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.semantic_block.semantic_block import (
    DistilledDocument,
    SemanticBlock,
)

_DATE_SUFFIX_RE = re.compile(
    r"(?:as\s+of.*$|\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})",
    re.IGNORECASE,
)


def _normalize_header_token(header: str) -> str:
    stripped = _DATE_SUFFIX_RE.sub("", header)
    return re.sub(r"[^a-zA-Z0-9]+", "_", stripped).strip("_").lower()


def _candidates(canonical: str, syn_list: tuple[str, ...]) -> tuple[str, ...]:
    """The canonical field name is always the first candidate, then its synonyms."""
    return (canonical, *(s for s in syn_list if s != canonical))


class HeuristicExtractor(BaseExtractor):
    """
    Universal zero-configuration semantic extractor.

    Automatically maps HTML tables, JSON/XML feeds, embedded `<script>` JSON state,
    wide-format curve rows, and single-quote KV blocks onto any `Dataset`
    using normalized synonym scoring + deterministic domain validation.
    """

    async def extract(
        self,
        doc: DistilledDocument,
        dataset: Dataset,
        *,
        source_name: str,
    ) -> ExtractionResult:
        ranked_blocks = sorted(doc.blocks, key=lambda b: b.signal_score, reverse=True)

        best_records: dict[str, MarketRecord] = {}
        best_tier: ExtractionTier | None = None

        for blk in ranked_blocks:
            if blk.block_type == SemanticBlockType.TEXT_SNIPPET:
                continue
            if not dataset.is_context_relevant(blk.title):
                continue

            ctx_date = blk.context_date or doc.context_date

            if blk.block_type == SemanticBlockType.TABLE:
                recs = self._extract_from_table(doc, blk, dataset, source_name, ctx_date)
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
                recs = self._extract_from_records(doc, blk, dataset, source_name, ctx_date)
            elif blk.block_type == SemanticBlockType.KEY_VALUE:
                tier = ExtractionTier.DETERMINISTIC_KV
                recs = self._extract_from_kv(doc, blk, dataset, source_name, ctx_date)
            else:
                continue

            if recs:
                if best_tier is None:
                    best_tier = tier
                for r in recs:
                    if r.record_key not in best_records:
                        best_records[r.record_key] = r
                    else:
                        merged, _ = best_records[r.record_key].merge_missing_from(
                            r,
                            fields=dataset.mergeable_fields,
                        )
                        best_records[r.record_key] = merged

        return ExtractionResult(
            records=list(best_records.values()),
            tier=best_tier,
        )

    def _match_field_map(
        self,
        source_columns: list[str],
        synonyms: dict[str, tuple[str, ...]],
    ) -> dict[str, str]:
        """Map canonical field -> best matching source header/key."""
        norm_cols = [(raw, _normalize_header_token(raw)) for raw in source_columns]
        used_raw: set[str] = set()
        mapping: dict[str, str] = {}

        for canonical, syn_list in synonyms.items():
            norm_syns = [_normalize_header_token(s) for s in _candidates(canonical, syn_list)]
            for syn in norm_syns:
                matched_raw = next(
                    (raw for raw, ncol in norm_cols if raw not in used_raw and ncol == syn),
                    None,
                )
                if matched_raw is not None:
                    mapping[canonical] = matched_raw
                    used_raw.add(matched_raw)
                    break

        for canonical, syn_list in synonyms.items():
            if canonical in mapping:
                continue
            norm_syns = [
                _normalize_header_token(s) for s in _candidates(canonical, syn_list) if len(s) >= 3
            ]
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
            norm_syns = [
                _normalize_header_token(s) for s in _candidates(canonical, syn_list) if len(s) >= 4
            ]
            for syn in norm_syns:
                matched_raw = next(
                    (
                        raw
                        for raw, ncol in norm_cols
                        if raw not in used_raw and ncol and syn in ncol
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
        dataset: Dataset,
        source_name: str,
        ctx_date: Any,
    ) -> list[MarketRecord]:
        if not blk.rows:
            return []

        synonyms = dataset.field_synonyms
        key_field = next(iter(synonyms.keys()))
        field_map = self._match_field_map(blk.headers, synonyms)
        col_by_hdr = {h: idx for idx, h in enumerate(blk.headers)}

        if key_field not in field_map and blk.rows:
            col0_hits = sum(
                1 for r in blk.rows[:10] if r and dataset.normalize_key(r[0]) is not None
            )
            if col0_hits >= 1:
                hdr0 = blk.headers[0] if blk.headers and blk.headers[0] else "__col_0"
                field_map[key_field] = hdr0
                col_by_hdr[hdr0] = 0

        if dataset.primary_field not in field_map:
            latest = DateParser.latest_dated_column(blk.headers)
            if latest is not None:
                field_map[dataset.primary_field] = blk.headers[latest[0]]
                col_by_hdr[blk.headers[latest[0]]] = latest[0]

        records: list[MarketRecord] = []
        seen: set[str] = set()
        for row in blk.rows:
            item: dict[str, Any] = {}
            for canonical, src_hdr in field_map.items():
                col_idx = col_by_hdr.get(src_hdr)
                if col_idx is not None and 0 <= col_idx < len(row):
                    item[canonical] = row[col_idx]

            rec = dataset.build_and_validate(
                item,
                source_name=source_name,
                source_url=doc.url,
                context_date=ctx_date,
            )
            if rec is not None and dataset.is_record_valid(rec):
                if rec.record_key not in seen:
                    seen.add(rec.record_key)
                    records.append(rec)

        return records

    def _extract_from_records(
        self,
        doc: DistilledDocument,
        blk: SemanticBlock,
        dataset: Dataset,
        source_name: str,
        ctx_date: Any,
    ) -> list[MarketRecord]:
        if not blk.records:
            return []

        all_keys: list[str] = []
        seen_k: set[str] = set()
        for r in blk.records[:10]:
            for k in r:
                if k not in seen_k:
                    seen_k.add(k)
                    all_keys.append(k)

        synonyms = dataset.field_synonyms
        field_map = self._match_field_map(all_keys, synonyms)

        records_by_key: dict[str, MarketRecord] = {}

        for raw_rec in blk.records:
            item: dict[str, Any] = {}
            for canonical, src_key in field_map.items():
                if src_key in raw_rec:
                    item[canonical] = raw_rec[src_key]

            rec = dataset.build_and_validate(
                item,
                source_name=source_name,
                source_url=doc.url,
                context_date=ctx_date,
            )
            if rec is not None and dataset.is_record_valid(rec):
                if rec.record_key not in records_by_key:
                    records_by_key[rec.record_key] = rec

            wide_key_cols: dict[str, str] = {}
            for k in raw_rec:
                norm_k = dataset.normalize_key(k)
                if norm_k is not None and (
                    not dataset.target_keys or norm_k in dataset.target_keys
                ):
                    wide_key_cols[norm_k] = k

            if wide_key_cols:
                row_date = (
                    raw_rec.get(field_map["as_of_date"]) if "as_of_date" in field_map else ctx_date
                )
                primary_val_field = dataset.primary_field
                for key_id, src_col in wide_key_cols.items():
                    if key_id in records_by_key:
                        continue
                    val = raw_rec.get(src_col)
                    if val is None:
                        continue
                    w_item: dict[str, Any] = {
                        "record_key": key_id,
                        primary_val_field: val,
                        "as_of_date": row_date,
                    }
                    w_rec = dataset.build_and_validate(
                        w_item,
                        source_name=source_name,
                        source_url=doc.url,
                        context_date=ctx_date,
                    )
                    if w_rec is not None and dataset.is_record_valid(w_rec):
                        records_by_key[w_rec.record_key] = w_rec

        return list(records_by_key.values())

    def _extract_from_kv(
        self,
        doc: DistilledDocument,
        blk: SemanticBlock,
        dataset: Dataset,
        source_name: str,
        ctx_date: Any,
    ) -> list[MarketRecord]:
        if not blk.kv_pairs:
            return []

        field_map = self._match_field_map(list(blk.kv_pairs.keys()), dataset.field_synonyms)
        item: dict[str, Any] = {}
        if "record_key" not in item and doc.page_title:
            inferred = dataset.normalize_key(doc.page_title)
            if inferred:
                item["record_key"] = inferred

        for canonical, src_key in field_map.items():
            item[canonical] = blk.kv_pairs[src_key]

        rec = dataset.build_and_validate(
            item,
            source_name=source_name,
            source_url=doc.url,
            context_date=ctx_date,
        )
        if rec is None or not dataset.is_record_valid(rec):
            return []

        return [rec]
