import pytest

from json_schema_validator import validate


class TestBasicTypes:
    def test_matching_type_passes(self):
        assert validate("hello", {"type": "string"}) == []

    def test_mismatched_type_fails(self):
        errors = validate(42, {"type": "string"})
        assert len(errors) == 1
        assert "expected type 'string'" in errors[0]

    def test_a_list_of_allowed_types_accepts_any_one_of_them(self):
        schema = {"type": ["string", "null"]}
        assert validate("hi", schema) == []
        assert validate(None, schema) == []
        assert validate(5, schema) != []

    @pytest.mark.parametrize(
        "value, type_name",
        [("x", "string"), (5, "integer"), (5.5, "number"), (True, "boolean"), ([], "array"), ({}, "object"), (None, "null")],
    )
    def test_every_type_accepts_its_own_matching_value(self, value, type_name):
        assert validate(value, {"type": type_name}) == []


class TestBooleanIntegerDistinction:
    """bool is a subclass of int in Python - a naive isinstance
    check would let True/False pass as valid integers, and would
    let 0/1 pass as valid booleans. Both must be explicitly
    excluded."""

    def test_a_bool_is_not_accepted_as_an_integer(self):
        assert validate(True, {"type": "integer"}) != []
        assert validate(False, {"type": "integer"}) != []

    def test_an_int_is_not_accepted_as_a_boolean(self):
        assert validate(1, {"type": "boolean"}) != []
        assert validate(0, {"type": "boolean"}) != []

    def test_a_bool_is_not_accepted_as_a_number(self):
        assert validate(True, {"type": "number"}) != []


class TestNumericConstraints:
    def test_minimum_violation(self):
        errors = validate(5, {"type": "integer", "minimum": 10})
        assert len(errors) == 1

    def test_maximum_violation(self):
        errors = validate(100, {"type": "integer", "maximum": 50})
        assert len(errors) == 1

    def test_value_within_range_passes(self):
        assert validate(25, {"type": "integer", "minimum": 0, "maximum": 50}) == []


class TestLengthConstraints:
    def test_min_length_violation_on_a_string(self):
        errors = validate("", {"type": "string", "minLength": 1})
        assert len(errors) == 1

    def test_max_length_violation_on_an_array(self):
        errors = validate([1, 2, 3, 4], {"type": "array", "maxLength": 3})
        assert len(errors) == 1

    def test_length_within_bounds_passes(self):
        assert validate("abc", {"type": "string", "minLength": 1, "maxLength": 5}) == []


class TestEnum:
    def test_a_value_in_the_enum_passes(self):
        assert validate("admin", {"enum": ["admin", "user"]}) == []

    def test_a_value_not_in_the_enum_fails(self):
        errors = validate("superadmin", {"enum": ["admin", "user"]})
        assert len(errors) == 1


class TestObjectProperties:
    SCHEMA = {
        "type": "object",
        "required": ["name", "age"],
        "properties": {
            "name": {"type": "string", "minLength": 1},
            "age": {"type": "integer", "minimum": 0},
        },
        "additionalProperties": False,
    }

    def test_a_fully_valid_object_passes(self):
        assert validate({"name": "Alice", "age": 30}, self.SCHEMA) == []

    def test_a_missing_required_property_is_reported(self):
        errors = validate({"age": 30}, self.SCHEMA)
        assert any("missing required property 'name'" in e for e in errors)

    def test_an_invalid_nested_property_is_reported_with_its_path(self):
        errors = validate({"name": "Alice", "age": -5}, self.SCHEMA)
        assert any(e.startswith("age:") for e in errors)

    def test_an_unexpected_additional_property_is_rejected(self):
        errors = validate({"name": "Alice", "age": 30, "extra": 1}, self.SCHEMA)
        assert any("additional property 'extra'" in e for e in errors)

    def test_additional_properties_are_allowed_by_default(self):
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        assert validate({"name": "Alice", "extra": 1}, schema) == []

    def test_multiple_violations_are_all_reported_together(self):
        """Collecting every violation in one pass, rather than
        stopping at the first, is the whole point of returning a
        list instead of raising on the first problem found."""
        errors = validate({"age": -5, "extra": 1}, self.SCHEMA)
        assert len(errors) >= 3  # missing name, invalid age, disallowed extra


class TestArrayItems:
    def test_every_item_matching_the_items_schema_passes(self):
        schema = {"type": "array", "items": {"type": "integer"}}
        assert validate([1, 2, 3], schema) == []

    def test_a_mismatched_item_is_reported_with_its_index(self):
        schema = {"type": "array", "items": {"type": "integer"}}
        errors = validate([1, "two", 3], schema)
        assert any("[1]" in e for e in errors)

    def test_nested_object_items_are_validated_recursively(self):
        schema = {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id"],
                "properties": {"id": {"type": "integer"}},
            },
        }
        errors = validate([{"id": 1}, {}], schema)
        assert any("[1]" in e and "id" in e for e in errors)
