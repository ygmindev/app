import re

JSON_TEXT_HINT = "JSON-encode objects and arrays as a string."

SCHEMA_COMBINATORS = ("anyOf", "oneOf", "allOf")

SCHEMA_CONTAINER_KINDS = frozenset({"object", "array"})

SCHEMA_NAME_RE = re.compile(r"[^A-Za-z0-9_-]+")

SCHEMA_REF_PREFIX = "#/$defs/"

MAX_SCHEMA_DEPTH = 32
