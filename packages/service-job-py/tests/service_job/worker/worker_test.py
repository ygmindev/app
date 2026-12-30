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


def _run() -> None:
    asyncio.run(module.run(cast(restate.WorkflowContext, _Context()), {}))


def test_succeeds_when_every_dataset_does(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _collect_all() -> list[str]:
        return []

    monkeypatch.setattr(module, "collect_all", _collect_all)
    _run()


def test_fails_without_a_retry_and_names_the_datasets(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _collect_all() -> list[str]:
        return ["sofr", "swap"]

    monkeypatch.setattr(module, "collect_all", _collect_all)
    with pytest.raises(restate.TerminalError, match="failed datasets: sofr, swap"):
        _run()


def test_times_out_without_a_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _collect_all() -> list[str]:
        await asyncio.sleep(10)
        return []

    monkeypatch.setattr(module, "collect_all", _collect_all)
    monkeypatch.setattr(module, "TIMEOUT", timedelta(milliseconds=5))
    with pytest.raises(restate.TerminalError, match="timed out"):
        _run()
