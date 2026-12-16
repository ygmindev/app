from datetime import UTC, datetime

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import (
    ExtractionTier,
    TransportStatus,
    ValidationSeverity,
)


class ValidationIssue(BaseModel):
    field_name: str | None = Field(default=None)
    severity: ValidationSeverity = Field(default=ValidationSeverity.WARNING)
    code: str
    message: str


class FieldProvenance(BaseModel):
    """Where a collected field came from: the source, its URL and the raw text."""

    source_name: str
    source_url: str
    raw_value: str | None = Field(default=None)


class SourceAttemptTrace(BaseModel):
    source_name: str
    source_url: str
    transport_name: str = Field(default="http")
    transport_status: TransportStatus = Field(default=TransportStatus.SUCCESS)
    http_status: int | None = Field(default=None)
    latency_ms: float = Field(default=0.0)
    layout_fingerprint: str | None = Field(default=None)
    extraction_tier: ExtractionTier | None = Field(default=None)
    records_extracted: int = Field(default=0)
    records_accepted: int = Field(default=0)
    fields_contributed: int = Field(default=0)
    error_message: str | None = Field(default=None)
    issues: list[ValidationIssue] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
