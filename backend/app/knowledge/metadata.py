"""Work out a source's title and author from the file itself, so the supplier never fills in a form.

Only uses what the file says; when the author is not stated it stays blank rather than being guessed."""
import os
import re

from .extract import Extracted

JUNK_TITLE = re.compile(r"^(microsoft word|untitled|document\d*|title|cover|contents|table of contents|copyright|unknown|scan\w*|img[_ -]?\d+)\b|"
                        r"\.(docx?|pdf|indd|qxd|rtf|txt|html?|epub)$|^\W*$|^[\d_\W]+$", re.I)
JUNK_AUTHOR = re.compile(r"^(user|admin\w*|owner|unknown|author|anonymous|microsoft|windows|pc|hp|dell|acer|lenovo|calibre.*|adobe.*|.*\.(com|org|net))$|@|\d", re.I)
BYLINE = re.compile(r"^(?:written\s+)?by[:\s]+([A-Z][\w.'’-]+(?:\s+(?:[A-Z][\w.'’-]*|de|van|von|del|la|and|&)){1,6})\s*$", re.I)


def filename_title(filename: str) -> str:
    stem = os.path.splitext(os.path.basename(filename or ""))[0]
    return re.sub(r"\s+", " ", re.sub(r"[_+]+|(?<=\w)-(?=\w)", " ", stem)).strip() or "Untitled source"


def guess(ex: Extracted, filename: str) -> tuple[str, str]:
    """(title, author)"""
    title = re.sub(r"\s+", " ", ex.title_hint or "").strip()
    if len(title) < 4 or JUNK_TITLE.search(title):
        title = ""
        for b in ex.blocks[:12]:  # first real heading on the opening page
            if b.heading and (b.page or 1) <= 2 and 4 <= len(b.heading) <= 140 and not JUNK_TITLE.search(b.heading.strip()):
                title = b.heading.strip()
                break
    author = re.sub(r"\s+", " ", ex.author_hint or "").strip()
    if len(author) < 3 or JUNK_AUTHOR.search(author):
        author = ""
        for b in ex.blocks[:15]:
            if m := BYLINE.match(b.text.strip()):
                author = m.group(1).strip()
                break
    return (title or filename_title(filename))[:300], author[:300]
