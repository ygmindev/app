import pytest
import service_job.data.__main__ as module
from lib_quant.market import DATASET_SERVICES
from service_job.data.__main__ import main


def test_exit_code_follows_the_outcome(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _succeed(_name: str) -> None:
        return None

    async def _fail(name: str) -> None:
        raise RuntimeError(name)

    monkeypatch.setattr(module, "collect_dataset", _succeed)
    assert main(["sofr"]) == 0
    monkeypatch.setattr(module, "collect_dataset", _fail)
    assert main(["sofr"]) == 1


def test_cli_collects_every_dataset_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    collected: list[str] = []

    async def _record(name: str) -> None:
        collected.append(name)

    monkeypatch.setattr(module, "collect_dataset", _record)
    assert main([]) == 0
    assert collected == list(DATASET_SERVICES)


def test_cli_rejects_unknown_datasets() -> None:
    with pytest.raises(SystemExit, match="unknown datasets: bogus"):
        main(["bogus"])
