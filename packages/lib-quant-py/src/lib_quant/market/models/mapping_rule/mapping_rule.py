import json
from pathlib import Path
from urllib.parse import urlparse

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.private_field.private_field import PrivateField

from lib_quant.market.constants import SemanticBlockType

class MappingRule(BaseModel):
    """
    Deterministic extraction rule learned/synthesized for a specific structural layout.

    Keyed by (domain, host, layout_fingerprint) so when a website's DOM/JSON skeleton
    remains unchanged, extraction runs deterministically in <1ms without calling an LLM.
    If the site redesigns its DOM, layout_fingerprint changes and HybridExtractor
    automatically re-learns a fresh MappingRule.
    """

    domain: str
    host: str
    layout_fingerprint: str
    block_type: SemanticBlockType
    block_index: int = Field(default=0)
    field_map: dict[str, str] = Field(default_factory=dict)
    static_values: dict[str, str] = Field(default_factory=dict)
    wide_key_map: dict[str, str] = Field(default_factory=dict)
    wide_value_field: str | None = Field(default=None)

class RuleCache(BaseModel):
    """In-memory + optional JSON-persisted store of deterministic MappingRules."""

    storage_path: Path | None = Field(default=None)
    _rules: dict[str, MappingRule] = PrivateField(default_factory=dict)

    def model_post_init(self, __context: object) -> None:
        if self.storage_path is not None and self.storage_path.exists():
            try:
                raw = json.loads(self.storage_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self._rules = {
                        k: MappingRule.model_validate(v) for k, v in raw.items()
                    }
            except Exception:
                self._rules = {}

    @staticmethod
    def make_key(domain: str, url: str, layout_fingerprint: str) -> str:
        host = urlparse(url).netloc.lower() or url
        return f"{domain.upper()}::{host}::{layout_fingerprint}"

    def get(
        self,
        domain: str,
        url: str,
        layout_fingerprint: str,
    ) -> MappingRule | None:
        return self._rules.get(self.make_key(domain, url, layout_fingerprint))

    def put(self, rule: MappingRule, url: str | None = None) -> None:
        key = (
            self.make_key(rule.domain, url, rule.layout_fingerprint)
            if url
            else (
                f"{rule.domain.upper()}::{rule.host.lower()}::{rule.layout_fingerprint}"
            )
        )
        self._rules[key] = rule
        if self.storage_path is not None:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            serialized = {k: v.model_dump(mode="json") for k, v in self._rules.items()}
            self.storage_path.write_text(
                json.dumps(serialized, indent=2),
                encoding="utf-8",
            )

    def __len__(self) -> int:
        return len(self._rules)
