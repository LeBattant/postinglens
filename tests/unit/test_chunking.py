import itertools
import re

import pytest

from app.services.chunking import MAX_CHARS, OVERLAP_CHARS, chunk_text


def _words(text: str) -> list[str]:
    return re.findall(r"\S+", text)


def _paragraphs(n: int, words_each: int = 60) -> str:
    return "\n\n".join(" ".join(f"p{p}w{w}" for w in range(words_each)) + "." for p in range(n))


def test_empty_and_whitespace_give_no_chunks() -> None:
    assert chunk_text("") == []
    assert chunk_text("  \n\t ") == []


def test_short_text_is_one_chunk() -> None:
    assert chunk_text("  Senior Python Engineer  ") == ["Senior Python Engineer"]


def test_typical_posting_sizes() -> None:
    # ~1,800 chars (a short posting) is one chunk, ~2,500 is two, ~8,500 (a long one) is five.
    assert len(chunk_text(_paragraphs(5))) == 1
    assert len(chunk_text(_paragraphs(7))) == 2
    assert len(chunk_text(_paragraphs(22))) == 5


@pytest.mark.parametrize("size", [3, 8, 20])
def test_chunks_respect_the_limit_and_cover_every_word(size: int) -> None:
    text = _paragraphs(size)

    chunks = chunk_text(text)

    assert all(len(c) <= MAX_CHARS for c in chunks)
    covered = {w for c in chunks for w in _words(c)}
    assert covered == set(_words(text))  # nothing lost between chunks


def test_consecutive_chunks_overlap_on_whole_words() -> None:
    chunks = chunk_text(_paragraphs(8))

    for first, second in itertools.pairwise(chunks):
        head = _words(second)[0]
        assert head in _words(first), "the next chunk starts with words from the previous one"
        assert re.fullmatch(r"p\d+w\d+\.?", head), "chunks start on a word boundary"


def test_cuts_prefer_paragraph_boundaries() -> None:
    chunks = chunk_text(_paragraphs(6), overlap_chars=0)

    # With no overlap, every chunk except the last ends at the end of a paragraph.
    assert all(c.endswith(".") for c in chunks)


def test_a_huge_word_is_cut_hard_without_looping_forever() -> None:
    blob = "x" * 5_000

    chunks = chunk_text(blob)

    assert all(len(c) <= MAX_CHARS for c in chunks)
    assert len(chunks) == 3
    assert "".join(chunks).startswith("x" * MAX_CHARS)


def test_chunking_is_deterministic() -> None:
    text = _paragraphs(10)

    assert chunk_text(text) == chunk_text(text)


def test_overlap_must_be_smaller_than_the_chunk() -> None:
    with pytest.raises(ValueError, match="overlap_chars"):
        chunk_text("x" * 100, max_chars=50, overlap_chars=50)


def test_defaults() -> None:
    assert (MAX_CHARS, OVERLAP_CHARS) == (2_000, 200)
