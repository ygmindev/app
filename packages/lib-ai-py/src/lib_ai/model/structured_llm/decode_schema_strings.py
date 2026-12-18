import json
from typing import Any

from lib_shared.core.utils.base_model.base_model import BaseModel
from pydantic import PydanticUserError

from lib_ai.model.structured_llm.constants import (
    MAX_SCHEMA_DEPTH,
    SCHEMA_COMBINATORS,
    SCHEMA_CONTAINER_KINDS,
    SCHEMA_REF_PREFIX,
)


class _SchemaDecoder:
    """Decodes JSON-encoded strings back into objects/arrays where the schema expects them."""

    def __init__(self, schema: dict[str, Any]) -> None:
        self.definitions: dict[str, Any] = schema.get("$defs") or {}

    def _resolve(self, node: Any) -> Any:
        for _ in range(MAX_SCHEMA_DEPTH):
            if not isinstance(node, dict):
                return node
            ref = node.get("$ref")
            if not isinstance(ref, str) or not ref.startswith(SCHEMA_REF_PREFIX):
                return node
            node = self.definitions.get(ref.removeprefix(SCHEMA_REF_PREFIX))
            if node is None:
                return {}
        return {}

    @staticmethod
    def _options(node: dict[str, Any]) -> list[Any]:
        return [option for key in SCHEMA_COMBINATORS for option in node.get(key) or []]

    def _kinds(self, node: Any, depth: int = 0) -> set[str] | None:
        """JSON types the node accepts; None when unconstrained or unknown."""
        node = self._resolve(node)
        if not isinstance(node, dict) or depth > MAX_SCHEMA_DEPTH:
            return None
        if options := self._options(node):
            found: set[str] = set()
            for option in options:
                if (option_kinds := self._kinds(option, depth + 1)) is None:
                    return None
                found |= option_kinds
            return found
        if "enum" in node or "const" in node:
            values = node["enum"] if "enum" in node else [node["const"]]
            return {"string" if isinstance(value, str) else "other" for value in values}
        if (kind := node.get("type")) is not None:
            return set(kind) if isinstance(kind, list) else {kind}
        if "properties" in node or "additionalProperties" in node:
            return {"object"}
        if "items" in node or "prefixItems" in node:
            return {"array"}
        return None

    def _pick(self, node: Any, value: dict[str, Any] | list[Any]) -> Any:
        """The combinator option that best fits `value` (most overlapping keys for objects)."""
        node = self._resolve(node)
        if not isinstance(node, dict) or not (options := self._options(node)):
            return node
        want = "object" if isinstance(value, dict) else "array"
        matching = [option for option in options if want in (self._kinds(option) or {want})]
        if not matching:
            return {}
        if isinstance(value, dict) and len(matching) > 1:

            def overlap(option: Any) -> int:
                resolved = self._pick(option, value)
                props = resolved.get("properties") if isinstance(resolved, dict) else None
                return len(set(props or ()) & set(value))

            return self._pick(max(matching, key=overlap), value)
        return self._pick(matching[0], value)

    def decode(self, value: Any, node: Any) -> Any:
        if isinstance(value, str):
            text = value.strip()
            if text[:1] not in ("[", "{"):
                return value
            kinds = self._kinds(node)
            if kinds is not None and ("string" in kinds or not kinds & SCHEMA_CONTAINER_KINDS):
                return value
            try:
                loaded = json.loads(text)
            except json.JSONDecodeError:
                return value
            return self.decode(loaded, node) if isinstance(loaded, (dict, list)) else value

        if isinstance(value, dict):
            node = self._pick(node, value)
            props = node.get("properties") if isinstance(node, dict) else None
            extra = node.get("additionalProperties") if isinstance(node, dict) else None
            decoded: dict[Any, Any] = {}
            for key, item in value.items():
                if isinstance(props, dict) and key in props:
                    decoded[key] = self.decode(item, props[key])
                elif isinstance(extra, dict):
                    decoded[key] = self.decode(item, extra)
                elif props is None and extra is None:
                    decoded[key] = self.decode(item, {})
                else:
                    decoded[key] = item
            return decoded

        if isinstance(value, list):
            node = self._pick(node, value)
            if not isinstance(node, dict):
                return [self.decode(item, {}) for item in value]
            prefix = node.get("prefixItems")
            items = node.get("items", {})
            return [
                self.decode(
                    item,
                    prefix[index] if isinstance(prefix, list) and index < len(prefix) else items,
                )
                for index, item in enumerate(value)
            ]
        return value


def decode_schema_strings(value: Any, schema: type[BaseModel]) -> Any:
    """Decode JSON strings in `value` wherever `schema` expects an object or array."""
    try:
        json_schema = schema.model_json_schema()
    except PydanticUserError:
        return value
    return _SchemaDecoder(json_schema).decode(value, json_schema)
