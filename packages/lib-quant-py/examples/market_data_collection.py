import asyncio

from lib_config.database.database import database_config
from lib_quant.curve.models.ois_curve.ois_curve import OisCurve
from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_quant.datetime.models.period.period import Period
from lib_quant.market import (
    BaseMarketCollector,
    MarketDataLoader,
    MarketDataStore,
    MarketDomain,
    SofrMarketCollector,
    SwapMarketCollector,
    TreasuryMarketCollector,
)
from lib_shared.database.utils.database.database import Database


async def main() -> None:
    async with Database(config=database_config) as database:
        store = MarketDataStore(database=database)
        collectors: dict[str, BaseMarketCollector] = {
            "US Treasury": TreasuryMarketCollector(),
            "SOFR": SofrMarketCollector(),
            "SOFR OIS": SwapMarketCollector(),
        }
        runs = await asyncio.gather(
            *(store.collect_and_save(collector) for collector in collectors.values())
        )
        for title, run in zip(collectors, runs, strict=True):
            n_points = sum(source.n_observations for source in run.sources)
            print(
                f"Saved {title} to MongoDB (run_id={run.id}): "
                f"{n_points} MarketDataPoint, 1 MarketCollectionRun"
            )

        loader = MarketDataLoader(database=database)
        treasury = await loader.at(MarketDomain.TREASURY)
        print("\nLatest US Treasury data:")
        print(treasury.to_dataframe())

        ois = await loader.resolve(MarketDomain.SWAP)
        quotes = [q for rec in ois.records if (q := rec.to_quote()) is not None]
        as_of_dates = [rec.as_of_date for rec in ois.records if rec.as_of_date]
        if quotes and as_of_dates:
            calendar = Calendar(as_of_date=max(as_of_dates))
            curve = OisCurve(calendar=calendar)
            curve.fit(quotes)
            print("\n--- SOFR OIS Curve Discount Factors ---")
            for years in (1, 2, 5, 10, 30):
                tenor = Period(years=years)
                df = curve.discount_factor(calendar.advance(tenor))
                print(f"  {tenor.label:>4}: {df:.6f}")


if __name__ == "__main__":
    asyncio.run(main())
