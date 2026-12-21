from datetime import datetime

from lib_model.core.utils.database_entity.database_entity import DatabaseEntity
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from .constants import MARKET_COLLECTION_RUN_RESOURCE_NAME


class MarketRunIssue(BaseModel):
    field_name: str | None = Field(default=None)

    severity: str = Field()

    code: str = Field()

    message: str = Field()


class MarketRunAttempt(BaseModel):
    """One fetch of one endpoint, and what came of it."""

    source_name: str = Field()

    source_url: str = Field()

    transport_name: str = Field(default="")

    transport_status: str = Field(default="")

    http_status: int | None = Field(default=None)

    latency_ms: float = Field(default=0.0)

    extraction_tier: str | None = Field(default=None)

    records_extracted: int = Field(default=0)

    records_accepted: int = Field(default=0)

    fields_contributed: int = Field(default=0)

    error_message: str | None = Field(default=None)

    issues: list[MarketRunIssue] = Field(default_factory=list)

    started_at: datetime | None = Field(default=None)


class MarketRunSource(BaseModel):
    """
    What one source returned in a run, whatever resolution later chose. A run lists
    its sources best-ranked first, so the rank is the position in `sources`.
    """

    source: str = Field()

    n_records: int = Field(default=0)

    n_observations: int = Field(default=0)

    error: str | None = Field(default=None)

    target_keys: list[str] = Field(default_factory=list)

    missing_keys: list[str] = Field(default_factory=list)

    incomplete_keys: list[str] = Field(default_factory=list)

    attempts: list[MarketRunAttempt] = Field(default_factory=list)

    completed_at: datetime | None = Field(default=None)


class MarketCollectionRun(
    DatabaseEntity,
    name=MARKET_COLLECTION_RUN_RESOURCE_NAME,
    is_graphql=False,
):
    domain: str = Field()

    sources: list[MarketRunSource] = Field(default_factory=list)
