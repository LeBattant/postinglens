"""Split posting text into overlapping chunks for embedding (sizes explained in ADR-011).

Chunks are measured in characters, not tokens: about 4 characters per English token, so 2,000
characters is roughly 500 tokens. That avoids a tokenizer dependency for a limit that only needs
to be approximately right (the embedding model accepts 8,191 tokens per input).
"""

MAX_CHARS = 2_000  # ~500 tokens: one section of a posting (requirements, benefits) per chunk
OVERLAP_CHARS = 200  # ~10%: a sentence cut at a boundary still appears whole in one chunk

# Where to cut, best first. A cut is only taken in the last part of the window, so chunks do not
# become tiny just because a paragraph ends early.
_BREAKS = ("\n\n", "\n", ". ", "; ", ", ", " ")
_MIN_FILL = 0.6


def chunk_text(
    text: str, *, max_chars: int = MAX_CHARS, overlap_chars: int = OVERLAP_CHARS
) -> list[str]:
    if overlap_chars >= max_chars:
        raise ValueError("overlap_chars must be smaller than max_chars")
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    chunks = []
    start = 0
    while True:
        end = min(start + max_chars, len(text))
        if end < len(text):
            end = _best_break(text, start, end, max_chars)
        chunks.append(text[start:end].strip())
        if end >= len(text):
            return chunks
        # Step back by the overlap, then forward to the next word start, so a chunk never begins
        # in the middle of a word. Always move forward, even if the overlap would undo the step.
        start = max(_next_word_start(text, end - overlap_chars, end), start + 1)


def _best_break(text: str, start: int, end: int, max_chars: int) -> int:
    earliest = start + int(max_chars * _MIN_FILL)
    for separator in _BREAKS:
        cut = text.rfind(separator, earliest, end)
        if cut != -1:
            return cut + len(separator)
    return end  # one very long "word" (a URL, a token dump): cut it hard


def _next_word_start(text: str, position: int, limit: int) -> int:
    if position <= 0 or text[position - 1].isspace():
        return max(position, 0)
    space = next((i for i in range(position, limit) if text[i].isspace()), None)
    if space is None:
        return position  # no space before the limit: start mid-word rather than not overlap
    while space < limit and text[space].isspace():
        space += 1
    return space
