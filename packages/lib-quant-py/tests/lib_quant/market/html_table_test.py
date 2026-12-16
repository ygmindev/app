from lib_quant.market import DocumentDistiller, PayloadFormat
from lib_quant.market.models.distiller.document_distiller import (
    _UniversalHtmlDOMExtractor,
)

from ._helpers import html_payload


def test_read_html_tables_preserves_raw_text_spans_and_headers() -> None:
    html = """
    <html><body><h3>Yields</h3>
    <table>
      <thead><tr><th>Tenor</th><th>Yield</th><th>Price</th></tr></thead>
      <tbody>
        <tr><td>3 Month</td><td>1.50</td><td>98.97</td></tr>
        <tr><td>007</td><td>1.50</td><td>2</td></tr>
        <tr><td colspan="2">Span</td><td>x</td></tr>
        <tr><td rowspan="2">R</td><td>a</td><td>b</td></tr>
        <tr><td>c</td><td>d</td></tr>
      </tbody>
    </table>
    <table><tr><td>A</td><td>B</td></tr><tr><td>1.50</td><td>2.00</td></tr></table>
    </body></html>
    """
    dom = _UniversalHtmlDOMExtractor()
    dom.feed(html)
    first, second = DocumentDistiller._read_html_tables(html, dom.table_meta)
    assert first["title"] == "Yields"
    assert first["header_rows"] == [["Tenor", "Yield", "Price"]]
    assert first["body_rows"] == [
        ["3 Month", "1.50", "98.97"],
        ["007", "1.50", "2"],
        ["Span", "Span", "x"],
        ["R", "a", "b"],
        ["R", "c", "d"],
    ]
    assert second["header_rows"] == []
    assert second["body_rows"][1] == ["1.50", "2.00"]
    assert DocumentDistiller._read_html_tables("<p>No tables</p>", []) == []


def test_table_blocks_extract_headers_and_context_date() -> None:
    html = (
        "<html><body><h3>USD SOFR OIS Swaps as of 2026-11-20</h3>"
        "<table><tr><th>Term</th><th>Mid Rate</th></tr>"
        "<tr><td>2 Year</td><td>4.20%</td></tr></table></body></html>"
    )
    doc = DocumentDistiller().distill(
        html_payload("https://example.com/rates", html).clone(
            detected_format=PayloadFormat.HTML
        )
    )
    (block,) = [b for b in doc.blocks if b.block_id == "html_table_0"]
    assert block.headers == ["Term", "Mid Rate"]
    assert block.rows == [["2 Year", "4.20%"]]
    assert block.context_date and block.context_date.isoformat() == "2026-11-20"
