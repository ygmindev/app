import asyncio
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any, cast

import pytest
import restate
import service_job.worker.__main__ as module


class _Context:
    async def run_typed(
        self,
        _name: str,
        action: Callable[[], Awaitable[Any]],
        _options: Any,
    ) -> Any:
        return await action()


def _run(name: str) -> None:
    request = {"params": {"name": name}}
    asyncio.run(module.run(cast(restate.WorkflowContext, _Context()), request))


def test_collects_the_dataset_it_is_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    collected: list[str] = []

    async def _collect(name: str) -> None:
        collected.append(name)

    monkeypatch.setattr(module, "collect_dataset", _collect)
    _run("sofr")
    assert collected == ["sofr"]


def test_fails_without_a_retry_and_names_the_dataset(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _collect(_name: str) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(module, "collect_dataset", _collect)
    with pytest.raises(restate.TerminalError, match="sofr failed: RuntimeError"):
        _run("sofr")


def test_rejects_an_unknown_dataset(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _collect(_name: str) -> None:
        raise AssertionError("must not collect")

    monkeypatch.setattr(module, "collect_dataset", _collect)
    with pytest.raises(restate.TerminalError, match="unknown dataset: bogus"):
        _run("bogus")


def test_times_out_without_a_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _collect(_name: str) -> None:
        await asyncio.sleep(10)

    monkeypatch.setattr(module, "collect_dataset", _collect)
    monkeypatch.setattr(module, "TIMEOUT", timedelta(milliseconds=5))
    with pytest.raises(restate.TerminalError, match="timed out"):
        _run("sofr")


def test_reports_a_source_timeout_as_a_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _collect(_name: str) -> None:
        raise TimeoutError

    monkeypatch.setattr(module, "collect_dataset", _collect)
    with pytest.raises(restate.TerminalError, match="sofr failed: TimeoutError"):
        _run("sofr")
