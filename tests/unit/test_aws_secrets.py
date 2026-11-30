"""Settings from Secrets Manager for the Lambda function, against moto (no AWS account)."""

import json
from collections.abc import Iterator

import boto3
import pytest
from moto import mock_aws
from mypy_boto3_secretsmanager import SecretsManagerClient

from app.core.aws_secrets import SecretFormatError, load_secret_into_environ

NAME = "postinglens/app"


@pytest.fixture
def secrets() -> Iterator[SecretsManagerClient]:
    with mock_aws():  # an in-memory Secrets Manager, no network or AWS account involved
        yield boto3.client("secretsmanager", region_name="us-west-2")


def test_without_a_secret_id_nothing_is_loaded() -> None:
    env: dict[str, str] = {}

    # No client given and none needed: AWS is never called.
    assert load_secret_into_environ(env) == []
    assert env == {}


def test_secret_values_become_environment_variables(secrets: SecretsManagerClient) -> None:
    secrets.create_secret(
        Name=NAME,
        SecretString=json.dumps(
            {"DATABASE_URL": "postgresql+psycopg://app:pw@db/x", "openai_api_key": "sk-test"}
        ),
    )
    env = {"APP_SECRET_ID": NAME}

    loaded = load_secret_into_environ(env, secrets)

    assert loaded == ["DATABASE_URL", "OPENAI_API_KEY"]
    assert env["DATABASE_URL"] == "postgresql+psycopg://app:pw@db/x"
    assert env["OPENAI_API_KEY"] == "sk-test"  # names are upper-cased


def test_a_variable_already_set_wins_over_the_secret(secrets: SecretsManagerClient) -> None:
    secrets.create_secret(Name=NAME, SecretString=json.dumps({"LOG_LEVEL": "INFO"}))
    env = {"APP_SECRET_ID": NAME, "LOG_LEVEL": "DEBUG"}

    assert load_secret_into_environ(env, secrets) == []
    assert env["LOG_LEVEL"] == "DEBUG"


@pytest.mark.parametrize(
    "secret_string",
    ["not json, sk-should-not-appear", '["a", "list"]', '{"PORT": 8000}'],
)
def test_a_malformed_secret_fails_without_quoting_it(
    secrets: SecretsManagerClient, secret_string: str
) -> None:
    secrets.create_secret(Name=NAME, SecretString=secret_string)
    env = {"APP_SECRET_ID": NAME}

    with pytest.raises(SecretFormatError) as raised:
        load_secret_into_environ(env, secrets)

    assert "sk-should-not-appear" not in str(raised.value)
    assert raised.value.__cause__ is None
    assert env == {"APP_SECRET_ID": NAME}
