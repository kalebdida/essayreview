"""Section-aware overlapping chunking. Chunks never cross a top-level section boundary."""
import re
from collections import Counter
from dataclasses import dataclass

from .extract import Block

# Sections with nothing to teach a student writer: no lessons are read from them and reviews don't look them up.
SKIP_SECTION = re.compile(r"\b(copyright|contents|index|bibliography|references|acknowledge?ments?|about the authors?|also by|dedication|praise for|endnotes|"
                          r"permissions|colophon|glossary|gutenberg|terms of use|spellings?|misspell\w*|misused|punctuation|capitali[sz]ation|typography)\b", re.I)

# Of those, the parts that are short in every book. A longer one isn't what its title says: the file doesn't mark where the next chapter starts.
SHORT_PART = re.compile(r"\b(copyright|contents|dedication|acknowledge?ments?|about the authors?|also by|praise for|permissions|colophon)\b", re.I)
SHORT_PART_MAX = 10  # passages of about 220 words


def skippable(section: str) -> bool:
    """Front and back matter, and lists of spelling or usage. The first level is often the book's own title, so it counts only when it stands alone."""
    parts = (section or "").split(" › ")
    return any(SKIP_SECTION.search(p) for p in (parts[1:] or parts))


@dataclass
class Chunk:
    text: str
    section: str
    page_start: int | None
    page_end: int | None

    @property
    def tokens(self) -> int:
        return int(len(self.text.split()) * 1.33)


def chunk_blocks(blocks: list[Block], target_words: int = 220, overlap_words: int = 40) -> list[Chunk]:
    chunks: list[Chunk] = []
    path: dict[int, str] = {}
    buf: list[tuple[str, int | None]] = []
    state = {"tail_only": False}

    def section_label() -> str:
        return " › ".join(path[k] for k in sorted(path))[:480]

    def emit(final: bool = False):
        nonlocal buf
        if not buf or state["tail_only"]:
            if final:
                buf = []
                state["tail_only"] = False
            return
        words = " ".join(t for t, _ in buf).split()
        if not words:
            buf = []
            return
        pages = [p for _, p in buf if p]
        chunks.append(Chunk(" ".join(words), section_label(), min(pages) if pages else None, max(pages) if pages else None))
        if final:
            buf = []
        else:
            tail = " ".join(words[-overlap_words:])
            buf = [(tail, pages[-1] if pages else None)]
            state["tail_only"] = True

    for b in blocks:
        if b.heading:
            emit(final=True)
            path = {k: v for k, v in path.items() if k < b.level}
            path[b.level] = b.heading
            continue
        words = b.text.split()
        # split very long blocks
        while len(words) > target_words * 1.5:
            buf.append((" ".join(words[:target_words]), b.page))
            state["tail_only"] = False
            emit()
            words = words[target_words:]
        buf.append((" ".join(words), b.page))
        state["tail_only"] = False
        if sum(len(t.split()) for t, _ in buf) >= target_words:
            emit()
    emit(final=True)
    return _without_wrong_titles([c for c in chunks if c.text.strip()])


def _without_wrong_titles(chunks: list[Chunk]) -> list[Chunk]:
    """Otherwise one title that isn't one, such as a copyright line at the foot of every page, hides a whole book from reviews and lessons."""
    same = lambda c: re.sub(r"\d+", "", c.section)  # noqa: E731  without page numbers
    long = {s for s, n in Counter(same(c) for c in chunks).items() if n > SHORT_PART_MAX and skippable(s) and SHORT_PART.search(s)}
    for c in chunks:
        if same(c) in long:
            c.section = " › ".join(p for p in c.section.split(" › ") if not SHORT_PART.search(p))
    return chunks
