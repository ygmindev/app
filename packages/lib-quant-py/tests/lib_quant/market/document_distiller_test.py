from datetime import date

from lib_quant.market import DocumentDistiller, PayloadFormat, SofrDataset

from ._helpers import html_payload

_WEATHER_HTML = """
<html><head>
<title>City weather</title>
<meta name="station-id" content="KNYC">
<meta name="viewport" content="width=device-width">
<script>
  var forecastData = [
    {"city": "Boston", "high": 41.5, "low": 30.2},
    {"city": "Denver", "high": 52.1, "low": 28.4}
  ];
</script>
</head><body>
<p>Updated on Nov 20, 2026</p>
<table>
  <tr><th>City</th><th>High</th><th>Low</th></tr>
  <tr><td>Northeast</td><td></td><td></td></tr>
  <tr><td>Boston</td><td>41.5</td><td>30.2</td></tr>
  <tr><td>Albany</td><td></td><td></td></tr>
  <tr><td>Mountain</td><td></td><td></td></tr>
  <tr><td>Denver</td><td>52.1</td><td>28.4</td></tr>
</table>
</body></html>
"""


def test_distills_a_non_financial_page() -> None:
    doc = DocumentDistiller().distill(
        html_payload("https://example.com/weather", _WEATHER_HTML).clone(
            detected_format=PayloadFormat.HTML
        ),
        signal_keywords=("city", "high", "low"),
        meta_keywords=("station",),
        is_row_label=lambda label: label in {"Boston", "Albany", "Denver"},
    )
    blocks = {b.block_id: b for b in doc.blocks}

    assert doc.context_date == date(2026, 11, 20)
    northeast, mountain = blocks["html_table_0_0"], blocks["html_table_0_1"]
    assert (northeast.title, mountain.title) == ("Northeast", "Mountain")
    assert northeast.rows == [["Boston", "41.5", "30.2"], ["Albany", "", ""]]
    assert mountain.rows == [["Denver", "52.1", "28.4"]]
    assert blocks["html_kv_0"].kv_pairs == {"station-id": "KNYC"}
    script = blocks["script_json_0"]
    assert (script.title or "").startswith("forecastData")
    assert [r["city"] for r in script.records] == ["Boston", "Denver"]


def test_sofr_section_titles_are_not_row_labels() -> None:
    dataset = SofrDataset()
    assert dataset.is_row_label("3 Month")
    assert not dataset.is_row_label("SOFR Swap Rates")
