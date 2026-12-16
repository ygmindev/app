import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from typing import Any

import lxml.html
import pandas as pd
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import PayloadFormat, SemanticBlockType
from lib_quant.market.models.semantic_block.semantic_block import (
    DistilledDocument,
    RawPayload,
    SemanticBlock,
)
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

_WS_RE = re.compile(r"\s+")
_NUM_TOKEN_RE = re.compile(r"\d+\.\d+|\d+%")

_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

_GRID_ROW_TOKEN_RE = re.compile(r"^(?:.+[-_]row|.*[a-z0-9]Row)$")
_GRID_CELL_TOKEN_RE = re.compile(r"^(?:cell|.+[-_]cell|.*[a-z0-9]Cell)$")
_GRID_HEADER_TOKEN_RE = re.compile(r"head", re.IGNORECASE)
_ARIA_CELL_ROLES = frozenset({"cell", "gridcell", "columnheader", "rowheader"})
_MAX_SECTION_TITLE_CHARS = 80
_MAX_INHERITED_FIELDS = 12

_ESCAPED_TAG_RE = re.compile(r"\\(?:u003[cC]|x3[cC])[a-zA-Z/!]")
_JS_STRING_RE = re.compile(r'"((?:[^"\\\n]|\\.){40,})"|\'((?:[^\'\\\n]|\\.){40,})\'')
_JS_ESCAPE_RE = re.compile(r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", re.DOTALL)
_JS_SIMPLE_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "", "f": "", "v": ""}
_SCRIPT_ASSIGN_RE = re.compile(
    r"(?:window\.[A-Za-z0-9_$]+|__INITIAL_STATE__|__PRELOADED_STATE__"
    r"|chartData|ratesData|bondData|quoteData)\s*=\s*(?=[{\[])"
)
_DATE_STRIP_RE = re.compile(
    r"(?:as\s+of.*$|\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})",
    re.IGNORECASE,
)

def _flatten_table_headers(markup: str) -> str:
    """Make header rows ordinary data rows before `pandas.read_html` sees them.

    pandas promotes a `<thead>`/`<th>` row to column names and then infers column
    types, which rewrites raw values ("1.50" -> 1.5, "007" -> 7). Renaming `<th>` to
    `<td>` and unwrapping `<thead>`/`<tbody>`/`<tfoot>` keeps every cell as written;
    the DOM pass still counts which leading rows were headers.
    """
    root = lxml.html.document_fromstring(markup)
    for th in root.iter("th"):
        th.tag = "td"
    for section in list(root.iter("thead", "tbody", "tfoot")):
        section.drop_tag()
    return lxml.html.tostring(root, encoding="unicode")

def _clean_text(s: str) -> str:
    return _WS_RE.sub(" ", s).strip()

