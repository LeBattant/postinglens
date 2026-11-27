"""JSON schemas for the model, generated from Pydantic models.

Used for tool arguments (app/llm/tools.py) and for structured final answers (extraction). Both go
through OpenAI's strict mode, which accepts a subset of JSON Schema: every object forbids extra
fields and lists every property as required, and there are no defaults.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    """Base class for models whose schema is sent to the model in strict mode.

    `extra="forbid"` produces `additionalProperties: false`. Fields must not have defaults: use
    `X | None` (still required, may be null) for values that can be missing.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)


def strict_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    """The model's JSON schema without titles, checked against strict-mode rules.

    Raises ValueError on a schema strict mode would reject, so a mistake fails when the module is
    imported instead of as a 400 from the provider at request time.
    """
    schema: dict[str, Any] = _without_titles(model.model_json_schema())
    _check_strict(schema, path=model.__name__)
    for name, definition in schema.get("$defs", {}).items():
        _check_strict(definition, path=f"{model.__name__}.$defs.{name}")
    return schema


def _without_titles(schema: Any) -> Any:
    """Drop Pydantic's auto-generated "title" keywords: noise for the model, and tokens on every
    call. Only keywords are removed; a property that is literally named "title" stays."""
    if isinstance(schema, dict):
        cleaned = {}
        for key, value in schema.items():
            if key == "title" and isinstance(value, str):
                continue
            if key in ("properties", "$defs") and isinstance(value, dict):
                cleaned[key] = {name: _without_titles(sub) for name, sub in value.items()}
            else:
                cleaned[key] = _without_titles(value)
        return cleaned
    if isinstance(schema, list):
        return [_without_titles(item) for item in schema]
    return schema


def _check_strict(schema: Any, path: str) -> None:
    """Walk the schema positions only (properties, items, anyOf...), never property *names*: a
    field called "default" or "properties" must not be mistaken for a keyword."""
    if not isinstance(schema, dict):
        return
    if "default" in schema:
        raise ValueError(f"{path}: defaults are not allowed in strict schemas")
    properties = schema.get("properties")
    if schema.get("type") == "object" or properties is not None:
        if schema.get("additionalProperties") is not False:
            raise ValueError(f"{path}: objects must forbid extra fields (use StrictModel)")
        missing = set(properties or {}) - set(schema.get("required", []))
        if missing:
            raise ValueError(
                f"{path}: fields {sorted(missing)} have defaults; strict mode needs every field "
                "to be required (use `X | None` without a default)"
            )
        for name, sub in (properties or {}).items():
            _check_strict(sub, f"{path}.{name}")
    if "items" in schema:
        _check_strict(schema["items"], f"{path}[]")
    for keyword in ("anyOf", "allOf", "oneOf"):
        for index, sub in enumerate(schema.get(keyword, [])):
            _check_strict(sub, f"{path}.{keyword}[{index}]")
