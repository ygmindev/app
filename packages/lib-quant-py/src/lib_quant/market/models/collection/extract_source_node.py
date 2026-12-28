import asyncio

from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_quant.market.constants import TransportStatus, ValidationSeverity
from lib_quant.market.models.collection.market_collection import SourceCollection
from lib_quant.market.models.collection.market_collection_state import (
    MarketCollectionState,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.distiller.document_distiller import DocumentDistiller
from lib_quant.market.models.endpoint.endpoint import Endpoint
from lib_quant.market.models.extractor.base_extractor import BaseExtractor
from lib_quant.market.models.extractor.heuristic_extractor import HeuristicExtractor
from lib_quant.market.models.market_record.market_record import (
    MarketRecord,
    mixed_as_of_dates_issue,
)
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.provenance.provenance import (
    SourceAttemptTrace,
    ValidationIssue,
)
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_quant.market.models.transport.composite_transport import CompositeTransport
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger


class ExtractSourceNode(GraphNode[MarketCollectionState]):
    """
    Leaf graph node that concurrently fetches, distills, extracts, validates, and merges
    records across the endpoints of its `MarketSource`s using a single `extractor`.

    Exposes `extractor` via `node` so `Chargeable` and `Closeable` on composite
    parents (`FallbackNode`, `ParallelNode`, `DirectedAcyclicGraph`) walk straight
    to `LlmExtractor` automatically. Can also be invoked standalone via `await collect()`.
    """

    name: str = Field(default="extract_source")
    dataset: Dataset = Field()
    sources: list[MarketSource] = Field(default_factory=list)
    rank: int = Field(default=1)
    transport: BaseTransport = Field(default_factory=CompositeTransport)
    distiller: DocumentDistiller = Field(default_factory=DocumentDistiller)
    extractor: BaseExtractor = Field(default_factory=HeuristicExtractor)

    @property
    def node(self) -> BaseExtractor:
        return self.extractor

    @property
    def _source_name(self) -> str:
        return self.sources[0].name if self.sources else self.name

    def _incomplete_or_missing_keys(
        self,
        records_by_key: dict[str, MarketRecord],
    ) -> tuple[list[str], list[str]]:
        if not self.dataset.target_keys:
            return [], []
        missing: list[str] = []
        incomplete: list[str] = []
        for k in self.dataset.target_keys:
            rec = records_by_key.get(k)
            if rec is None:
                missing.append(k)
            elif not self.dataset.is_record_valid(rec):
                incomplete.append(k)
        return missing, incomplete

    async def _fetch_and_extract(
        self,
        source_name: str,
        endpoint: Endpoint,
    ) -> tuple[SourceAttemptTrace, list[MarketRecord]]:
        logger.info(
            "extract_source.collect domain=%s source=%s url=%s",
            self.dataset.domain,
            source_name,
            endpoint.url,
        )
        payload = await self.transport.fetch(
            endpoint.url,
            headers=endpoint.headers,
            format_hint=endpoint.format_hint,
        )

        if payload.status != TransportStatus.SUCCESS:
            trace = SourceAttemptTrace(
                source_name=source_name,
                source_url=endpoint.url,
                transport_name=payload.transport_name,
                transport_status=payload.status,
                http_status=payload.http_status,
                latency_ms=payload.latency_ms,
                error_message=payload.error_message,
            )
            return trace, []

        doc = self.distiller.distill(
            payload,
            signal_keywords=self.dataset.signal_keywords,
            meta_keywords=self.dataset.meta_keywords,
            is_row_label=self.dataset.is_row_label,
        )
        if doc.is_unhydrated_shell:
            trace = SourceAttemptTrace(
                source_name=source_name,
                source_url=endpoint.url,
                transport_name=payload.transport_name,
                transport_status=TransportStatus.UNHYDRATED_SHELL,
                http_status=payload.http_status,
                latency_ms=payload.latency_ms,
                layout_fingerprint=doc.layout_fingerprint,
                error_message="Client-rendered JS shell without hydrated market data",
            )
            return trace, []

        extraction = await self.extractor.extract(
            doc,
            self.dataset,
            source_name=source_name,
        )
        attempt_issues = list(extraction.issues)
        for candidate in extraction.records:
            attempt_issues.extend(candidate.issues)

        trace = SourceAttemptTrace(
            source_name=source_name,
            source_url=endpoint.url,
            transport_name=payload.transport_name,
            transport_status=TransportStatus.SUCCESS,
            http_status=payload.http_status,
            latency_ms=payload.latency_ms,
            layout_fingerprint=doc.layout_fingerprint,
            extraction_tier=extraction.tier,
            records_extracted=len(extraction.records),
            issues=attempt_issues,
        )
        return trace, list(extraction.records)

    def _merge_candidates(
        self,
        trace: SourceAttemptTrace,
        candidates: list[MarketRecord],
        records_by_key: dict[str, MarketRecord],
        cross_issues: list[ValidationIssue],
    ) -> SourceAttemptTrace:
        if not candidates:
            return trace

        accepted = 0
        fields_contributed = 0
        for candidate in candidates:
            if not self.dataset.is_record_valid(candidate):
                continue
            accepted += 1
            key = candidate.record_key

            if key not in records_by_key:
                records_by_key[key] = candidate
                fields_contributed += len(candidate.field_provenance)
            else:
                existing = records_by_key[key]
                self._check_cross_source_discrepancy(
                    existing=existing,
                    candidate=candidate,
                    cross_issues=cross_issues,
                )
                if candidate.is_fresher_than(existing):
                    leader, follower = candidate, existing
                    fields_contributed += len(candidate.field_provenance)
                else:
                    leader, follower = existing, candidate
                merged, filled = leader.merge_missing_from(
                    follower,
                    fields=self.dataset.mergeable_fields,
                )
                records_by_key[key] = merged
                fields_contributed += len(filled)

        return trace.clone(
            records_accepted=accepted,
            fields_contributed=fields_contributed,
        )

    def _check_cross_source_discrepancy(
        self,
        *,
        existing: MarketRecord,
        candidate: MarketRecord,
        cross_issues: list[ValidationIssue],
    ) -> None:
        if (
            existing.as_of_date is not None
            and candidate.as_of_date is not None
            and existing.as_of_date != candidate.as_of_date
        ):
            return
        m1 = self.dataset.primary_metric(existing)
        m2 = self.dataset.primary_metric(candidate)
        if m1 is None or m2 is None:
            return
        diff = abs(m1 - m2)
        if diff > self.dataset.discrepancy_tolerance:
            cross_issues.append(
                ValidationIssue(
                    field_name=existing.record_key,
                    severity=ValidationSeverity.WARNING,
                    code="CROSS_SOURCE_DISCREPANCY",
                    message=(
                        f"Discrepancy on {existing.record_key}: "
                        f"{existing.primary_source}={m1:.6f} vs "
                        f"{candidate.primary_source}={m2:.6f} (diff={diff:.6f})"
                    ),
                )
            )

    def _is_wanted(self, endpoint: Endpoint) -> bool:
        key = self.transport.record_key_for_url(endpoint.url)
        return not (self.dataset.target_keys and key and key not in self.dataset.target_keys)

    async def collect(self) -> SourceCollection:
        records_map: dict[str, MarketRecord] = {}
        attempts: list[SourceAttemptTrace] = []
        cross_issues: list[ValidationIssue] = []

        fetched = await asyncio.gather(
            *(
                self._fetch_and_extract(source.name, endpoint)
                for source in self.sources
                for endpoint in source.endpoints
                if self._is_wanted(endpoint)
            )
        )
        for trace, candidates in fetched:
            attempts.append(self._merge_candidates(trace, candidates, records_map, cross_issues))

        missing, incomplete = self._incomplete_or_missing_keys(records_map)
        ordered_records = (
            [records_map[k] for k in self.dataset.target_keys if k in records_map]
            if self.dataset.target_keys
            else list(records_map.values())
        )
        mixed_dates = mixed_as_of_dates_issue(ordered_records)
        if mixed_dates is not None:
            cross_issues.append(mixed_dates)

        return SourceCollection(
            domain=self.dataset.domain,
            source=self._source_name,
            rank=self.rank,
            records=ordered_records,
            target_keys=list(self.dataset.target_keys),
            missing_keys=missing,
            incomplete_keys=incomplete,
            attempts=attempts,
            cross_source_issues=cross_issues,
        )

    async def run(self, params: MarketCollectionState) -> MarketCollectionState:
        try:
            collected = await self.collect()
        except Exception as exc:
            logger.warn("extract_source_node.failed source=%s error=%r", self._source_name, exc)
            collected = SourceCollection(
                domain=self.dataset.domain,
                source=self._source_name,
                rank=self.rank,
                target_keys=list(self.dataset.target_keys),
                missing_keys=list(self.dataset.target_keys),
                error=f"{type(exc).__name__}: {exc}"[:300],
            )
        return params.clone(sources=[*params.sources, collected])