def _decode_js_string(literal: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        escape = match.group(1)
        if len(escape) > 1 and escape[0] in "ux":
            return chr(int(escape[1:], 16))
        return _JS_SIMPLE_ESCAPES.get(escape, escape)

    return _JS_ESCAPE_RE.sub(_replace, literal)

class _UniversalHtmlDOMExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.page_title: str = ""
        self._in_title = False

        self.meta_kv: dict[str, str] = {}
        self.scripts: list[tuple[dict[str, str], str]] = []
        self._in_script = False
        self._script_attrs: dict[str, str] = {}
        self._script_buf: list[str] = []
        self._in_ignored_tag = 0

        self._in_heading = False
        self._heading_buf: list[str] = []
        self.last_heading: str = ""
        self.headings: list[str] = []

        self._table_stack: list[dict[str, Any]] = []
        self.table_meta: list[dict[str, Any]] = []

        self.kv_pairs: dict[str, str] = {}
        self._in_dt = False
        self._in_dd = False
        self._dt_buf: list[str] = []
        self._dd_buf: list[str] = []
        self._last_dt: str = ""

        self._in_li = False
        self._li_parts: list[str] = []
        self._li_cur_part: list[str] = []

        self._text_chunks: list[str] = []

        self._open_tags: list[str] = []
        self._grid_row: dict[str, Any] | None = None
        self._grid_cell: dict[str, Any] | None = None
        self.grid_rows: list[tuple[str, list[str]]] = []

    def _open_grid_element(self, attr_map: dict[str, str], depth: int) -> None:
        role = attr_map.get("role", "").lower()
        tokens = attr_map.get("class", "").split()
        if attr_map.get("id"):
            tokens.append(attr_map["id"])
        has_header_token = any(_GRID_HEADER_TOKEN_RE.search(tok) for tok in tokens)

        if self._grid_row is None:
            if role == "row" or any(_GRID_ROW_TOKEN_RE.match(tok) for tok in tokens):
                self._grid_row = {
                    "depth": depth,
                    "cells": [],
                    "text": [],
                    "is_header": has_header_token,
                }
            return
        if self._grid_cell is None and (
            role in _ARIA_CELL_ROLES
            or any(_GRID_CELL_TOKEN_RE.match(tok) for tok in tokens)
        ):
            self._grid_cell = {"depth": depth, "buf": []}
            if role == "columnheader" or (
                role not in _ARIA_CELL_ROLES and has_header_token
            ):
                self._grid_row["is_header"] = True

    def _close_grid_element(self, depth: int) -> None:
        if self._grid_cell is not None and self._grid_cell["depth"] == depth:
            if self._grid_row is not None:
                cell_txt = _clean_text("".join(self._grid_cell["buf"]))
                self._grid_row["cells"].append(cell_txt)
            self._grid_cell = None
            return
        if self._grid_row is None or self._grid_row["depth"] != depth:
            return
        row, self._grid_row, self._grid_cell = self._grid_row, None, None
        cells: list[str] = row["cells"]
        if len(cells) >= 2 and any(cells):
            self.grid_rows.append(("header" if row["is_header"] else "data", cells))
        elif not cells:
            title = _clean_text("".join(row["text"]))
            if 0 < len(title) <= _MAX_SECTION_TITLE_CHARS:
                self.grid_rows.append(("section", [title]))

    @property
    def grid_tables(self) -> list[dict[str, Any]]:
        """Div grids as raw tables; each header row starts a new table."""
        tables: list[dict[str, Any]] = []
        current: dict[str, Any] | None = None
        for kind, cells in self.grid_rows:
            if kind == "header" or current is None:
                current = {
                    "title": None,
                    "header_rows": [],
                    "body_rows": [],
                    "section_rows": set(),
                }
                tables.append(current)
            if kind == "header":
                current["header_rows"].append(cells)
                continue
            if kind == "section":
                current["section_rows"].add(len(current["body_rows"]))
            current["body_rows"].append(cells)
        return [tbl for tbl in tables if any(len(row) >= 2 for row in tbl["body_rows"])]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t not in _VOID_TAGS:
            self._open_tags.append(t)
            if not (self._table_stack or self._in_script or self._in_ignored_tag):
                self._open_grid_element(attr_map, len(self._open_tags))

        if t == "title":
            self._in_title = True
            return

        if t == "meta":
            key = (
                attr_map.get("name")
                or attr_map.get("property")
                or attr_map.get("itemprop")
            )
            content = attr_map.get("content")
            if key and content:
                self.meta_kv[key.strip()] = content.strip()
            return

        if t == "script":
            self._in_script = True
            self._script_attrs = attr_map
            self._script_buf = []
            return

        if t in {"style", "noscript", "svg", "path"}:
            self._in_ignored_tag += 1
            return

        if t in {"h1", "h2", "h3", "h4", "caption"}:
            self._in_heading = True
            self._heading_buf = []

        if t == "table":
            state: dict[str, Any] = {
                "title": self.last_heading,
                "header_count": 0,
                "body_started": False,
                "in_thead": False,
                "row_open": False,
                "row_is_header": False,
                "row_nonempty": False,
                "cell_open": False,
            }
            self.table_meta.append(state)
            self._table_stack.append(state)
            return

        if self._table_stack:
            tbl = self._table_stack[-1]
            if t == "thead":
                tbl["in_thead"] = True
            elif t == "tr":
                tbl["row_open"] = True
                tbl["row_is_header"] = bool(tbl["in_thead"])
                tbl["row_nonempty"] = False
            elif t in {"th", "td"} and tbl["row_open"]:
                tbl["cell_open"] = True
                if t == "th":
                    tbl["row_is_header"] = True
            return

        if t == "dt":
            self._in_dt = True
            self._dt_buf = []
        elif t == "dd":
            self._in_dd = True
            self._dd_buf = []
        elif t == "li":
            self._in_li = True
            self._li_parts = []
            self._li_cur_part = []
        elif self._in_li and t in {"span", "div", "strong", "b", "small", "p"}:
            part = _clean_text("".join(self._li_cur_part))
            if part:
                self._li_parts.append(part)
            self._li_cur_part = []

        if t in {"p", "div", "section", "article", "br", "li", "h1", "h2", "h3", "h4"}:
            self._text_chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()

        if t in self._open_tags:
            while self._open_tags:
                depth = len(self._open_tags)
                closed = self._open_tags.pop()
                self._close_grid_element(depth)
                if closed == t:
                    break

        if t == "title":
            self._in_title = False
            return

        if t == "script":
            if self._in_script:
                raw_script = "".join(self._script_buf).strip()
                if raw_script:
                    self.scripts.append((self._script_attrs, raw_script))
            self._in_script = False
            self._script_attrs = {}
            self._script_buf = []
            return

        if t in {"style", "noscript", "svg", "path"}:
            self._in_ignored_tag = max(0, self._in_ignored_tag - 1)
            return

        if t in {"h1", "h2", "h3", "h4", "caption"} and self._in_heading:
            self._in_heading = False
            h_txt = _clean_text("".join(self._heading_buf))
            if h_txt:
                self.last_heading = h_txt
                self.headings.append(h_txt)
                if self._table_stack and t == "caption":
                    self._table_stack[-1]["title"] = h_txt

        if self._table_stack:
            tbl = self._table_stack[-1]
            if t in {"th", "td"}:
                tbl["cell_open"] = False
                return
            if t == "tr" and tbl["row_open"]:
                if tbl["row_nonempty"]:
                    if tbl["row_is_header"] and not tbl["body_started"]:
                        tbl["header_count"] += 1
                    else:
                        tbl["body_started"] = True
                tbl["row_open"] = False
                return
            if t == "thead":
                tbl["in_thead"] = False
                return
            if t == "table":
                self._table_stack.pop()
                return
            return

        if t == "dt" and self._in_dt:
            self._in_dt = False
            self._last_dt = _clean_text("".join(self._dt_buf))
        elif t == "dd" and self._in_dd:
            self._in_dd = False
            dd_val = _clean_text("".join(self._dd_buf))
            if self._last_dt and dd_val:
                self.kv_pairs[self._last_dt] = dd_val
            self._last_dt = ""
        elif self._in_li and t in {"span", "div", "strong", "b", "small", "p"}:
            part = _clean_text("".join(self._li_cur_part))
            if part:
                self._li_parts.append(part)
            self._li_cur_part = []
        elif t == "li" and self._in_li:
            part = _clean_text("".join(self._li_cur_part))
            if part:
                self._li_parts.append(part)
            if len(self._li_parts) == 2:
                k, v = self._li_parts[0].rstrip(":"), self._li_parts[1]
                if 1 < len(k) <= 45 and 1 <= len(v) <= 60:
                    self.kv_pairs.setdefault(k, v)
            self._in_li = False
            self._li_parts = []
            self._li_cur_part = []

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.page_title += data
            return
        if self._in_script:
            self._script_buf.append(data)
            return
        if self._in_ignored_tag > 0:
            return
        if self._grid_cell is not None:
            self._grid_cell["buf"].append(data)
        elif self._grid_row is not None:
            self._grid_row["text"].append(data)
        if self._in_heading:
            self._heading_buf.append(data)
        if self._table_stack:
            tbl = self._table_stack[-1]
            if tbl["cell_open"] and data.strip():
                tbl["row_nonempty"] = True
            return
        if self._in_dt:
            self._dt_buf.append(data)
        elif self._in_dd:
            self._dd_buf.append(data)
        elif self._in_li:
            self._li_cur_part.append(data)

        self._text_chunks.append(data)

    @property
    def visible_lines(self) -> list[str]:
        raw = "".join(self._text_chunks)
        lines: list[str] = []
        for line in raw.splitlines():
            cleaned = _clean_text(line)
            if cleaned:
                lines.append(cleaned)
        return lines

class DocumentDistiller(BaseModel):
    """
    Universal, zero-configuration document distiller.

    Transforms raw HTML, JSON, XML, or CSV responses into compact `SemanticBlock`s
    with deterministic structural `layout_fingerprint`s—eliminating manual per-site
    CSS/XPath scrapers while keeping downstream AI prompts tiny and grounded.
    """

    max_script_json_blocks: int = Field(default=6)
    max_text_snippets: int = Field(default=4)

    def distill(
        self,
        payload: RawPayload,
        *,
        signal_keywords: tuple[str, ...] = (),
    ) -> DistilledDocument:
        fmt = payload.detected_format
        text = payload.text

        match fmt:
            case PayloadFormat.JSON:
                return self._distill_json(payload.url, text, signal_keywords)
            case PayloadFormat.XML:
                return self._distill_xml(payload.url, text, signal_keywords)
            case PayloadFormat.CSV:
                return self._distill_csv(payload.url, text, signal_keywords)
            case PayloadFormat.HTML:
                return self._distill_html(payload.url, text, signal_keywords)
            case _:
                if self._embedded_markup_fragments(text):
                    return self._distill_html(payload.url, text, signal_keywords)
                return self._distill_text(payload.url, text, signal_keywords)

    @staticmethod
    def _embedded_markup_fragments(text: str) -> list[str]:
        """Decoded HTML from JS string literals such as `document.write` widgets."""
        if not _ESCAPED_TAG_RE.search(text):
            return []
        fragments: list[str] = []
        for match in _JS_STRING_RE.finditer(text):
            literal = match.group(1) if match.group(1) is not None else match.group(2)
            if _ESCAPED_TAG_RE.search(literal):
                fragments.append(_decode_js_string(literal))
        return fragments

    def _distill_json(
        self,
        url: str,
        text: str,
        signal_keywords: tuple[str, ...],
    ) -> DistilledDocument:
        blocks: list[SemanticBlock] = []
        ctx_date = None
        try:
            parsed = json.loads(text)
            record_groups = self._extract_json_record_lists(parsed)
            for idx, (path_label, records) in enumerate(record_groups):
                score = self._score_records(records, signal_keywords) + 10.0
                if ctx_date is None:
                    ctx_date = self._find_date_in_records(records)
                blocks.append(
                    SemanticBlock(
                        block_id=f"feed_json_{idx}",
                        block_type=SemanticBlockType.STRUCTURED_FEED,
                        title=path_label or "root",
                        context_date=ctx_date,
                        records=records,
                        signal_score=score,
                    )
                )
        except json.JSONDecodeError:
            return self._distill_text(url, text, signal_keywords)

        fp = self._compute_fingerprint(PayloadFormat.JSON, blocks)
        return DistilledDocument(
            url=url,
            context_date=ctx_date,
            detected_format=PayloadFormat.JSON,
            layout_fingerprint=fp,
            blocks=blocks,
        )

    def _distill_xml(
        self,
        url: str,
        text: str,
        signal_keywords: tuple[str, ...],
    ) -> DistilledDocument:
        blocks: list[SemanticBlock] = []
        ctx_date = None
        try:
            root = ET.fromstring(text)
            records = self._extract_xml_records(root)
            if records:
                records = list(reversed(records))
                ctx_date = self._find_date_in_records(records[:3])
                blocks.append(
                    SemanticBlock(
                        block_id="feed_xml_0",
                        block_type=SemanticBlockType.STRUCTURED_FEED,
                        title=self._local_tag(root.tag),
                        context_date=ctx_date,
                        records=records[:60],
                        signal_score=self._score_records(records[:10], signal_keywords)
                        + 10.0,
                    )
                )
        except ET.ParseError:
            return self._distill_text(url, text, signal_keywords)

        fp = self._compute_fingerprint(PayloadFormat.XML, blocks)
        return DistilledDocument(
            url=url,
            context_date=ctx_date,
            detected_format=PayloadFormat.XML,
            layout_fingerprint=fp,
            blocks=blocks,
        )

    def _distill_csv(
        self,
        url: str,
        text: str,
        signal_keywords: tuple[str, ...],
    ) -> DistilledDocument:
        reader = csv.reader(io.StringIO(text))
        all_rows = [[c.strip() for c in row] for row in reader if any(row)]
        blocks: list[SemanticBlock] = []
        if len(all_rows) >= 2:
            headers = all_rows[0]
            rows = all_rows[1:]
            blocks.append(
                SemanticBlock(
                    block_id="csv_table_0",
                    block_type=SemanticBlockType.TABLE,
                    headers=headers,
                    rows=rows,
                    signal_score=self._score_table(headers, rows, signal_keywords)
                    + 8.0,
                )
            )
        fp = self._compute_fingerprint(PayloadFormat.CSV, blocks)
        return DistilledDocument(
            url=url,
            detected_format=PayloadFormat.CSV,
            layout_fingerprint=fp,
            blocks=blocks,
        )

    def _distill_html(
        self,
        url: str,
        text: str,
        signal_keywords: tuple[str, ...],
    ) -> DistilledDocument:
        fragments = self._embedded_markup_fragments(text)
        markup = text if text.lstrip().startswith("<") else ""
        if fragments:
            markup = "\n".join([markup, *fragments])

        dom = _UniversalHtmlDOMExtractor()
        dom.feed(markup or text)

        page_title = _clean_text(dom.page_title) or None
        visible_lines = dom.visible_lines
        full_visible_sample = "\n".join(visible_lines[:250])
        page_ctx_date = FinancialParser.extract_context_date(full_visible_sample)

        blocks: list[SemanticBlock] = []

        html_tables = self._read_html_tables(markup or text, dom.table_meta)
        for idx, raw_tbl in enumerate([*html_tables, *dom.grid_tables]):
            headers, body_rows = self._normalize_html_table(
                raw_tbl["header_rows"],
                raw_tbl["body_rows"],
            )
            if not body_rows:
                continue
            header_joined = " ".join(headers)
            tbl_title = raw_tbl.get("title") or None
            latest_dated = FinancialParser.latest_dated_column(headers)
            tbl_date = (
                FinancialParser.extract_context_date(header_joined)
                or FinancialParser.extract_context_date(tbl_title or "")
                or (latest_dated[1] if latest_dated is not None else None)
                or page_ctx_date
            )
            if page_ctx_date is None and tbl_date is not None:
                page_ctx_date = tbl_date

            row_offset = len(raw_tbl["body_rows"]) - len(body_rows)
            sections = self._split_table_sections(
                body_rows,
                explicit_sections={
                    i - row_offset
                    for i in raw_tbl.get("section_rows", ())
                    if i >= row_offset
                },
            )
            for sec_idx, (sec_title, sec_rows) in enumerate(sections):
                score = self._score_table(headers, sec_rows, signal_keywords)
                blocks.append(
                    SemanticBlock(
                        block_id=(
                            f"html_table_{idx}"
                            if len(sections) == 1
                            else f"html_table_{idx}_{sec_idx}"
                        ),
                        block_type=SemanticBlockType.TABLE,
                        title=sec_title or tbl_title,
                        context_date=tbl_date,
                        headers=headers,
                        rows=sec_rows,
                        signal_score=score,
                    )
                )

        script_blocks_added = 0
        for s_attrs, s_body in dom.scripts:
            if script_blocks_added >= self.max_script_json_blocks:
                break
            candidates = self._parse_script_json_candidates(s_attrs, s_body)
            for label, parsed_obj in candidates:
                for path_label, records in self._extract_json_record_lists(parsed_obj):
                    score = self._score_records(records, signal_keywords)
                    if score < 2.0:
                        continue
                    rec_date = self._find_date_in_records(records[:5]) or page_ctx_date
                    if page_ctx_date is None and rec_date is not None:
                        page_ctx_date = rec_date
                    blocks.append(
                        SemanticBlock(
                            block_id=f"script_json_{script_blocks_added}",
                            block_type=SemanticBlockType.SCRIPT_JSON,
                            title=f"{label}:{path_label}" if path_label else label,
                            context_date=rec_date,
                            records=records[:50],
                            signal_score=score,
                        )
                    )
                    script_blocks_added += 1
                    if script_blocks_added >= self.max_script_json_blocks:
                        break

        combined_kv: dict[str, str] = {}
        for k, v in dom.meta_kv.items():
            kl = k.lower()
            if any(
                tok in kl
                for tok in (
                    "price",
                    "yield",
                    "coupon",
                    "maturity",
                    "quote",
                    "ticker",
                    "isin",
                    "cusip",
                    "date",
                    "time",
                    "change",
                )
            ):
                combined_kv[k] = v
        combined_kv.update(dom.kv_pairs)
        if combined_kv:
            kv_text = " ".join(f"{k} {v}" for k, v in combined_kv.items())
            kv_score = self._keyword_hits(kv_text, signal_keywords) * 2.0 + (
                2.0 if _NUM_TOKEN_RE.search(kv_text) else 0.0
            )
            blocks.append(
                SemanticBlock(
                    block_id="html_kv_0",
                    block_type=SemanticBlockType.KEY_VALUE,
                    title=page_title,
                    context_date=page_ctx_date,
                    kv_pairs=combined_kv,
                    signal_score=kv_score,
                )
            )

        snippets = self._extract_high_signal_snippets(
            visible_lines,
            signal_keywords,
            max_snippets=self.max_text_snippets,
        )
        for idx, (snip_score, snip_txt) in enumerate(snippets):
            blocks.append(
                SemanticBlock(
                    block_id=f"text_snippet_{idx}",
                    block_type=SemanticBlockType.TEXT_SNIPPET,
                    title=page_title,
                    context_date=page_ctx_date,
                    text=snip_txt,
                    signal_score=snip_score,
                )
            )

        has_data_blocks = any(
            b.block_type in {SemanticBlockType.TABLE, SemanticBlockType.SCRIPT_JSON}
            and b.signal_score >= 4.0
            for b in blocks
        )
        loading_count = sum(
            1 for ln in visible_lines if ln.lower().startswith("loading")
        )
        is_unhydrated = (not has_data_blocks) and loading_count >= 2

        fp = self._compute_fingerprint(PayloadFormat.HTML, blocks)
        return DistilledDocument(
            url=url,
            page_title=page_title,
            context_date=page_ctx_date,
            detected_format=PayloadFormat.HTML,
            layout_fingerprint=fp,
            is_unhydrated_shell=is_unhydrated,
            blocks=blocks,
        )

    def _distill_text(
        self,
        url: str,
        text: str,
        signal_keywords: tuple[str, ...],
    ) -> DistilledDocument:
        lines = [_clean_text(ln) for ln in text.splitlines() if _clean_text(ln)]
        ctx_date = FinancialParser.extract_context_date("\n".join(lines[:100]))
        snippets = self._extract_high_signal_snippets(
            lines,
            signal_keywords,
            max_snippets=self.max_text_snippets,
        )
        blocks = [
            SemanticBlock(
                block_id=f"text_snippet_{i}",
                block_type=SemanticBlockType.TEXT_SNIPPET,
                context_date=ctx_date,
                text=txt,
                signal_score=sc,
            )
            for i, (sc, txt) in enumerate(snippets)
        ]
        fp = self._compute_fingerprint(PayloadFormat.TEXT, blocks)
        return DistilledDocument(
            url=url,
            context_date=ctx_date,
            detected_format=PayloadFormat.TEXT,
            layout_fingerprint=fp,
            blocks=blocks,
        )

    @staticmethod
    def _read_html_tables(
        markup: str,
        table_meta: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """`<table>` elements as raw tables, parsed by `pandas.read_html`.

        Values stay as the page wrote them ("4.23%", "48,315", blank cells) so
        provenance keeps the raw text. `table_meta` supplies titles and header-row
        counts; if pandas and the DOM pass disagree on the table count, titles are
        dropped and header rows are inferred downstream.
        """
        if "<table" not in markup.lower():
            return []
        try:
            frames = pd.read_html(
                io.StringIO(_flatten_table_headers(markup)),
                flavor="lxml",
                header=None,
                keep_default_na=False,
                thousands=None,
                displayed_only=False,
            )
        except ValueError:
            return []

        aligned = len(frames) == len(table_meta)
        tables: list[dict[str, Any]] = []
        for pos, frame in enumerate(frames):
            meta = table_meta[pos] if aligned else {"title": None, "header_count": 0}
            rows = [
                [_clean_text(str(cell)) for cell in row]
                for row in frame.itertuples(index=False, name=None)
            ]
            rows = [row for row in rows if any(row)]
            split = min(meta["header_count"], len(rows))
            tables.append(
                {
                    "title": meta["title"],
                    "header_rows": rows[:split],
                    "body_rows": rows[split:],
                    "section_rows": set(),
                }
            )
        return tables

    @staticmethod
    def _normalize_html_table(
        header_rows: list[list[str]],
        body_rows: list[list[str]],
    ) -> tuple[list[str], list[list[str]]]:
        all_rows = header_rows + body_rows
        if not all_rows:
            return [], []
        width = max(len(r) for r in all_rows)

        def _pad(row: list[str]) -> list[str]:
            return row + [""] * (width - len(row))

        if header_rows:
            padded_hdrs = [_pad(r) for r in header_rows]
            headers = [
                _clean_text(" ".join(r[col] for r in padded_hdrs if r[col]))
                for col in range(width)
            ]
            rows = [_pad(r) for r in body_rows]
        elif len(body_rows) >= 2:
            headers = _pad(body_rows[0])
            rows = [_pad(r) for r in body_rows[1:]]
        else:
            headers = [f"col_{i}" for i in range(width)]
            rows = [_pad(r) for r in body_rows]

        return headers, rows

    @staticmethod
    def _split_table_sections(
        rows: list[list[str]],
        explicit_sections: set[int] | None = None,
    ) -> list[tuple[str | None, list[list[str]]]]:
        """Split at section rows.

        `explicit_sections` are row indices the markup declares as section
        breaks. Otherwise a row holding only a label ("Treasuries") is a break,
        but a lone tenor or numeric label ("2-Year" with blank values) stays data.
        """
        explicit_sections = explicit_sections or set()
        segments: list[tuple[str | None, list[list[str]]]] = [(None, [])]
        for idx, row in enumerate(rows):
            filled = {cell for cell in row if cell}
            if idx in explicit_sections and filled:
                segments.append((next(cell for cell in row if cell), []))
                continue
            if len(row) >= 3 and len(filled) == 1:
                (label,) = filled
                if (
                    not _NUM_TOKEN_RE.search(label)
                    and FinancialParser.parse_tenor_period(label) is None
                ):
                    segments.append((label, []))
                    continue
            segments[-1][1].append(row)
        return [(title, sec_rows) for title, sec_rows in segments if sec_rows]

    @classmethod
    def _parse_script_json_candidates(
        cls,
        attrs: dict[str, str],
        body: str,
    ) -> list[tuple[str, Any]]:
        results: list[tuple[str, Any]] = []
        s_type = attrs.get("type", "").lower()
        s_id = attrs.get("id", "")

        if "json" in s_type or s_id in {"__NEXT_DATA__", "__NUXT_DATA__"}:
            try:
                results.append((s_id or s_type or "script_json", json.loads(body)))
                return results
            except json.JSONDecodeError:
                pass

        for m in _SCRIPT_ASSIGN_RE.finditer(body):
            label = m.group(0).split("=")[0].strip()
            extracted = cls._extract_balanced_json(body, m.end())
            if extracted is not None:
                results.append((label, extracted))
                if len(results) >= 4:
                    break
        return results

    @staticmethod
    def _extract_balanced_json(text: str, start_idx: int) -> Any | None:
        if start_idx >= len(text) or text[start_idx] not in "{[":
            return None
        decoder = json.JSONDecoder()
        try:
            obj, _ = decoder.raw_decode(text, start_idx)
            return obj
        except json.JSONDecodeError:
            return None

    @classmethod
    def _extract_json_record_lists(
        cls,
        obj: Any,
        path: str = "",
        depth: int = 0,
        inherited: dict[str, Any] | None = None,
    ) -> list[tuple[str, list[dict[str, Any]]]]:
        """Record lists in a JSON tree.

        Rows inherit scalar fields from enclosing objects (e.g. a feed-level
        ``"Date"`` next to ``"Rates": [...]``); a row's own fields win.
        """
        if depth > 7:
            return []
        found: list[tuple[str, list[dict[str, Any]]]] = []
        inherited = inherited or {}

        if isinstance(obj, list):
            if obj and all(isinstance(x, dict) for x in obj):
                flat_rows = [
                    {**inherited, **cls._flatten_scalar_dict(x)} for x in obj[:80]
                ]
                flat_rows = [r for r in flat_rows if len(r) >= 2]
                if flat_rows:
                    found.append((path or "list", flat_rows))
            else:
                for idx, item in enumerate(obj[:15]):
                    found.extend(
                        cls._extract_json_record_lists(
                            item, f"{path}[{idx}]", depth + 1, inherited
                        )
                    )
            return found

        if isinstance(obj, dict):
            scalar_fields = cls._flatten_scalar_dict(obj)
            if depth == 0 and len(scalar_fields) >= 3:
                has_num = any(
                    isinstance(v, int | float) or bool(_NUM_TOKEN_RE.search(str(v)))
                    for v in scalar_fields.values()
                )
                if has_num:
                    found.append(("object", [scalar_fields]))

            own_scalars = {
                str(k): v
                for k, v in obj.items()
                if isinstance(v, str | int | float | bool)
                and not str(k).startswith("__")
            }
            child_inherited = (
                {**inherited, **own_scalars}
                if 0 < len(own_scalars) <= _MAX_INHERITED_FIELDS
                else inherited
            )
            for k, v in obj.items():
                sub_path = f"{path}.{k}" if path else str(k)
                found.extend(
                    cls._extract_json_record_lists(
                        v, sub_path, depth + 1, child_inherited
                    )
                )

        return found

    @staticmethod
    def _flatten_scalar_dict(d: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in d.items():
            if str(k).startswith("__"):
                continue
            if isinstance(v, str | int | float | bool) or v is None:
                out[str(k)] = v
            elif isinstance(v, dict) and len(v) <= 6:
                for sk, sv in v.items():
                    if isinstance(sv, str | int | float | bool):
                        out[f"{k}.{sk}"] = sv
        return out

    @classmethod
    def _extract_xml_records(cls, root: ET.Element) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for elem in root.iter():
            local = cls._local_tag(elem.tag).lower()
            if local == "properties":
                rec = cls._children_to_dict(elem)
                if len(rec) >= 2:
                    records.append(rec)
        if records:
            return records

        for elem in root.iter():
            children = list(elem)
            if len(children) >= 2 and all(len(list(c)) == 0 for c in children):
                rec = cls._children_to_dict(elem)
                if len(rec) >= 2:
                    records.append(rec)
        return records

    @classmethod
    def _children_to_dict(cls, elem: ET.Element) -> dict[str, Any]:
        row: dict[str, Any] = {}
        for child in elem:
            tag = cls._local_tag(child.tag)
            txt = (child.text or "").strip()
            if txt:
                row[tag] = txt
        return row

    @staticmethod
    def _local_tag(tag: str) -> str:
        return tag.split("}", 1)[-1] if "}" in tag else tag

    @staticmethod
    def _find_date_in_records(records: list[dict[str, Any]]) -> Any:
        for rec in records:
            for k, v in rec.items():
                kl = k.lower()
                if any(
                    tok in kl for tok in ("date", "time", "as_of", "asof", "updated")
                ):
                    dt = FinancialParser.parse_date(v)
                    if dt is not None:
                        return dt
        return None

    @classmethod
    def _keyword_hits(cls, text: str, keywords: tuple[str, ...]) -> int:
        lower = text.lower()
        return sum(1 for kw in keywords if kw.lower() in lower)

    @classmethod
    def _score_table(
        cls,
        headers: list[str],
        rows: list[list[str]],
        keywords: tuple[str, ...],
    ) -> float:
        sample = " ".join(headers) + " " + " ".join(" ".join(r) for r in rows[:15])
        kw_hits = cls._keyword_hits(sample, keywords)
        num_cells = sum(
            1
            for r in rows[:20]
            for c in r
            if _NUM_TOKEN_RE.search(c) or c.strip().isdigit()
        )
        return kw_hits * 2.5 + min(10.0, num_cells * 0.5)

    @classmethod
    def _score_records(
        cls,
        records: list[dict[str, Any]],
        keywords: tuple[str, ...],
    ) -> float:
        if not records:
            return 0.0
        sample_keys = " ".join(records[0].keys())
        sample_vals = " ".join(
            str(v) for r in records[:8] for v in r.values() if v is not None
        )
        kw_hits = cls._keyword_hits(f"{sample_keys} {sample_vals}", keywords)
        num_hits = len(_NUM_TOKEN_RE.findall(sample_vals))
        return kw_hits * 2.5 + min(10.0, num_hits * 0.4)

    @classmethod
    def _extract_high_signal_snippets(
        cls,
        lines: list[str],
        keywords: tuple[str, ...],
        *,
        max_snippets: int = 4,
    ) -> list[tuple[float, str]]:
        if not lines:
            return []
        window = 12
        stride = 8
        scored: list[tuple[float, str]] = []
        for start in range(0, min(len(lines), 400), stride):
            chunk = "\n".join(lines[start : start + window])
            kw_hits = cls._keyword_hits(chunk, keywords)
            num_hits = len(_NUM_TOKEN_RE.findall(chunk))
            if kw_hits == 0 and num_hits < 2:
                continue
            score = kw_hits * 1.5 + min(6.0, num_hits * 0.4)
            scored.append((score, chunk[:1200]))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:max_snippets]

    @staticmethod
    def _compute_fingerprint(
        fmt: PayloadFormat,
        blocks: list[SemanticBlock],
    ) -> str:
        """
        Structural SHA-256 fingerprint over block types, normalized column headers
        (with volatile dates stripped!), and JSON/XML/KV schema keys.
        """
        skeleton: list[str] = [str(fmt)]
        for blk in blocks:
            if blk.block_type == SemanticBlockType.TEXT_SNIPPET:
                continue
            norm_headers = [
                "<date>"
                if FinancialParser.parse_strict_date(h) is not None
                else _clean_text(_DATE_STRIP_RE.sub("", h)).lower()
                for h in blk.headers
            ]
            rec_keys = sorted(blk.records[0].keys()) if blk.records else []
            kv_keys = sorted(blk.kv_pairs.keys())[:25]
            skeleton.append(
                f"{blk.block_type}|H:{','.join(norm_headers)}"
                f"|R:{','.join(rec_keys)}|K:{','.join(kv_keys)}"
            )
        digest = hashlib.sha256("||".join(skeleton).encode("utf-8")).hexdigest()
        return digest[:16]
