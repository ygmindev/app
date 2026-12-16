from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import PayloadFormat


class SourceEndpoint(BaseModel):
    name: str
    url: str
    headers: dict[str, str] = Field(default_factory=dict)
    format_hint: PayloadFormat = Field(default=PayloadFormat.AUTO)
    static_hints: dict[str, str] = Field(default_factory=dict)


class MarketSource(BaseModel):
    name: str
    url: str | None = Field(default=None)
    url_template: str | None = Field(default=None)
    symbol_by_key: dict[str, str] = Field(default_factory=dict)
    format_hint: PayloadFormat = Field(default=PayloadFormat.AUTO)
    headers: dict[str, str] = Field(default_factory=dict)
    static_hints: dict[str, str] = Field(default_factory=dict)

    def expand_endpoints(
        self,
        needed_keys: set[str] | None = None,
    ) -> list[SourceEndpoint]:
        if self.url_template and self.symbol_by_key:
            endpoints: list[SourceEndpoint] = []
            for key, symbol in self.symbol_by_key.items():
                if needed_keys is not None and key not in needed_keys:
                    continue
                rendered_url = self.url_template.format(symbol=symbol, key=key)
                endpoints.append(
                    SourceEndpoint(
                        name=f"{self.name}[{key}]",
                        url=rendered_url,
                        headers=dict(self.headers),
                        format_hint=self.format_hint,
                        static_hints={**self.static_hints, "record_key": key},
                    )
                )
            return endpoints

        if self.url:
            return [
                SourceEndpoint(
                    name=self.name,
                    url=self.url,
                    headers=dict(self.headers),
                    format_hint=self.format_hint,
                    static_hints=dict(self.static_hints),
                )
            ]
        return []
