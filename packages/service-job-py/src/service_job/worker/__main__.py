import asyncio
from datetime import timedelta
from typing import Any

import restate
from service_job.data.__main__ import collect_all

# keep in sync with DATASET_COLLECT_WORKFLOW in lib-model-js
MARKET_DATA_COLLECT = "marketDataCollect"

TIMEOUT = timedelta(minutes=30)

market_data_collect = restate.Workflow(MARKET_DATA_COLLECT)


async def _collect() -> list[str]:
    try:
        async with asyncio.timeout(TIMEOUT.total_seconds()):
            return await collect_all()
    except TimeoutError as exc:
        raise restate.TerminalError(f"timed out after {TIMEOUT}") from exc


@market_data_collect.main(inactivity_timeout=TIMEOUT + timedelta(minutes=1))
async def run(ctx: restate.WorkflowContext, _input: dict[str, Any]) -> None:
    # failed datasets are returned, not raised: only infrastructure errors are retried
    failed = await ctx.run_typed("collect", _collect, restate.RunOptions(max_attempts=3))
    if failed:
        raise restate.TerminalError(f"failed datasets: {', '.join(failed)}")


app = restate.app(services=[market_data_collect])


if __name__ == "__main__":
    asyncio.run(restate.connect(app))
