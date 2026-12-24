import pytest
from lib_quant.datetime.constants import Frequency
from lib_quant.market import (
    DatasetSpec,
    KeyField,
    RateField,
    SofrMarketSpec,
    SwapMarketSpec,
    TreasuryMarketSpec,
)


def test_defines_a_dataset() -> None:
    spec = DatasetSpec(
        domain="MORTGAGE",
        fields=(RateField(name="rate", required=True), KeyField(name="term")),
        frequency=Frequency.WEEKLY,
        max_age_days=14,
    )
    assert spec.index == ("as_of_date", "term")
    assert [f.name for f in spec.all_fields] == ["term", "rate", "as_of_date"]
    assert spec.required_fields == spec.stored_fields == ("rate",)


@pytest.mark.parametrize(
    ("spec", "key"),
    [(TreasuryMarketSpec(), "tenor"), (SofrMarketSpec(), "rate_type"), (SwapMarketSpec(), "tenor")],
)
def test_market_specs_are_daily_datasets(spec: DatasetSpec, key: str) -> None:
    assert spec.index == ("as_of_date", key)
    assert spec.frequency == Frequency.DAILY
