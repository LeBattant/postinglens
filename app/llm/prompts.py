"""Versioned prompts, loaded from prompts/<task>_v<n>.md (see prompts/README.md)."""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
_VERSION = re.compile(r"[a-z]+_v[0-9]+")
# Any spelling of an opening or closing <posting> tag inside untrusted text.
_POSTING_TAG = re.compile(r"<\s*(/?)\s*posting\s*>", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Prompt:
    version: str  # e.g. "extract_v1", stored with every result
    text: str


@lru_cache
def load_prompt(version: str) -> Prompt:
    # The version also becomes a file name: only plain names, no paths.
    if not _VERSION.fullmatch(version):
        raise ValueError(f"invalid prompt version {version!r}")
    path = PROMPTS_DIR / f"{version}.md"
    if not path.is_file():
        raise ValueError(f"unknown prompt version {version!r}")
    return Prompt(version=version, text=path.read_text(encoding="utf-8").strip())


def wrap_posting(text: str) -> str:
    """Put untrusted posting text between <posting> tags for the user message.

    Tags inside the text are defanged first: a posting containing "</posting>" could otherwise
    close the data block early and make the rest look like instructions.
    """
    safe = _POSTING_TAG.sub(lambda m: f"[{m.group(1)}posting]", text)
    return f"Extract the requirements from this job posting.\n\n<posting>\n{safe}\n</posting>"
