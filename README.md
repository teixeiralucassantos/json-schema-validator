# json-schema-validator

A simplified JSON Schema validator built from scratch: `type`,
`required`, `properties`, `additionalProperties`, `items`,
`minimum`/`maximum`, `minLength`/`maxLength`, and `enum` - enough to
validate realistic API request bodies without a full JSON Schema
implementation.

## Decisions worth knowing

- **`bool` is a subclass of `int` in Python, so `"integer"`/
  `"number"` explicitly exclude it, and `"boolean"` explicitly
  requires it.** A naive `isinstance(value, int)` check would let
  `True`/`False` silently pass as valid integers, and a genuine
  `"boolean"` schema would otherwise accept `0`/`1` as if they were
  real booleans - both directions are covered by their own dedicated
  test class.
- **Every violation is collected in a single validation pass,
  returned as a list, rather than raising on the first problem
  found.** The whole point of returning a list instead of an
  exception is so a caller (a web API, for example) can report
  *everything* wrong with a request body at once, instead of making
  the client fix one field, resubmit, hit the next error, and
  repeat.
- **`additionalProperties` defaults to `True` (allowed)**, matching
  real JSON Schema's own default - a schema that wants to reject
  anything outside its declared `properties` has to say so
  explicitly with `"additionalProperties": false`.
- **Array items and nested objects are validated recursively, with
  each error's path built up incrementally** (`tags[1]`,
  `[2].quantity`) - so a validation failure deep inside a batch
  payload's third item still points at exactly where the problem is.

## Usage

```python
from json_schema_validator import validate

schema = {
    "type": "object",
    "required": ["username", "age"],
    "properties": {
        "username": {"type": "string", "minLength": 3},
        "age": {"type": "integer", "minimum": 13},
    },
}
validate({"username": "ab", "age": 200}, schema)
# ["username: length 2 is less than minLength 3"]
```

## Tests

`pytest` (30 tests) plus an end-to-end demo: a realistic user-signup
request schema catching 5 distinct problems in one malformed request
in a single pass, a batch array-of-objects payload with correctly
indexed per-item errors, and the bool-vs-integer distinction in both
directions.

- `TestBooleanIntegerDistinction` is the direct regression coverage
  for the bool/int trap described above.
- `test_multiple_violations_are_all_reported_together` and the
  demo's 5-errors-in-one-pass example are the direct regression
  coverage for collecting every violation rather than stopping at
  the first.

## Known limitations

- Only the subset of JSON Schema keywords listed above is
  implemented - no `pattern` (regex), `oneOf`/`anyOf`/`allOf`,
  `$ref`, or numeric `multipleOf`.
- `required` and `properties` only apply when the value under
  validation is actually a `dict` (and similarly `items` only
  applies to a `list`) - there is no way to require that a value
  itself be an object independently of declaring its properties
  (use an explicit `"type": "object"` for that).
