import pytest
from pydantic import BaseModel, Field

from app.llm.schema import StrictModel, strict_json_schema


class Inner(StrictModel):
    value: int


class Outer(StrictModel):
    inner: Inner
    items: list[Inner]
    maybe: Inner | None


def test_nested_strict_models_pass_and_titles_are_gone() -> None:
    schema = strict_json_schema(Outer)

    assert "title" not in schema
    assert "title" not in schema["$defs"]["Inner"]
    assert schema["required"] == ["inner", "items", "maybe"]


def test_fields_named_like_keywords_are_not_mistaken_for_keywords() -> None:
    class Weird(StrictModel):
        default: str
        properties: str
        title: str

    schema = strict_json_schema(Weird)

    assert set(schema["properties"]) == {"default", "properties", "title"}


def test_a_nested_model_that_allows_extra_fields_is_rejected() -> None:
    class Loose(BaseModel):
        value: int

    class Parent(StrictModel):
        child: Loose

    with pytest.raises(
        ValueError, match=r"Parent\.\$defs\.Loose: objects must forbid extra fields"
    ):
        strict_json_schema(Parent)


def test_a_field_with_a_default_is_rejected_as_not_required() -> None:
    class WithDefault(StrictModel):
        tags: list[str] = Field(default_factory=list)

    with pytest.raises(ValueError, match=r"fields \['tags'\] have defaults"):
        strict_json_schema(WithDefault)


def test_a_default_keyword_in_a_required_field_is_rejected() -> None:
    class Sneaky(StrictModel):
        level: str = Field(json_schema_extra={"default": "B2"})  # required, but schema has one

    with pytest.raises(ValueError, match=r"Sneaky\.level: defaults are not allowed"):
        strict_json_schema(Sneaky)
