"""Settings from AWS Secrets Manager, for the Lambda function (infra/README.md, step 3.3).

On AWS the database URL and the OpenAI key live in one Secrets Manager secret, a JSON object
such as `{"DATABASE_URL": "...", "OPENAI_API_KEY": "..."}`, not in the function's environment
variables, where anyone who can read the function's configuration would see them. The function
gets only the secret's name, in `APP_SECRET_ID`. At cold start, before the settings are read,
`load_secret_into_environ` copies the secret's values into the environment, and `Settings`
then reads them like any other variable. Without `APP_SECRET_ID` (local development, tests)
it does nothing.
"""

import json
import os
from collections.abc import MutableMapping
from typing import TYPE_CHECKING

import boto3

if TYPE_CHECKING:
    from mypy_boto3_secretsmanager import SecretsManagerClient

ID_VARIABLE = "APP_SECRET_ID"


class SecretFormatError(RuntimeError):
    """The secret is not a JSON object of string values."""


def load_secret_into_environ(
    environ: MutableMapping[str, str] | None = None,
    client: "SecretsManagerClient | None" = None,
) -> list[str]:
    """Copy the values of the secret named in APP_SECRET_ID into the environment.

    A variable already set in the environment wins over the secret, so one value can be
    overridden on the function without editing the secret. Returns the names that were set
    (names only: the values are never logged).
    """
    env = os.environ if environ is None else environ
    secret_id = env.get(ID_VARIABLE)
    if not secret_id:
        return []

    secrets = client if client is not None else boto3.client("secretsmanager")
    raw = secrets.get_secret_value(SecretId=secret_id)["SecretString"]
    try:
        values = json.loads(raw)
    except json.JSONDecodeError:
        # `from None`: the parser's message can quote part of the secret.
        raise SecretFormatError(f"secret {secret_id!r} is not valid JSON") from None
    if not isinstance(values, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in values.items()
    ):
        raise SecretFormatError(f"secret {secret_id!r} must be a JSON object of strings")

    loaded = []
    for key, value in values.items():
        name = key.upper()
        if name not in env:
            env[name] = value
            loaded.append(name)
    return loaded
