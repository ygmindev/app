import asyncio
from datetime import timedelta
from typing import Any

import restate
from lib_quant.market import DATASET_SERVICES, collect_dataset, failure_detail

# keep in sync with DATASET_COLLECT_WORKFLOW in lib-model-js
MARKET_DATA_COLLECT = "marketDataCollect"

TIMEOUT = timedelta(minutes=30)

market_data_collect = restate.Workflow(MARKET_DATA_COLLECT)


async def _collect(name: str) -> str | None:
    """Returns the failure detail: a failed dataset is recorded, so it is not retried."""
    limit = asyncio.timeout(TIMEOUT.total_seconds())
    try:
        async with limit:
            await collect_dataset(name)
    except Exception as exc:
        # a source can raise its own TimeoutError
        if limit.expired():
            raise restate.TerminalError(f"timed out after {TIMEOUT}") from exc
        return failure_detail(exc)
    return None


@market_data_collect.main(inactivity_timeout=TIMEOUT + timedelta(minutes=1))
async def run(ctx: restate.WorkflowContext, request: dict[str, Any]) -> None:
    # sent by the dataset workflows in lib-backend-js, as `params.name`
    name = (request.get("params") or {}).get("name")
    if not isinstance(name, str) or name not in DATASET_SERVICES:
        raise restate.TerminalError(f"unknown dataset: {name}")
    failure: str | None = await ctx.run_typed(
        "collect",
        lambda: _collect(name),
        restate.RunOptions(max_attempts=3),
    )
    if failure:
        raise restate.TerminalError(f"{name} failed: {failure}")


app = restate.app(services=[market_data_collect])


if __name__ == "__main__":
    asyncio.run(restate.connect(app))
