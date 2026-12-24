"""check_report: first the JSON schema, then the rules that tie fields together.

The messages are shown in the interface and sent back to the model as correction instructions.
"""

import json
from pathlib import Path

SCHEMA_PATH = Path(__file__).parents[1] / "data" / "schemas" / "dmsa_report.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text())

# shortcut: checks only the keywords the schema uses (jsonschema is not installed) and refuses
# any other one; switch to jsonschema if the schema needs more.
KEYWORDS = {
    "$schema",
    "$defs",
    "$ref",
    "title",
    "description",
    "type",
    "enum",
    "required",
    "properties",
    "additionalProperties",
    "minProperties",
    "items",
}
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _schema_errors(value: object, schema: dict, path: str = "") -> list[str]:
    unknown = schema.keys() - KEYWORDS
    if unknown:
        raise ValueError(f"schema keyword is not checked: {sorted(unknown)}")
    if "$ref" in schema:
        return _schema_errors(value, SCHEMA["$defs"][schema["$ref"].rsplit("/", 1)[1]], path)

    def error(message: str) -> str:
        return f"{path}: {message}" if path else message

    if "type" in schema:
        names = [schema["type"]] if isinstance(schema["type"], str) else schema["type"]
        if not isinstance(value, tuple(TYPES[name] for name in names)):
            return [error(f"must be {' or '.join(names)}")]
    if "enum" in schema and value not in schema["enum"]:
        return [error(f"{json.dumps(value)} is not one of {json.dumps(schema['enum'])}")]

    errors = []
    if isinstance(value, dict):
        fields = schema.get("properties", {})
        errors += [
            error(f"missing field: {k}") for k in schema.get("required", []) if k not in value
        ]
        if len(value) < schema.get("minProperties", 0):
            errors.append(error(f"needs at least {schema['minProperties']} field(s)"))
        for key, item in value.items():
            if key in fields:
                errors += _schema_errors(item, fields[key], f"{path}.{key}" if path else key)
            elif schema.get("additionalProperties") is False:
                errors.append(error(f"unknown field: {key}"))
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors += _schema_errors(item, schema["items"], f"{path}[{index}]")
    return errors


def _kidney_errors(side: str, kidney: dict) -> list[str]:
    """Contradictions inside one kidney. Only called once the schema has passed."""
    defects = kidney["defects"]
    rules = [
        (
            defects["present"] is True and not defects["sites"],
            "defects.present is true but no sites are listed",
        ),
        (
            defects["present"] is not True and defects["sites"],
            "sites are listed but defects.present is not true",
        ),
        (
            kidney["uptake"] != "reduced"
            and (kidney["uptake_severity"] or kidney["uptake_extent"]),
            "uptake_severity and uptake_extent are only for reduced uptake",
        ),
        (
            kidney["size"] in (None, "normal") and kidney["size_severity"],
            "size_severity is only for an abnormal size",
        ),
        (
            kidney["status"] == "not_visualized"
            and (
                kidney["position"]
                or kidney["size"]
                or kidney["uptake"] not in (None, "absent")
                or defects["present"] is not None
            ),
            "a kidney that is not visualized cannot have other findings",
        ),
    ]
    return [f"{side}: {message}" for broken, message in rules if broken]


def check_report(report: dict) -> list[str]:
    """Error messages; empty means the report is valid."""
    errors = _schema_errors(report, SCHEMA)
    if errors:
        return errors
    return [e for side, kidney in report["kidneys"].items() for e in _kidney_errors(side, kidney)]
