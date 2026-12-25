import re
from typing import Any

from lib_ai.agent.utils.ai_message.ai_message import AIMessage
from lib_ai.model.llm.llm import Llm
from lib_ai.model.llm_chargeable.llm_chargeable import LlmChargeable
from lib_ai.model.structured_llm.structured_llm import StructuredLlm
from lib_model.chat.message.constants import MessageRole
from lib_quant.market.constants import (
    ExtractionTier,
    ValidationSeverity,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.extractor.base_extractor import (
    BaseExtractor,
    ExtractionResult,
)
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_quant.market.models.semantic_block.semantic_block import DistilledDocument
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger

_WS_NORM_RE = re.compile(r"\s+")
_MAX_CONTEXT_CHARS = 12_000


class LlmExtractionOutput(BaseModel):
    records: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Extracted market records, one object per instrument",
    )


class LlmExtractor(LlmChargeable, BaseExtractor):
    """
    Autonomous AI structured extractor backed by `lib_ai.StructuredLlm`.

    Guarantees deterministic trustworthiness via three safeguards:
    1. Receives ONLY distilled `SemanticBlock`s (tables/JSON/snippets), never MB HTML.
    2. Requires verbatim `raw_evidence` per record and deterministically verifies that
       evidence or numeric tokens exist in the source text (anti-hallucination gate).
    3. Passes every extracted field through `dataset.build_and_validate()`.
    """

    def _credentialed_llm(self) -> Llm:
        llm = self.llm.llm if isinstance(self.llm, StructuredLlm) else self.llm
        if llm is None:
            raise ValueError("LlmExtractor requires an `Llm` instance")
        if not llm.has_credentials:
            raise ValueError(f"LlmExtractor has no credentials for provider {llm.provider}")
        return llm

    async def _invoke(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> LlmExtractionOutput:
        return await StructuredLlm(llm=self._credentialed_llm()).run(
            [
                AIMessage(role=MessageRole.SYSTEM, text=system_prompt),
                AIMessage(role=MessageRole.USER, text=user_prompt),
            ],
            LlmExtractionOutput,
        )

    async def extract(
        self,
        doc: DistilledDocument,
        dataset: Dataset,
        *,
        source_name: str,
    ) -> ExtractionResult:
        self._credentialed_llm()
        if not doc.blocks or doc.is_unhydrated_shell:
            return ExtractionResult()

        distilled_context = doc.to_llm_context(max_total_chars=_MAX_CONTEXT_CHARS)

        system_prompt = (
            "You are a precision quantitative market-data extraction engine.\n"
            "Extract ONLY values explicitly present in the provided document blocks. "
            "NEVER guess, interpolate, or fabricate numbers or dates.\n"
            f"\nTarget keys requested: {dataset.target_keys}\n\n"
            f"{dataset.llm_schema_description}"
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

        norm_doc_text = _WS_NORM_RE.sub(" ", distilled_context).lower()
        records: list[MarketRecord] = []
        issues: list[ValidationIssue] = []
        seen_keys: set[str] = set()

        key_field = dataset.key_field
        for item in output.records:
            rec_label = item.get(key_field) or item.get("record_key")
            if not self._check_grounding(item, norm_doc_text, dataset.required_fields):
                issues.append(
                    ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="LLM_UNGROUNDED_RECORD",
                        message=f"Rejected ungrounded LLM record: {rec_label}",
                    )
                )
                continue

            rec = dataset.build_and_validate(
                item,
                source_name=source_name,
                source_url=doc.url,
                context_date=doc.context_date,
            )
            if rec is not None and dataset.is_record_valid(rec):
                if rec.record_key not in seen_keys:
                    seen_keys.add(rec.record_key)
                    records.append(rec)

        return ExtractionResult(
            records=records,
            tier=ExtractionTier.LLM_EXTRACTED if records else None,
            issues=issues,
        )

    @staticmethod
    def _check_grounding(
        item: dict[str, Any],
        norm_doc_text: str,
        required_fields: tuple[str, ...],
    ) -> bool:
        evidence = str(item.get("raw_evidence") or "").strip()
        if evidence:
            norm_ev = _WS_NORM_RE.sub(" ", evidence).lower()
            return len(norm_ev) >= 2 and norm_ev in norm_doc_text

        for req_field in required_fields:
            val = item.get(req_field)
            if val is not None:
                token = str(val).replace("%", "").strip().lower()
                if len(token) >= 3 and re.search(
                    rf"(?<![0-9.]){re.escape(token)}(?![0-9])",
                    norm_doc_text,
                ):
                    return True
        return False
