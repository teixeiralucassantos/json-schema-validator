"""A simplified JSON Schema validator: supports `type`, `required`,
`properties`, `additionalProperties`, `items`, `minimum`/`maximum`,
`minLength`/`maxLength`, and `enum` - enough to validate realistic
API payloads without pulling in a full JSON Schema implementation."""

from __future__ import annotations

__all__ = ["validate"]

_TYPE_CHECKERS = {
    "string": lambda v: isinstance(v, str),
    # bool is a subclass of int in Python, so "integer"/"number"
    # must explicitly exclude it - otherwise True/False would
    # incorrectly pass as valid integers, and a genuine "boolean"
    # schema would also accept 0/1 as if they were booleans.
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
    "null": lambda v: v is None,
}


def _type_matches(value, expected_type: str) -> bool:
    checker = _TYPE_CHECKERS.get(expected_type)
    if checker is None:
        raise ValueError(f"unknown schema type: {expected_type!r}")
    return checker(value)


def _validate_node(value, schema: dict, path: str, errors: list[str]) -> None:
    expected_type = schema.get("type")
    if expected_type is not None:
        types = [expected_type] if isinstance(expected_type, str) else expected_type
        if not any(_type_matches(value, t) for t in types):
            errors.append(f"{path}: expected type {expected_type!r}, got {type(value).__name__}")
            return  # further checks below assume the type already matches

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of the allowed values {schema['enum']!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: {value} is less than the minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: {value} is greater than the maximum {schema['maximum']}")

    if isinstance(value, (str, list)):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: length {len(value)} is less than minLength {schema['minLength']}")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: length {len(value)} is greater than maxLength {schema['maxLength']}")

    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for required_key in schema.get("required", []):
            if required_key not in value:
                errors.append(f"{path}: missing required property {required_key!r}")

        for key, item_value in value.items():
            item_path = f"{path}.{key}" if path else key
            if key in properties:
                _validate_node(item_value, properties[key], item_path, errors)
            elif schema.get("additionalProperties", True) is False:
                errors.append(f"{item_path}: additional property {key!r} is not allowed")

    if isinstance(value, list) and "items" in schema:
        for index, element in enumerate(value):
            _validate_node(element, schema["items"], f"{path}[{index}]", errors)


def validate(data, schema: dict) -> list[str]:
    """Returns a list of human-readable error messages, one per
    violation found - an empty list means `data` is valid. Multiple
    violations are all collected in a single pass rather than
    stopping at the first one, so a caller can report everything
    wrong with a payload at once instead of needing to fix and
    resubmit repeatedly."""
    errors: list[str] = []
    _validate_node(data, schema, "", errors)
    return errors
