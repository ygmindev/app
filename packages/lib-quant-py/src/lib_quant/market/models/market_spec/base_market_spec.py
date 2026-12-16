import re
from typing import Any, Generic, TypeVar

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import (
    MarketDomain,
    ValidationSeverity,
)
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.provenance.provenance import FieldProvenance

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

class BaseMarketSpec(BaseModel, Generic[TRecord]):
    """
    Domain contract for a market data family (e.g., US Treasurys, SOFR, Swaps, FX).

    To extend the collection agent to any new asset class, subclass `BaseMarketRecord`
    and `BaseMarketSpec` without writing any site-specific web scraping logic.
    """

    domain: MarketDomain
    target_keys: list[str] = Field(default_factory=list)
    required_fields: tuple[str, ...] = Field(default=())
    desired_fields: tuple[str, ...] = Field(default=("as_of_date",))
    discrepancy_tolerance: float = Field(default=0.0025)
    as_of_tolerance_days: int = Field(default=0)
    excluded_keywords: tuple[str, ...] = Field(default=())

    @property
    def record_cls(self) -> type[TRecord]:
        return BaseMarketRecord

    @property
    def primary_field(self) -> str:
        """Record field holding the headline quote (fills unlabeled value columns)."""
        return "rate"

    def is_context_relevant(self, text: Any) -> bool:
        """False when a block title or row label names a product outside this spec."""
        if text is None:
            return True
        label = str(text)
        return not any(
            re.search(rf"\b{re.escape(keyword)}", label, re.IGNORECASE)
            for keyword in self.excluded_keywords
        )

    @property
    def field_synonyms(self) -> dict[str, tuple[str, ...]]:
        """Map canonical field names -> lowercase header/JSON-key synonyms."""
        raise NotImplementedError

    @property
    def signal_keywords(self) -> tuple[str, ...]:
        """Domain keywords used by DocumentDistiller to rank semantic blocks."""
        raise NotImplementedError

    @property
    def llm_schema_description(self) -> str:
        """Concise schema specification injected into LlmExtractor when needed."""
        raise NotImplementedError

    def normalize_key(self, raw_key: Any) -> str | None:
        raise NotImplementedError

    def build_and_validate(
        self,
        raw_item: dict[str, Any],
        *,
        source_name: str,
        source_url: str,
        context_date: Any = None,
    ) -> TRecord | None:
        """
        Deterministically parse raw string/number dict into a typed `TRecord`,
        attach per-field `FieldProvenance`, and run domain/quant validation checks.
        Returns `None` if the record has fatal validation errors or lacks identity.
        """
        raise NotImplementedError

    def primary_metric(self, record: TRecord) -> float | None:
        return None

    def is_record_complete(self, record: TRecord) -> bool:
        return len(record.missing_fields(self.desired_fields)) == 0

    def is_record_usable(self, record: TRecord) -> bool:
        """
        Error-free, with every required field and an `as_of_date`: a quote that
        can't be placed on a day can't go into a daily history.
        """
        if record.as_of_date is None:
            return False
        has_error = any(
            issue.severity == ValidationSeverity.ERROR for issue in record.issues
        )
        if has_error:
            return False
        return len(record.missing_fields(self.required_fields)) == 0

    @staticmethod
    def _make_provenance(
        *,
        raw_val: Any,
        source_name: str,
        source_url: str,
    ) -> FieldProvenance:
        return FieldProvenance(
            source_name=source_name,
            source_url=source_url,
            raw_value=None if raw_val is None else str(raw_val),
        )
