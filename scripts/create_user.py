"""Create a user with an API key and print the key once.

    uv run python -m scripts.create_user --name "Demo user"
    make user name="Demo user"

Uses DATABASE_URL, like the app. The key is not stored in plain text, so it cannot be shown again.
"""

import argparse

from app.db.session import get_sessionmaker
from app.services.api_keys import create_user_with_key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--name", required=True, help="display name of the user")
    parser.add_argument("--key-name", default="default", help="label for the key")
    args = parser.parse_args()

    with get_sessionmaker()() as db:
        user, plain_key = create_user_with_key(db, name=args.name, key_name=args.key_name)

    print(f"User:    {user.name} ({user.id})")
    print(f"API key: {plain_key}")
    print("Save the key now: it cannot be shown again.")


if __name__ == "__main__":
    main()
