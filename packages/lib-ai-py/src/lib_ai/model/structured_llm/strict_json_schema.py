from typing import Any

from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.model.structured_llm.constants import (
    JSON_TEXT_HINT,
    SCHEMA_COMBINATORS,
    SCHEMA_NAME_RE,
)


def _titled(schema: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    return {**schema, "title": source["title"]} if "title" in source else schema


def _strict_node(node: Any) -> Any:
    if not isinstance(node, dict):
        return node
    schema = {key: value for key, value in node.items() if key != "default"}
    if "$ref" in schema:
        return schema
    combinators = [key for key in SCHEMA_COMBINATORS if key in schema]
    for combinator in combinators:
        schema[combinator] = [_strict_node(option) for option in schema[combinator]]
    if combinators or "enum" in schema or "const" in schema:
        return schema

    match schema.get("type"):
        case None:
            any_value = [{"type": kind} for kind in ("string", "number", "boolean", "null")]
            return _titled({"anyOf": any_value, "description": JSON_TEXT_HINT}, schema)
        case "object" if not schema.get("properties"):
            return _titled({"description": JSON_TEXT_HINT, "type": "string"}, schema)
        case "object":
            schema["properties"] = {
                name: _strict_node(prop) for name, prop in schema["properties"].items()
            }
            schema["additionalProperties"] = False
        case "array":
            schema["items"] = _strict_node(schema.get("items") or {})
    return schema


def strict_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    """A provider-strict JSON schema: no defaults, closed objects, free-form values as strings."""
    raw = model.model_json_schema()
    definitions = raw.pop("$defs", None)
    schema = _strict_node(raw)
    if definitions:
        schema["$defs"] = {name: _strict_node(value) for name, value in definitions.items()}
    title = SCHEMA_NAME_RE.sub("_", str(schema.get("title") or model.__name__)).strip("_")
    schema["title"] = title or "Result"
    return schema
