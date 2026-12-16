import re
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar
from urllib.parse import urlparse

from lib_ai.agent.utils.ai_message.ai_message import AIMessage
from lib_ai.model.llm.llm import Llm
from lib_ai.model.structured_llm.structured_llm import StructuredLlm
from lib_model.chat.message.constants import MessageRole
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger

from lib_quant.market.constants import (
    ExtractionTier,
    SemanticBlockType,
    ValidationSeverity,
)
from lib_quant.market.models.extractor.base_extractor import (
    BaseExtractor,
    ExtractionResult,
)
from lib_quant.market.models.mapping_rule.mapping_rule import MappingRule
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_quant.market.models.semantic_block.semantic_block import DistilledDocument

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

_WS_NORM_RE = re.compile(r"\s+")

class LearnedTableMapping(BaseModel):
    block_id: str = Field(
        description="block_id of the TABLE block the records came from"
    )
    field_map: dict[str, str] = Field(
        description="Canonical field name -> exact source column header"
    )

class LlmExtractionOutput(BaseModel):
    records: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Extracted market records, one object per instrument",
    )
    learned_table_mapping: LearnedTableMapping | None = Field(
        default=None,
        description="Column mapping if all records came from a single table block",
    )

LlmPromptRunner = Callable[[str, str], Awaitable[LlmExtractionOutput | dict[str, Any]]]

class LlmExtractor(BaseExtractor):
    """
    Autonomous AI structured extractor backed by `lib_ai.StructuredLlm` (or an
    injected `prompt_runner` returning the same schema, for testing/custom providers).

    Guarantees deterministic trustworthiness via three safeguards:
    1. Receives ONLY distilled `SemanticBlock`s (tables/JSON/snippets), never MB HTML.
    2. Requires verbatim `raw_evidence` per record and deterministically verifies that
       evidence or numeric tokens exist in the source text (anti-hallucination gate).
    3. Passes every extracted field through `spec.build_and_validate()` and optionally
       synthesizes a `MappingRule` for deterministic future extractions.
    """

    llm: Llm | None = Field(default=None)
    prompt_runner: LlmPromptRunner | None = Field(default=None)
    max_context_chars: int = Field(default=12_000)
    verify_evidence: bool = Field(default=True)

    async def _invoke(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> LlmExtractionOutput | None:
        """Run the extraction prompt; None when no LLM credentials are available."""
        if self.prompt_runner is not None:
            result = await self.prompt_runner(system_prompt, user_prompt)
            return LlmExtractionOutput.model_validate(result)

        llm = self.llm or Llm(temperature=0.0)
        try:
            if not llm.has_credentials:
                return None
            return await StructuredLlm(llm=llm).run(
                [
                    AIMessage(role=MessageRole.SYSTEM, text=system_prompt),
                    AIMessage(role=MessageRole.USER, text=user_prompt),
                ],
                LlmExtractionOutput,
            )
        finally:
            if self.llm is None:
                await llm.aclose()

    async def extract(
        self,
        doc: DistilledDocument,
        spec: BaseMarketSpec[TRecord],
        *,
        source_name: str,
        static_hints: dict[str, str] | None = None,
    ) -> ExtractionResult[TRecord]:
        if not doc.blocks or doc.is_unhydrated_shell:
            return ExtractionResult()

        distilled_context = doc.to_llm_context(max_total_chars=self.max_context_chars)
        hints = dict(static_hints or {})

        system_prompt = (
            "You are a precision quantitative market-data extraction engine.\n"
            "Extract ONLY values explicitly present in the provided document blocks. "
            "NEVER guess, interpolate, or fabricate numbers or dates.\n"
            f"\nTarget keys requested: {spec.target_keys}\n"
            f"Static context hints: {hints}\n\n"
            f"{spec.llm_schema_description}"
        )

        try:
            output = await self._invoke(system_prompt, distilled_context)
        except Exception as exc:
            logger.warn("LlmExtractor failed on %s: %s", doc.url, exc)
            return ExtractionResult(
                issues=[
                    ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="LLM_INVOCATION_ERROR",
                        message=f"LLM extraction failed: {type(exc).__name__}: {exc}",
                    )
                ]
            )

        if output is None:
            return ExtractionResult(
                issues=[
                    ValidationIssue(
                        severity=ValidationSeverity.INFO,
                        code="LLM_NOT_CONFIGURED",
                        message=(
                            "Skipped AI extraction fallback (no LLM credentials or "
                            "prompt_runner configured)"
                        ),
                    )
                ]
            )

        norm_doc_text = _WS_NORM_RE.sub(" ", distilled_context).lower()
        records: list[TRecord] = []
        issues: list[ValidationIssue] = []
        seen_keys: set[str] = set()

        for item in output.records:
            merged_item = {**hints, **item}
            rec_label = merged_item.get("tenor") or merged_item.get("rate_type")
            if self.verify_evidence and not self._check_grounding(
                merged_item, norm_doc_text
            ):
                issues.append(
                    ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="LLM_UNGROUNDED_RECORD",
                        message=f"Rejected ungrounded LLM record: {rec_label}",
                    )
                )
                continue

            rec = spec.build_and_validate(
                merged_item,
                source_name=source_name,
                source_url=doc.url,
                context_date=doc.context_date,
            )
            if rec is not None and spec.is_record_usable(rec):
                if rec.record_key not in seen_keys:
                    seen_keys.add(rec.record_key)
                    records.append(rec)

        learned_rule = self._build_synthesized_rule(
            output.learned_table_mapping,
            doc=doc,
            spec=spec,
            hints=hints,
        )

        return ExtractionResult(
            records=records,
            tier=ExtractionTier.LLM_EXTRACTED if records else None,
            learned_rule=learned_rule if records else None,
            issues=issues,
        )

    @staticmethod
    def _check_grounding(item: dict[str, Any], norm_doc_text: str) -> bool:
        evidence = str(item.get("raw_evidence") or "").strip()
        if evidence:
            norm_ev = _WS_NORM_RE.sub(" ", evidence).lower()
            return len(norm_ev) >= 2 and norm_ev in norm_doc_text

        for num_field in ("yield_rate", "price", "rate"):
            val = item.get(num_field)
            if val is not None:
                token = str(val).replace("%", "").strip().lower()
                if len(token) >= 3 and re.search(
                    rf"(?<![0-9.]){re.escape(token)}(?![0-9])",
                    norm_doc_text,
                ):
                    return True
        return False

    @staticmethod
    def _build_synthesized_rule(
        mapping: LearnedTableMapping | None,
        *,
        doc: DistilledDocument,
        spec: BaseMarketSpec[Any],
        hints: dict[str, str],
    ) -> MappingRule | None:
        if mapping is None or not mapping.field_map:
            return None

        table_blocks = [
            b for b in doc.blocks if b.block_type == SemanticBlockType.TABLE
        ]
        for idx, blk in enumerate(table_blocks):
            if blk.block_id == mapping.block_id:
                return MappingRule(
                    domain=spec.domain,
                    host=urlparse(doc.url).netloc.lower() or doc.url,
                    layout_fingerprint=doc.layout_fingerprint,
                    block_type=SemanticBlockType.TABLE,
                    block_index=idx,
                    field_map={k: v for k, v in mapping.field_map.items() if v},
                    static_values=hints,
                )
        return None
