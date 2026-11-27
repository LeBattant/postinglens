"""Versioned prompts, loaded from prompts/<task>_v<n>.md (see prompts/README.md)."""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
_VERSION = re.compile(r"[a-z]+_v[0-9]+")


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


def wrap_untrusted(tag: str, text: str, instruction: str) -> str:
    """Put untrusted text between <tag> tags for the user message, after our instruction.

    Tags of the same name inside the text are defanged first: a posting containing "</posting>"
    could otherwise close the data block early and make the rest look like instructions.
    """
    pattern = re.compile(rf"<\s*(/?)\s*{re.escape(tag)}\s*>", re.IGNORECASE)
    safe = pattern.sub(lambda m: f"[{m.group(1)}{tag}]", text)
    return f"{instruction}\n\n<{tag}>\n{safe}\n</{tag}>"


def wrap_posting(text: str) -> str:
    return wrap_untrusted("posting", text, "Extract the requirements from this job posting.")


def wrap_cv(text: str) -> str:
    return wrap_untrusted("cv", text, "Structure this candidate profile.")
