import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATHS = sorted((REPOSITORY_ROOT / "backend").rglob("*.schema.json"))
FORMAT_CHECKER = FormatChecker()


def _load(path: Path) -> dict[str, object]:
    document: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
    return document


def _response_validator(schema: dict[str, object]) -> Draft202012Validator:
    return Draft202012Validator({**schema, "$ref": "#/$defs/response"}, format_checker=FORMAT_CHECKER)


@pytest.mark.parametrize("schema_path", SCHEMA_PATHS, ids=lambda path: path.name)
def test_contract_schema_synthetic_examples_are_valid(schema_path: Path) -> None:
    schema = _load(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FORMAT_CHECKER)
    definitions = schema.get("$defs", {})
    response = definitions.get("response", {}) if isinstance(definitions, dict) else {}
    request_examples = schema["examples"]
    response_examples = response.get("examples", []) if isinstance(response, dict) else []

    assert str(schema["$id"]).endswith(":" + schema_path.name.split(".")[1])
    assert isinstance(request_examples, list)
    assert request_examples
    assert all(validator.is_valid(example) for example in request_examples)
    assert all(_response_validator(schema).is_valid(example) for example in response_examples)


def test_contract_schemas_have_unique_identifiers() -> None:
    identifiers = [_load(path)["$id"] for path in SCHEMA_PATHS]

    assert len(identifiers) == len(set(identifiers))


def test_openapi_contract_is_valid_openapi_31() -> None:
    specification, _ = read_from_filename(str(REPOSITORY_ROOT / "backend/app_bff/contracts/openapi.yaml"))

    validate(specification)


def test_email_request_variable_outside_template_rejected() -> None:
    path = REPOSITORY_ROOT / "backend/notifications/email/contracts/email-request.v1.schema.json"
    schema = _load(path)
    examples = schema["examples"]
    assert isinstance(examples, list)
    example = examples[0]
    assert isinstance(example, dict)
    message = {**example, "variables": {"inviterEmail": "persona@ejemplo.test"}}

    assert not Draft202012Validator(schema, format_checker=FORMAT_CHECKER).is_valid(message)
