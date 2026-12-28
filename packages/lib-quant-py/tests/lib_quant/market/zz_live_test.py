import asyncio

from lib_quant.market import SofrMarketService, SwapMarketService, TreasuryMarketService
from lib_quant.market.utils.market_service.derivative_logic_source import (
    derivative_logic_scraped_source,
)


def test_live():
    async def go():
        for S in (TreasuryMarketService, SofrMarketService, SwapMarketService):
            s = S(database=None, sources=[derivative_logic_scraped_source()])
            c = await s.collect()
            print("LIVE", S.__name__)
            for r in c.sources:
                print(
                    "LIVE",
                    r.n_records,
                    r.failure_summary if hasattr(r, "failure_summary") else "",
                    {x.record_key: (x.values, str(x.as_of_date)) for x in r.records},
                )
            await s.aclose()
            print("LIVE", str(c)[-1500:] if not c.sources[0].n_records else "")

    asyncio.run(go())
    assert False
