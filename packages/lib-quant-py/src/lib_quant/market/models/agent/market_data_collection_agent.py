from typing import Any, Generic, TypeVar
from urllib.parse import urlparse

from lib_ai.graph.constants import GraphNodeType
from lib_ai.graph.utils.directed_acyclic_graph.directed_acyclic_graph import (
    DirectedAcyclicGraph,
)
from lib_ai.graph.utils.graph_edge.graph_edge import GraphEdge
from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger
from pydantic import SerializeAsAny

from lib_quant.market.constants import TransportStatus, ValidationSeverity
from lib_quant.market.models.collection_result.market_data_collection_result import (
    MarketDataCollectionResult,
)
from lib_quant.market.models.distiller.document_distiller import DocumentDistiller
from lib_quant.market.models.extractor.hybrid_extractor import HybridExtractor
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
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

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

class MarketAgentState(BaseModel):
    source_cursor: int = Field(default=0)
    records_by_key: dict[str, dict[str, Any]] = Field(default_factory=dict)
    attempts: list[dict[str, Any]] = Field(default_factory=list)
    cross_source_issues: list[dict[str, Any]] = Field(default_factory=list)
    blocked_hosts: list[str] = Field(default_factory=list)
    is_complete: bool = Field(default=False)

class MarketDataCollectionAgent(BaseModel, Generic[TRecord]):
    """
    Hybrid AI + Deterministic Autonomous Market Data Collection Agent.

    Collects from direct API reads (OpenBB, FRED) and from scraped web pages alike;
    the transport decides how a `MarketSource` is fetched, and everything after
    that is the same. Orchestrates a LangGraph (`DirectedAcyclicGraph`) state
    machine across prioritized `MarketSource`s with:
    - Pluggable transports (`OpenBBTransport`, `FredTransport`, and
      `HttpTransport` -> optional `BrowserTransport` for web pages)
    - Zero-config `DocumentDistiller` (HTML tables, `<script>` JSON, XML, JSON, KV)
    - 3-Tier `HybridExtractor` (`RuleCache` -> `HeuristicExtractor` -> `LlmExtractor`)
    - Deterministic domain & QuantLib price/yield validation (`BaseMarketSpec`)
    - Field-level multi-source fallback enrichment + cross-source discrepancy checks
    - Early termination once all target keys & desired fields are populated
    - Per-host anti-bot circuit breaking on template URLs
    """

    spec: SerializeAsAny[BaseMarketSpec]
    sources: list[MarketSource] = Field(default_factory=list)
    transport: SerializeAsAny[BaseTransport] = Field(default_factory=CompositeTransport)
    distiller: DocumentDistiller = Field(default_factory=DocumentDistiller)
    extractor: HybridExtractor = Field(default_factory=HybridExtractor)
    stop_when_complete: bool = Field(default=True)

    def _deserialize_records(
        self,
        raw_map: dict[str, dict[str, Any]],
    ) -> dict[str, TRecord]:
        rec_cls = self.spec.record_cls
        return {k: rec_cls.model_validate(v) for k, v in raw_map.items()}

    @staticmethod
    def _serialize_records(
        records_map: dict[str, TRecord],
    ) -> dict[str, dict[str, Any]]:
        return {k: v.model_dump(mode="json") for k, v in records_map.items()}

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

    async def _process_endpoint(
        self,
        endpoint: SourceEndpoint,
        records_by_key: dict[str, TRecord],
        cross_issues: list[ValidationIssue],
    ) -> tuple[SourceAttemptTrace, bool]:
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
            return trace, payload.status == TransportStatus.BLOCKED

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
                error_message=("Client-rendered JS shell without hydrated market data"),
            )
            return trace, False

        extraction = await self.extractor.extract(
            doc,
            self.spec,
            source_name=endpoint.name,
            static_hints=endpoint.static_hints,
        )

        accepted = 0
        fields_contributed = 0
        attempt_issues = list(extraction.issues)

        for candidate in extraction.records:
            attempt_issues.extend(candidate.issues)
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
            records_accepted=accepted,
            fields_contributed=fields_contributed,
            issues=attempt_issues,
        )
        return trace, False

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

    def build_graph(
        self,
        ordered_sources: list[MarketSource],
    ) -> DirectedAcyclicGraph[MarketAgentState]:
        agent_ref = self

        class _ExecuteSourceStepNode(GraphNode[MarketAgentState]):
            name: str = "execute_source_step"

            async def run(self, params: MarketAgentState) -> MarketAgentState:
                idx = params.source_cursor
                if idx >= len(ordered_sources):
                    return params.clone(is_complete=True)

                source = ordered_sources[idx]
                records_map = agent_ref._deserialize_records(params.records_by_key)
                missing, incomplete = agent_ref._incomplete_or_missing_keys(records_map)
                needed_keys = (
                    set(missing) | set(incomplete)
                    if agent_ref.spec.target_keys
                    else None
                )

                endpoints = source.expand_endpoints(needed_keys=needed_keys)
                new_attempts = list(params.attempts)
                cross_issues = [
                    ValidationIssue.model_validate(i)
                    for i in params.cross_source_issues
                ]
                blocked_hosts = set(params.blocked_hosts)

                for ep in endpoints:
                    host = urlparse(ep.url).netloc.lower()
                    if host and host in blocked_hosts:
                        skip_trace = SourceAttemptTrace(
                            source_name=ep.name,
                            source_url=ep.url,
                            transport_name=agent_ref.transport.name,
                            transport_status=TransportStatus.BLOCKED,
                            error_message=(
                                f"Circuit-breaker skipped '{host}' after block"
                            ),
                        )
                        new_attempts.append(skip_trace.model_dump(mode="json"))
                        continue

                    logger.info(
                        "market_agent.collect domain=%s source=%s url=%s",
                        agent_ref.spec.domain,
                        ep.name,
                        ep.url,
                    )
                    trace, was_blocked = await agent_ref._process_endpoint(
                        ep,
                        records_map,
                        cross_issues,
                    )
                    new_attempts.append(trace.model_dump(mode="json"))
                    if was_blocked and host:
                        blocked_hosts.add(host)

                    if agent_ref.stop_when_complete and agent_ref.spec.target_keys:
                        m_now, i_now = agent_ref._incomplete_or_missing_keys(
                            records_map
                        )
                        if not m_now and not i_now:
                            break

                missing_after, incomplete_after = agent_ref._incomplete_or_missing_keys(
                    records_map
                )
                done = False
                if agent_ref.stop_when_complete:
                    if agent_ref.spec.target_keys:
                        done = not missing_after and not incomplete_after
                    else:
                        done = len(records_map) > 0

                return params.clone(
                    source_cursor=idx + 1,
                    records_by_key=agent_ref._serialize_records(records_map),
                    attempts=new_attempts,
                    cross_source_issues=[
                        i.model_dump(mode="json") for i in cross_issues
                    ],
                    blocked_hosts=sorted(blocked_hosts),
                    is_complete=done,
                )

        def _route_next(state: MarketAgentState) -> str:
            if state.is_complete or state.source_cursor >= len(ordered_sources):
                return GraphNodeType.END
            return "execute_source_step"

        class _MarketWorkflowGraph(DirectedAcyclicGraph[MarketAgentState]):
            @property
            def nodes(self) -> list[GraphNode]:
                return [_ExecuteSourceStepNode()]

            @property
            def edges(self) -> list[GraphEdge]:
                return [
                    GraphEdge(start=GraphNodeType.START, end="execute_source_step"),
                    GraphEdge(
                        start="execute_source_step",
                        end=_route_next,
                        mapping={
                            "execute_source_step": "execute_source_step",
                            GraphNodeType.END: GraphNodeType.END,
                        },
                    ),
                ]

        return _MarketWorkflowGraph(
            name=f"{self.spec.domain.lower()}_collection_graph",
            state_type=MarketAgentState,
            recursion_limit=max(25, len(ordered_sources) * 3 + 5),
        )

    async def collect(self) -> MarketDataCollectionResult[TRecord]:
        ordered_sources = list(self.sources)
        if not ordered_sources:
            return MarketDataCollectionResult(
                domain=self.spec.domain,
                target_keys=list(self.spec.target_keys),
                missing_keys=list(self.spec.target_keys),
            )

        workflow = self.build_graph(ordered_sources)
        final_state = await workflow.run(MarketAgentState())
        records_map = self._deserialize_records(final_state.records_by_key)
        missing, incomplete = self._incomplete_or_missing_keys(records_map)

        if self.spec.target_keys:
            ordered_records = [
                records_map[k] for k in self.spec.target_keys if k in records_map
            ]
        else:
            ordered_records = list(records_map.values())

        cross_issues = [
            ValidationIssue.model_validate(i) for i in final_state.cross_source_issues
        ]
        mixed_dates = self._mixed_as_of_dates_issue(ordered_records)
        if mixed_dates is not None:
            cross_issues.append(mixed_dates)

        return MarketDataCollectionResult(
            domain=self.spec.domain,
            records=ordered_records,
            target_keys=list(self.spec.target_keys),
            missing_keys=missing,
            incomplete_keys=incomplete,
            attempts=[
                SourceAttemptTrace.model_validate(a) for a in final_state.attempts
            ],
            cross_source_issues=cross_issues,
        )

    @staticmethod
    def _mixed_as_of_dates_issue(records: list[TRecord]) -> ValidationIssue | None:
        """Warn when fallback sources left the result spanning several dates."""
        keys_by_date: dict[str, list[str]] = {}
        for rec in records:
            if rec.as_of_date is not None:
                keys_by_date.setdefault(rec.as_of_date.isoformat(), []).append(
                    rec.record_key
                )
        if len(keys_by_date) <= 1:
            return None
        detail = "; ".join(
            f"{dt}: {', '.join(keys)}" for dt, keys in sorted(keys_by_date.items())
        )
        return ValidationIssue(
            field_name="as_of_date",
            severity=ValidationSeverity.WARNING,
            code="MIXED_AS_OF_DATES",
            message=f"Records span multiple as-of dates ({detail})",
        )
