from typing import TypeVar

from lib_shared.core.utils.field.field import Field

from lib_quant.market.models.extractor.base_extractor import (
    BaseExtractor,
    ExtractionResult,
)
from lib_quant.market.models.extractor.heuristic_extractor import HeuristicExtractor
from lib_quant.market.models.extractor.llm_extractor import LlmExtractor
from lib_quant.market.models.extractor.rule_extractor import RuleExtractor
from lib_quant.market.models.mapping_rule.mapping_rule import RuleCache
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.semantic_block.semantic_block import DistilledDocument

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

class HybridExtractor(BaseExtractor):
    """
    3-Tier Hybrid AI + Deterministic Extractor with Self-Caching Layout Memory:

    1. `RuleExtractor`: Executes cached `MappingRule` in <1ms if `layout_fingerprint`
       matches a previously learned page skeleton.
    2. `HeuristicExtractor`: Universal zero-config schema/synonym matcher over tables,
       embedded `<script>` JSON, XML/JSON feeds, wide curves, and KV blocks.
    3. `LlmExtractor`: Autonomous AI fallback on distilled blocks when deterministic
       tiers yield 0 records or miss fields on irregular layouts—automatically
       caching any synthesized `MappingRule` into `RuleCache` for next time!
    """

    rule_cache: RuleCache = Field(default_factory=RuleCache)
    heuristic_extractor: HeuristicExtractor = Field(default_factory=HeuristicExtractor)
    llm_extractor: LlmExtractor = Field(default_factory=LlmExtractor)
    escalate_to_llm_on_partial: bool = Field(default=False)

    async def extract(
        self,
        doc: DistilledDocument,
        spec: BaseMarketSpec[TRecord],
        *,
        source_name: str,
        static_hints: dict[str, str] | None = None,
    ) -> ExtractionResult[TRecord]:
        rule_exec = RuleExtractor(rule_cache=self.rule_cache)
        cached_res = await rule_exec.extract(
            doc,
            spec,
            source_name=source_name,
            static_hints=static_hints,
        )
        if cached_res.records:
            return cached_res

        heur_res = await self.heuristic_extractor.extract(
            doc,
            spec,
            source_name=source_name,
            static_hints=static_hints,
        )
        if heur_res.learned_rule is not None:
            self.rule_cache.put(heur_res.learned_rule, url=doc.url)

        has_incomplete = any(not spec.is_record_complete(r) for r in heur_res.records)
        if heur_res.records and not (
            self.escalate_to_llm_on_partial and has_incomplete
        ):
            return heur_res

        llm_res = await self.llm_extractor.extract(
            doc,
            spec,
            source_name=source_name,
            static_hints=static_hints,
        )
        if llm_res.learned_rule is not None:
            self.rule_cache.put(llm_res.learned_rule, url=doc.url)

        if not heur_res.records:
            return llm_res

        merged_by_key = {r.record_key: r for r in heur_res.records}
        for llm_rec in llm_res.records:
            if llm_rec.record_key not in merged_by_key:
                merged_by_key[llm_rec.record_key] = llm_rec
            else:
                updated, _ = merged_by_key[llm_rec.record_key].merge_missing_from(
                    llm_rec
                )
                merged_by_key[llm_rec.record_key] = updated

        return ExtractionResult(
            records=list(merged_by_key.values()),
            tier=heur_res.tier or llm_res.tier,
            issues=[*heur_res.issues, *llm_res.issues],
        )
