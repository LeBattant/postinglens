"""Seed skill aliases (and optionally a demo user). Safe to run again at any time.

make seed                 # aliases only
make seed demo=1          # also create "Demo user" with an API key (printed once)
"""

import argparse

from app.db.session import get_sessionmaker
from app.services.seed import DEMO_USER, seed


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed skill aliases and demo data.")
    parser.add_argument("--demo-user", action="store_true", help=f"create {DEMO_USER!r} if missing")
    args = parser.parse_args()

    with get_sessionmaker()() as db:
        result = seed(db, demo_user=args.demo_user)

    print(
        f"Skill aliases: {result.aliases_written} written, {result.aliases_total} in the seed data"
    )
    if result.demo_key:
        print(f"{DEMO_USER} created. API key: {result.demo_key}")
        print("Save the key now: it cannot be shown again.")
    elif args.demo_user:
        print(f"{DEMO_USER} already exists (its key was shown when it was created).")


if __name__ == "__main__":
    main()
