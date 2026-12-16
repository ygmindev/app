from datetime import date
from typing import Any

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import (
    PayloadFormat,
    SemanticBlockType,
    TransportStatus,
)


class RawPayload(BaseModel):
    url: str
    transport_name: str = Field(default="http")
    status: TransportStatus = Field(default=TransportStatus.SUCCESS)
    http_status: int | None = Field(default=None)
    content_type: str | None = Field(default=None)
    detected_format: PayloadFormat = Field(default=PayloadFormat.AUTO)
    text: str = Field(default="")
    latency_ms: float = Field(default=0.0)
    error_message: str | None = Field(default=None)


class SemanticBlock(BaseModel):
    block_id: str
    block_type: SemanticBlockType
    title: str | None = Field(default=None)
    context_date: date | None = Field(default=None)
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    records: list[dict[str, Any]] = Field(default_factory=list)
    kv_pairs: dict[str, str] = Field(default_factory=dict)
    text: str | None = Field(default=None)
    signal_score: float = Field(default=0.0)

    def to_compact_prompt_str(self, max_chars: int = 3500) -> str:
        parts: list[str] = [f"[{self.block_id} | {self.block_type}]"]
        if self.title:
            parts.append(f"Title: {self.title}")
        if self.context_date:
            parts.append(f"ContextDate: {self.context_date.isoformat()}")
        if self.headers or self.rows:
            if self.headers:
                parts.append(" | ".join(self.headers))
                parts.append("-" * min(60, len(" | ".join(self.headers))))
            for row in self.rows[:40]:
                parts.append(" | ".join(row))
        if self.records:
            for rec in self.records[:30]:
                compact_rec = {
                    k: v for k, v in rec.items() if v is not None and str(v) != ""
                }
                parts.append(str(compact_rec))
        if self.kv_pairs:
            for k, v in list(self.kv_pairs.items())[:50]:
                parts.append(f"{k}: {v}")
        if self.text:
            parts.append(self.text)
        joined = "\n".join(parts)
        return joined[:max_chars]


class DistilledDocument(BaseModel):
    url: str
    page_title: str | None = Field(default=None)
    context_date: date | None = Field(default=None)
    detected_format: PayloadFormat = Field(default=PayloadFormat.HTML)
    layout_fingerprint: str
    is_unhydrated_shell: bool = Field(default=False)
    blocks: list[SemanticBlock] = Field(default_factory=list)

    def to_llm_context(self, max_total_chars: int = 12_000) -> str:
        ranked = sorted(self.blocks, key=lambda b: b.signal_score, reverse=True)
        header = [f"URL: {self.url}"]
        if self.page_title:
            header.append(f"PageTitle: {self.page_title}")
        if self.context_date:
            header.append(f"PageContextDate: {self.context_date.isoformat()}")
        sections = ["\n".join(header)]
        used = len(sections[0])
        for block in ranked:
            rendered = block.to_compact_prompt_str(
                max_chars=min(4000, max(800, max_total_chars - used))
            )
            if used + len(rendered) > max_total_chars and len(sections) > 1:
                break
            sections.append(rendered)
            used += len(rendered)
        return "\n\n".join(sections)
