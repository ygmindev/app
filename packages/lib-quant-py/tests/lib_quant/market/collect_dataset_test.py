from datetime import date, timedelta

import pytest
from lib_quant.market import (
    DATASET_SERVICES,
    DatasetError,
    MarketCollection,
    MarketRecord,
    SourceCollection,
    TreasuryDataset,
    failure_detail,
)
from lib_quant.market.utils.collect_dataset.collect_dataset import _check, _service_data_type
from pymongo.errors import OperationFailure

_TODAY = date(2026, 12, 22)


def _collection(*sources: dict[str, date]) -> MarketCollection:
    return MarketCollection(
        dataset=TreasuryDataset(target_keys=["2Y", "10Y"]),
        sources=[
            SourceCollection(
                domain="TREASURY",
                source=f"source_{rank}",
                rank=rank,
                records=[MarketRecord(record_key=k, as_of_date=v) for k, v in records.items()],
            )
            for rank, records in enumerate(sources, start=1)
        ],
    )


@pytest.mark.parametrize(
    ("sources", "missing"),
    [
        ([{"2Y": _TODAY, "10Y": _TODAY}], []),
        ([{"2Y": _TODAY}, {"10Y": _TODAY}, {}], []),
        ([{"2Y": _TODAY}], ["10Y"]),
        ([{"2Y": _TODAY, "10Y": _TODAY - timedelta(days=8)}], ["10Y"]),
    ],
)
def test_reports_missing_keys(sources: list[dict[str, date]], missing: list[str]) -> None:
    assert _check(_collection(*sources), today=_TODAY) == missing


@pytest.mark.parametrize(
    "sources",
    [[{"2Y": _TODAY - timedelta(days=8)}], [{}, {}], []],
)
def test_fails_without_fresh_data(sources: list[dict[str, date]]) -> None:
    with pytest.raises(DatasetError):
        _check(_collection(*sources), today=_TODAY)


def test_failures_show_only_mongo_code_and_name() -> None:
    error = OperationFailure(
        "cannot reach cluster0.abc.mongodb.net",
        18,
        {"errmsg": "cannot reach cluster0.abc.mongodb.net", "codeName": "AuthenticationFailed"},
    )
    assert failure_detail(error) == "OperationFailure code=18 AuthenticationFailed"


def test_other_errors_only_show_their_type() -> None:
    assert failure_detail(RuntimeError("mongodb+srv://user:secret@cluster0")) == "RuntimeError"


def test_service_data_type_for_registered_services() -> None:
    for factory in DATASET_SERVICES.values():
        service = factory()
        assert _service_data_type(service) == "TIME_SERIES"
        assert str(service.dataset.frequency) == "DAILY"
