import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from lib_ai.model.llm.llm import Llm
from lib_ai.model.llm_chargeable.llm_chargeable import LlmChargeable
from lib_ai.model.structured_llm.structured_llm import StructuredLlm
from lib_quant.market.constants import (
    ExtractionTier,
    SemanticBlockType,
    ValidationSeverity,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.extractor.base_extractor import (
    BaseExtractor,
    ExtractionResult,
)
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_quant.market.models.semantic_block.semantic_block import DistilledDocument, SemanticBlock
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger

_WS_NORM_RE = re.compile(r"\s+")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
_MAX_CONTEXT_CHARS = 12_000
# Reasoning models spend part of this before they answer; 4096 truncated real pages.
_MAX_OUTPUT_TOKENS = 16_384


class LlmExtractionOutput(BaseModel):
    records: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Extracted market records, one object per instrument",
    )


class LlmExtractor(LlmChargeable, BaseExtractor):
    """
    Autonomous AI structured extractor backed by `lib_ai.StructuredLlm`.

    Guarantees deterministic trustworthiness via four safeguards:
    1. Receives ONLY distilled `SemanticBlock`s (tables/JSON/snippets), never MB HTML.
    2. Requires verbatim `raw_evidence` per record and deterministically verifies that
       evidence or numeric tokens exist in the source text (anti-hallucination gate).
    3. Hides blocks about other products (`dataset.is_context_relevant`), and rejects records
       whose evidence names one or does not contain the extracted value.
    4. Passes every extracted field through `dataset.build_and_validate()`.
    """

    llm: Llm | StructuredLlm | None = Field(
        default_factory=lambda: Llm(max_tokens=_MAX_OUTPUT_TOKENS)
    )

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
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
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

        relevant = self._relevant_blocks(doc, dataset)
        if not relevant:
            return ExtractionResult()
        distilled_context = doc.clone(blocks=relevant).to_llm_context(
            max_total_chars=_MAX_CONTEXT_CHARS
        )

        system_prompt = (
            "You are a precision quantitative market-data extraction engine.\n"
            "Extract ONLY values explicitly present in the provided document blocks. "
            "NEVER guess, interpolate, or fabricate numbers or dates.\n"
            "When a table has several value columns, use ONLY the current one (its header is "
            "the latest date), never yesterday, change, last week, month or year columns. "
            "For a table row, `raw_evidence` is the whole row.\n"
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
            if not self._check_grounding(
                item, norm_doc_text, dataset.required_fields
            ) or not self._is_evidence_consistent(item, dataset):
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
    def _relevant_blocks(doc: DistilledDocument, dataset: Dataset) -> list[SemanticBlock]:
        """
        Blocks and table rows about this dataset. Text snippets repeat the tables as plain
        text, so they are dropped when something was hidden, unless they are all that is left.
        """
        blocks: list[SemanticBlock] = []
        is_hidden = False
        for block in doc.blocks:
            if not dataset.is_context_relevant(block.title):
                is_hidden = True
                continue
            rows = [row for row in block.rows if not row or dataset.is_context_relevant(row[0])]
            is_hidden = is_hidden or len(rows) != len(block.rows)
            if rows or not block.rows:
                blocks.append(block.clone(rows=rows))
        structured = [b for b in blocks if b.block_type != SemanticBlockType.TEXT_SNIPPET]
        return structured if is_hidden and any(b.rows for b in structured) else blocks

    @staticmethod
    def _is_evidence_consistent(item: dict[str, Any], dataset: Dataset) -> bool:
        """False when the quoted text is about another product or lacks the value."""
        evidence = str(item.get("raw_evidence") or "")
        if not evidence:
            return True
        if not dataset.is_context_relevant(evidence):
            return False
        quoted = {float(number) for number in _NUMBER_RE.findall(evidence)}
        values = [item.get(field) for field in dataset.required_fields]
        return all(
            {float(number) for number in _NUMBER_RE.findall(str(value))} <= quoted
            for value in values
            if value is not None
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
