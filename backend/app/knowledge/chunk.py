"""Section-aware overlapping chunking. Chunks never cross a top-level section boundary."""
import re
from dataclasses import dataclass

from .extract import Block

# Sections with nothing to teach a student writer: no lessons are read from them and reviews don't look them up.
SKIP_SECTION = re.compile(r"\b(copyright|contents|index|bibliography|references|acknowledge?ments?|about the authors?|also by|dedication|praise for|endnotes|"
                          r"permissions|colophon|glossary|gutenberg|terms of use|spellings?|misspell\w*|misused|punctuation|capitali[sz]ation|typography)\b", re.I)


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
    return [c for c in chunks if c.text.strip()]
