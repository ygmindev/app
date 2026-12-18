import asyncio
from urllib.parse import urlparse

from lib_quant.market.constants import TransportStatus, ValidationSeverity
from lib_quant.market.models.collection_result.market_data_collection_result import (
    MarketDataCollectionResult,
)
from lib_quant.market.models.distiller.document_distiller import DocumentDistiller
from lib_quant.market.models.extractor.hybrid_extractor import HybridExtractor
from lib_quant.market.models.market_record.base_market_record import (
    BaseMarketRecord,
    mixed_as_of_dates_issue,
)
from lib_quant.market.models.market_source.market_source import (
    MarketSource,
    SourceEndpoint,
)
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.provenance.provenance import (
    SourceAttemptTrace,
    ValidationIssue,
)
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_quant.market.models.transport.composite_transport import CompositeTransport
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger
from pydantic import SerializeAsAny


class MarketDataCollectionAgent[TRecord: BaseMarketRecord](BaseModel):
    """
    Hybrid AI + Deterministic Autonomous Market Data Collection Agent.

    Collects from direct API reads (OpenBB, FRED) and from scraped web pages alike;
    the transport decides how a `MarketSource` is fetched, and everything after
    that is the same:
    - Pluggable transports (`OpenBBTransport`, `FredTransport`, and
      `HttpTransport` -> optional `BrowserTransport` for web pages)
    - Zero-config `DocumentDistiller` (HTML tables, `<script>` JSON, XML, JSON, KV)
    - 3-Tier `HybridExtractor` (`RuleCache` -> `HeuristicExtractor` -> `LlmExtractor`)
    - Deterministic domain & QuantLib price/yield validation (`BaseMarketSpec`)
    - Field-level multi-source fallback enrichment + cross-source discrepancy checks
    - Optional early termination once all target keys & desired fields are populated
    - Per-host anti-bot circuit breaking on template URLs
    """

    spec: SerializeAsAny[BaseMarketSpec]
    sources: list[MarketSource] = Field(default_factory=list)
    transport: SerializeAsAny[BaseTransport] = Field(default_factory=CompositeTransport)
    distiller: DocumentDistiller = Field(default_factory=DocumentDistiller)
    extractor: HybridExtractor = Field(default_factory=HybridExtractor)
    stop_when_complete: bool = Field(default=True)

    def _incomplete_or_missing_keys(
        self,
        records_by_key: dict[str, TRecord],
    ) -> tuple[list[str], list[str]]:
        if not self.spec.target_keys:
            return [], []
        missing: list[str] = []
        incomplete: list[str] = []
        for k in self.spec.target_keys:
            rec = records_by_key.get(k)
            if rec is None:
                missing.append(k)
            elif not self.spec.is_record_complete(rec):
                incomplete.append(k)
        return missing, incomplete

    async def _fetch_and_extract(
        self,
        endpoint: SourceEndpoint,
    ) -> tuple[SourceAttemptTrace, list[TRecord], bool]:
        logger.info(
            "market_agent.collect domain=%s source=%s url=%s",
            self.spec.domain,
            endpoint.name,
            endpoint.url,
        )
        payload = await self.transport.fetch(
            endpoint.url,
            headers=endpoint.headers,
            format_hint=endpoint.format_hint,
        )

        if payload.status != TransportStatus.SUCCESS:
            trace = SourceAttemptTrace(
                source_name=endpoint.name,
                source_url=endpoint.url,
                transport_name=payload.transport_name,
                transport_status=payload.status,
                http_status=payload.http_status,
                latency_ms=payload.latency_ms,
                error_message=payload.error_message,
            )
            return trace, [], payload.status == TransportStatus.BLOCKED

        doc = self.distiller.distill(
            payload,
            signal_keywords=self.spec.signal_keywords,
        )
        if doc.is_unhydrated_shell:
            trace = SourceAttemptTrace(
                source_name=endpoint.name,
                source_url=endpoint.url,
                transport_name=payload.transport_name,
                transport_status=TransportStatus.UNHYDRATED_SHELL,
                http_status=payload.http_status,
                latency_ms=payload.latency_ms,
                layout_fingerprint=doc.layout_fingerprint,
                error_message="Client-rendered JS shell without hydrated market data",
            )
            return trace, [], False

        extraction = await self.extractor.extract(
            doc,
            self.spec,
            source_name=endpoint.name,
            static_hints=endpoint.static_hints,
        )
        attempt_issues = list(extraction.issues)
        for candidate in extraction.records:
            attempt_issues.extend(candidate.issues)

        trace = SourceAttemptTrace(
            source_name=endpoint.name,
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
        return trace, list(extraction.records), False

    def _merge_candidates(
        self,
        trace: SourceAttemptTrace,
        candidates: list[TRecord],
        records_by_key: dict[str, TRecord],
        cross_issues: list[ValidationIssue],
    ) -> SourceAttemptTrace:
        if not candidates:
            return trace

        accepted = 0
        fields_contributed = 0
        for candidate in candidates:
            if not self.spec.is_record_usable(candidate):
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
                merged, filled = leader.merge_missing_from(follower)
                records_by_key[key] = merged
                fields_contributed += len(filled)

        return trace.clone(
            records_accepted=accepted,
            fields_contributed=fields_contributed,
        )

    def _check_cross_source_discrepancy(
        self,
        *,
        existing: TRecord,
        candidate: TRecord,
        cross_issues: list[ValidationIssue],
    ) -> None:
        if (
            existing.as_of_date is not None
            and candidate.as_of_date is not None
            and existing.as_of_date != candidate.as_of_date
        ):
            return
        m1 = self.spec.primary_metric(existing)
        m2 = self.spec.primary_metric(candidate)
        if m1 is None or m2 is None:
            return
        diff = abs(m1 - m2)
        if diff > self.spec.discrepancy_tolerance:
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

    def _skip_blocked_trace(self, endpoint: SourceEndpoint, host: str) -> SourceAttemptTrace:
        return SourceAttemptTrace(
            source_name=endpoint.name,
            source_url=endpoint.url,
            transport_name=self.transport.name,
            transport_status=TransportStatus.BLOCKED,
            error_message=f"Circuit-breaker skipped '{host}' after block",
        )

    async def collect(self) -> MarketDataCollectionResult[TRecord]:
        ordered_sources = list(self.sources)
        if not ordered_sources:
            return MarketDataCollectionResult(
                domain=self.spec.domain,
                target_keys=list(self.spec.target_keys),
                missing_keys=list(self.spec.target_keys),
            )

        records_map: dict[str, TRecord] = {}
        attempts: list[SourceAttemptTrace] = []
        cross_issues: list[ValidationIssue] = []
        blocked_hosts: set[str] = set()

        for source in ordered_sources:
            missing, incomplete = self._incomplete_or_missing_keys(records_map)
            needed_keys = set(missing) | set(incomplete) if self.spec.target_keys else None
            endpoints = source.expand_endpoints(needed_keys=needed_keys)

            if not self.stop_when_complete and len(endpoints) > 1:
                runnable: list[SourceEndpoint] = []
                for ep in endpoints:
                    host = urlparse(ep.url).netloc.lower()
                    if host and host in blocked_hosts:
                        attempts.append(self._skip_blocked_trace(ep, host))
                    else:
                        runnable.append(ep)
                fetched = await asyncio.gather(*(self._fetch_and_extract(ep) for ep in runnable))
                for ep, (trace, candidates, was_blocked) in zip(runnable, fetched, strict=True):
                    attempts.append(
                        self._merge_candidates(trace, candidates, records_map, cross_issues)
                    )
                    if was_blocked and (host := urlparse(ep.url).netloc.lower()):
                        blocked_hosts.add(host)
                continue

            for ep in endpoints:
                host = urlparse(ep.url).netloc.lower()
                if host and host in blocked_hosts:
                    attempts.append(self._skip_blocked_trace(ep, host))
                    continue

                trace, candidates, was_blocked = await self._fetch_and_extract(ep)
                attempts.append(
                    self._merge_candidates(trace, candidates, records_map, cross_issues)
                )
                if was_blocked and host:
                    blocked_hosts.add(host)

                if self.stop_when_complete and self.spec.target_keys:
                    m_now, i_now = self._incomplete_or_missing_keys(records_map)
                    if not m_now and not i_now:
                        break

            if self.stop_when_complete:
                missing_after, incomplete_after = self._incomplete_or_missing_keys(records_map)
                if (
                    (not missing_after and not incomplete_after)
                    if self.spec.target_keys
                    else bool(records_map)
                ):
                    break

        missing, incomplete = self._incomplete_or_missing_keys(records_map)
        ordered_records = (
            [records_map[k] for k in self.spec.target_keys if k in records_map]
            if self.spec.target_keys
            else list(records_map.values())
        )
        mixed_dates = mixed_as_of_dates_issue(ordered_records)
        if mixed_dates is not None:
            cross_issues.append(mixed_dates)

        return MarketDataCollectionResult(
            domain=self.spec.domain,
            records=ordered_records,
            target_keys=list(self.spec.target_keys),
            missing_keys=missing,
            incomplete_keys=incomplete,
            attempts=attempts,
            cross_source_issues=cross_issues,
        )
