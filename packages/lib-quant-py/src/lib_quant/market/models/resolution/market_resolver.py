from collections import Counter
from datetime import date
from typing import Any

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from pydantic import SerializeAsAny

from lib_quant.market.constants import ValidationSeverity
from lib_quant.market.models.agent.market_data_collection_agent import (
    MarketDataCollectionAgent,
)
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.observation.market_observation import MarketObservation
from lib_quant.market.models.provenance.provenance import (
    FieldProvenance,
    ValidationIssue,
)
from lib_quant.market.models.resolution.resolved_market import (
    ResolvedAlternative,
    ResolvedMarket,
    ResolvedObservation,
)

class ResolutionPolicy(BaseModel):
    prefer_latest_as_of: bool = Field(default=True)
    as_of_tolerance_days: int | None = Field(default=None)
    tolerances: dict[str, float] = Field(default_factory=dict)

class MarketResolver(BaseModel):
    """
    Final step of a collection: turns the table of every source's observations into
    one chosen value per key and field, and flags where sources disagree.

    Works from `MarketObservation`s alone, so a saved table can be resolved again
    later under a different policy.
    """

    spec: SerializeAsAny[BaseMarketSpec]
    policy: ResolutionPolicy = Field(default_factory=ResolutionPolicy)

    def resolve(
        self,
        observations: list[MarketObservation],
    ) -> ResolvedMarket:
        groups: dict[tuple[str, str], list[MarketObservation]] = {}
        for obs in observations:
            groups.setdefault((obs.record_key, obs.field_name), []).append(obs)

        rows: list[ResolvedObservation] = []
        issues: list[ValidationIssue] = []
        for (record_key, field_name), group in groups.items():
            row, issue = self._resolve_group(record_key, field_name, group)
            rows.append(row)
            if issue is not None:
                issues.append(issue)
        rows = self._ordered(rows)

        records, build_issues = self._build_records(rows)
        issues.extend(build_issues)
        by_key = {rec.record_key: rec for rec in records}
        missing = [k for k in self.spec.target_keys if k not in by_key]
        incomplete = [
            k
            for k in self.spec.target_keys
            if k in by_key and not self.spec.is_record_complete(by_key[k])
        ]
        mixed = MarketDataCollectionAgent._mixed_as_of_dates_issue(records)
        if mixed is not None:
            issues.append(mixed)

        return ResolvedMarket(
            domain=self.spec.domain,
            rows=rows,
            records=records,
            observations=observations,
            target_keys=list(self.spec.target_keys),
            missing_keys=missing,
            incomplete_keys=incomplete,
            issues=issues,
        )

    @property
    def _date_tolerance_days(self) -> int:
        if self.policy.as_of_tolerance_days is not None:
            return self.policy.as_of_tolerance_days
        return self.spec.as_of_tolerance_days

    def _tolerance(self, field_name: str) -> float:
        return self.policy.tolerances.get(field_name, self.spec.discrepancy_tolerance)

    def _resolve_group(
        self,
        record_key: str,
        field_name: str,
        group: list[MarketObservation],
    ) -> tuple[ResolvedObservation, ValidationIssue | None]:
        candidates = group
        reason = "best-ranked source"
        if self.policy.prefer_latest_as_of:
            latest = max(o.as_of_date for o in group)
            window = self._date_tolerance_days
            candidates = [o for o in group if (latest - o.as_of_date).days <= window]
            reason = "best-ranked source at the latest as-of date"
        selected = min(
            candidates,
            key=lambda o: (o.source_rank, -o.as_of_date.toordinal()),
        )
        if len(group) == 1:
            reason = "only source"

        others = [o for o in group if o is not selected]
        same_date = [o for o in others if self._same_date(o, selected)]
        tolerance = self._tolerance(field_name)
        diffs = [(o, self._distance(selected, o)) for o in same_date]
        discrepant = [(o, d) for o, d in diffs if d > tolerance]
        has_mismatch = any(o.as_of_date != selected.as_of_date for o in others)

        issue: ValidationIssue | None = None
        if discrepant:
            detail = ", ".join(
                f"{o.source}={o.typed_value}"
                + (f" (diff {d:.6f})" if d != float("inf") else "")
                for o, d in discrepant
            )
            issue = ValidationIssue(
                field_name=f"{record_key}.{field_name}",
                severity=ValidationSeverity.WARNING,
                code="CROSS_SOURCE_DISCREPANCY",
                message=(
                    f"{record_key} {field_name} on {selected.as_of_date}: chose "
                    f"{selected.source}={selected.typed_value}, but {detail}"
                ),
            )

        finite = [d for _, d in diffs if d != float("inf")]
        row = ResolvedObservation(
            domain=selected.domain,
            record_key=record_key,
            field_name=field_name,
            as_of_date=selected.as_of_date,
            value=selected.value,
            value_text=selected.value_text,
            source=selected.source,
            source_rank=selected.source_rank,
            selection_reason=reason,
            n_candidates=len(group),
            n_agreeing=1 + len(same_date) - len(discrepant),
            max_abs_diff=max(finite) if finite else None,
            has_discrepancy=bool(discrepant),
            has_as_of_mismatch=has_mismatch,
            alternatives=[
                ResolvedAlternative(
                    source=o.source,
                    source_rank=o.source_rank,
                    as_of_date=o.as_of_date,
                    value=o.value,
                    value_text=o.value_text,
                )
                for o in sorted(others, key=lambda o: o.source_rank)
            ],
            selected=selected,
        )
        return row, issue

    def _same_date(self, a: MarketObservation, b: MarketObservation) -> bool:
        return abs((a.as_of_date - b.as_of_date).days) <= self._date_tolerance_days

    @staticmethod
    def _distance(a: MarketObservation, b: MarketObservation) -> float:
        if a.value is not None and b.value is not None:
            return abs(a.value - b.value)
        return (
            0.0 if a.value_text == b.value_text and a.value == b.value else float("inf")
        )

    def _ordered(self, rows: list[ResolvedObservation]) -> list[ResolvedObservation]:
        order = {key: idx for idx, key in enumerate(self.spec.target_keys)}
        return sorted(
            rows,
            key=lambda r: (
                order.get(r.record_key, len(order)),
                r.record_key,
                r.field_name,
            ),
        )

    def _anchor_date(self, key_rows: list[ResolvedObservation]) -> date:
        """The date of the headline quote, else the date most fields share."""
        headline = next(
            (r for r in key_rows if r.field_name == self.spec.primary_field), None
        )
        if headline is not None:
            return headline.as_of_date
        counts = Counter(r.as_of_date for r in key_rows)
        return max(counts, key=lambda d: (counts[d], d))

    def _build_records(
        self, rows: list[ResolvedObservation]
    ) -> tuple[list[BaseMarketRecord], list[ValidationIssue]]:
        """Typed records from the chosen values, through the spec's own validation."""
        by_key: dict[str, list[ResolvedObservation]] = {}
        for row in rows:
            by_key.setdefault(row.record_key, []).append(row)

        records: list[BaseMarketRecord] = []
        issues: list[ValidationIssue] = []
        for record_key, key_rows in by_key.items():
            anchor = self._anchor_date(key_rows)
            usable = [r for r in key_rows if r.as_of_date == anchor]
            left_out = [r for r in key_rows if r not in usable]
            if left_out:
                issues.append(
                    ValidationIssue(
                        field_name=record_key,
                        severity=ValidationSeverity.INFO,
                        code="FIELD_DATE_MISMATCH",
                        message=(
                            f"{record_key}: left out of the {anchor} record: "
                            + ", ".join(
                                f"{r.field_name} ({r.source}@{r.as_of_date})"
                                for r in left_out
                            )
                        ),
                    )
                )
            lead = min(usable, key=lambda r: r.source_rank)

            raw_item: dict[str, Any] = {
                "record_key": record_key,
                "as_of_date": anchor.isoformat(),
            }
            for row in usable:
                raw_item[row.field_name] = row.selected.typed_value
            record = self.spec.build_and_validate(
                raw_item,
                source_name=lead.source,
                source_url=lead.selected.source_url,
            )
            if record is None:
                issues.append(
                    ValidationIssue(
                        field_name=record_key,
                        severity=ValidationSeverity.WARNING,
                        code="RESOLVED_RECORD_REJECTED",
                        message=f"{record_key}: chosen values failed spec validation",
                    )
                )
                continue
            provenance = {
                row.field_name: FieldProvenance(
                    source_name=row.source,
                    source_url=row.selected.source_url,
                    raw_value=row.selected.raw_value,
                )
                for row in usable
            }
            records.append(
                record.clone(
                    primary_source=lead.source,
                    field_provenance=provenance,
                )
            )

        order = {key: idx for idx, key in enumerate(self.spec.target_keys)}
        records.sort(key=lambda r: (order.get(r.record_key, len(order)), r.record_key))
        return records, issues
