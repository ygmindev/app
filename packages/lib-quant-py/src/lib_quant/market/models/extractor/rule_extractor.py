import re
from typing import Any, TypeVar

from lib_quant.market.constants import ExtractionTier, SemanticBlockType
from lib_quant.market.models.extractor.base_extractor import (
    BaseExtractor,
    ExtractionResult,
)
from lib_quant.market.models.mapping_rule.mapping_rule import MappingRule, RuleCache
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.semantic_block.semantic_block import (
    DistilledDocument,
    SemanticBlock,
)
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser
from lib_shared.core.utils.field.field import Field

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

LATEST_DATED_COLUMN = "__latest_dated_col"

_DATE_SUFFIX_RE = re.compile(
    r"(?:as\s+of.*$|\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})",
    re.IGNORECASE,
)


def normalize_header_token(header: str) -> str:
    stripped = _DATE_SUFFIX_RE.sub("", header)
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", stripped).strip("_").lower()
    return cleaned


class RuleExtractor(BaseExtractor):
    """Deterministic <1ms extractor driven by layout-fingerprinted `MappingRule`s."""

    rule_cache: RuleCache = Field(default_factory=RuleCache)

    async def extract(
        self,
        doc: DistilledDocument,
        spec: BaseMarketSpec[TRecord],
        *,
        source_name: str,
        static_hints: dict[str, str] | None = None,
    ) -> ExtractionResult[TRecord]:
        rule = self.rule_cache.get(spec.domain, doc.url, doc.layout_fingerprint)
        if rule is None:
            return ExtractionResult()

        matching_blocks = [b for b in doc.blocks if b.block_type == rule.block_type]
        if not matching_blocks:
            return ExtractionResult()

        blk = (
            matching_blocks[rule.block_index]
            if rule.block_index < len(matching_blocks)
            else matching_blocks[0]
        )
        raw_items = self._apply_rule_to_block(rule, blk, static_hints or {})
        ctx_date = blk.context_date or doc.context_date
        records: list[TRecord] = []
        seen_keys: set[str] = set()

        for item in raw_items:
            rec = spec.build_and_validate(
                item,
                source_name=source_name,
                source_url=doc.url,
                context_date=ctx_date,
            )
            if rec is not None and spec.is_record_usable(rec):
                if rec.record_key not in seen_keys:
                    seen_keys.add(rec.record_key)
                    records.append(rec)

        if not records:
            return ExtractionResult()

        return ExtractionResult(
            records=records,
            tier=ExtractionTier.CACHED_RULE,
        )

    @classmethod
    def _apply_rule_to_block(
        cls,
        rule: MappingRule,
        blk: SemanticBlock,
        static_hints: dict[str, str],
    ) -> list[dict[str, Any]]:
        base_static = {**rule.static_values, **static_hints}

        if blk.block_type == SemanticBlockType.TABLE:
            col_index_by_norm = {
                normalize_header_token(h): idx for idx, h in enumerate(blk.headers)
            }
            col_index_by_raw = {h: idx for idx, h in enumerate(blk.headers)}
            resolved_cols: dict[str, int] = {}
            for canonical_field, source_hdr in rule.field_map.items():
                if source_hdr == LATEST_DATED_COLUMN:
                    latest = FinancialParser.latest_dated_column(blk.headers)
                    if latest is not None:
                        resolved_cols[canonical_field] = latest[0]
                elif source_hdr in col_index_by_raw:
                    resolved_cols[canonical_field] = col_index_by_raw[source_hdr]
                else:
                    norm = normalize_header_token(source_hdr)
                    if norm in col_index_by_norm:
                        resolved_cols[canonical_field] = col_index_by_norm[norm]
                    elif source_hdr.startswith("__col_"):
                        resolved_cols[canonical_field] = int(source_hdr[6:])

            items: list[dict[str, Any]] = []
            for row in blk.rows:
                item: dict[str, Any] = dict(base_static)
                for canonical_field, col_idx in resolved_cols.items():
                    if 0 <= col_idx < len(row):
                        item[canonical_field] = row[col_idx]
                items.append(item)
            return items

        if blk.block_type in {
            SemanticBlockType.STRUCTURED_FEED,
            SemanticBlockType.SCRIPT_JSON,
        }:
            items = []
            for rec in blk.records:
                if rule.wide_key_map and rule.wide_value_field:
                    shared_date = None
                    if "as_of_date" in rule.field_map:
                        shared_date = rec.get(rule.field_map["as_of_date"])
                    for key_id, src_col in rule.wide_key_map.items():
                        if src_col in rec and rec[src_col] is not None:
                            w_item: dict[str, Any] = {
                                **base_static,
                                "record_key": key_id,
                                rule.wide_value_field: rec[src_col],
                            }
                            if shared_date is not None:
                                w_item["as_of_date"] = shared_date
                            items.append(w_item)
                else:
                    item = dict(base_static)
                    for canonical_field, src_key in rule.field_map.items():
                        if src_key in rec:
                            item[canonical_field] = rec[src_key]
                    items.append(item)
            return items

        if blk.block_type == SemanticBlockType.KEY_VALUE:
            item = dict(base_static)
            for canonical_field, src_key in rule.field_map.items():
                if src_key in blk.kv_pairs:
                    item[canonical_field] = blk.kv_pairs[src_key]
            return [item]

        return []
