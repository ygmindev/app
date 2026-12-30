from datetime import date, timedelta

import pytest
import service_job.data.__main__ as module
from lib_quant.market import (
    MarketCollection,
    MarketRecord,
    SourceCollection,
    TreasuryDataset,
)
from pymongo.errors import OperationFailure
from service_job.data.__main__ import (
    SERVICES,
    DataError,
    _check,
    _failure_detail,
    _service_data_type,
    main,
)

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
    with pytest.raises(DataError):
        _check(_collection(*sources), today=_TODAY)


def test_ci_logs_only_mongo_code_and_name() -> None:
    error = OperationFailure(
        "cannot reach cluster0.abc.mongodb.net",
        18,
        {"errmsg": "cannot reach cluster0.abc.mongodb.net", "codeName": "AuthenticationFailed"},
    )
    assert _failure_detail(error) == "OperationFailure code=18 AuthenticationFailed"


def test_other_errors_only_show_their_type() -> None:
    assert _failure_detail(RuntimeError("mongodb+srv://user:secret@cluster0")) == "RuntimeError"


def test_exit_code_follows_the_outcome(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _succeed() -> list[str]:
        return []

    async def _fail() -> list[str]:
        return ["sofr"]

    monkeypatch.setattr(module, "collect_all", _succeed)
    assert main([]) == 0
    monkeypatch.setattr(module, "collect_all", _fail)
    assert main([]) == 1


def test_cli_rejects_arguments() -> None:
    with pytest.raises(SystemExit):
        main(["--service=sofr"])


def test_service_data_type_for_registered_services() -> None:
    for factory in SERVICES.values():
        service = factory()
        assert _service_data_type(service) == "TIME_SERIES"
        assert str(service.dataset.frequency) == "DAILY"
