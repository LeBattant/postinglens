"""Write the API's OpenAPI schema to frontend/openapi.json, the source of the frontend's types.

    uv run python -m scripts.export_openapi          # write it (make types does this, then npm)
    uv run python -m scripts.export_openapi --check  # fail if the file is out of date (CI)

The frontend generates `src/api/schema.d.ts` from this file with openapi-typescript, so a change
to an endpoint or a model shows up as a TypeScript error where the frontend uses it. Both files
are committed; CI checks that neither has drifted from the code.
"""

import argparse
import json
import sys
from pathlib import Path

from app.main import create_app

OUTPUT = Path(__file__).resolve().parents[1] / "frontend" / "openapi.json"


def render() -> str:
    # Sorted keys and a final newline: the file only changes when the schema does, and the
    # pre-commit end-of-file hook leaves it alone.
    return json.dumps(create_app().openapi(), indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if the file is out of date")
    args = parser.parse_args(argv)

    schema = render()
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != schema:
            print(f"{OUTPUT.name} is out of date: run `make types` and commit the result.")
            return 1
        print(f"{OUTPUT.name} is up to date.")
        return 0

    OUTPUT.write_text(schema, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
