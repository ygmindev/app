import pytest
from lib_quant.datetime.constants import Frequency
from lib_quant.market import (
    Dataset,
    KeyField,
    RateField,
    SofrDataset,
    SwapDataset,
    TreasuryDataset,
)


def test_defines_a_dataset() -> None:
    dataset = Dataset(
        domain="MORTGAGE",
        fields=(RateField(name="rate", required=True), KeyField(name="term")),
        frequency=Frequency.WEEKLY,
        max_age_days=14,
    )
    assert dataset.index == ("as_of_date", "term")
    assert [f.name for f in dataset.all_fields] == ["term", "rate", "as_of_date"]
    assert dataset.required_fields == dataset.stored_fields == ("rate",)


@pytest.mark.parametrize(
    ("dataset", "key"),
    [(TreasuryDataset(), "tenor"), (SofrDataset(), "rate_type"), (SwapDataset(), "tenor")],
)
def test_market_specs_are_daily_datasets(dataset: Dataset, key: str) -> None:
    assert dataset.index == ("as_of_date", key)
    assert dataset.frequency == Frequency.DAILY
