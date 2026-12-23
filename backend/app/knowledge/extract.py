"""Text extraction preserving headings, sections and page references. Reports problems instead of hiding them."""
import io
import posixpath
import re
import shutil
import zipfile
from dataclasses import dataclass, field

from ..inputs import plain

ALLOWED = {".pdf": "application/pdf", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
           ".txt": "text/plain", ".md": "text/markdown", ".markdown": "text/markdown", ".html": "text/html", ".htm": "text/html",
           ".epub": "application/epub+zip", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
IMAGES = (".png", ".jpg", ".jpeg")
MAX_UNPACKED = 300 * 1024 * 1024  # refuse archives that expand far beyond any real book
# Joined letters and invisible signs that only matter for printing. With them a search for "first" doesn't find it.
PRINT_ONLY = str.maketrans({"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st",
                            "\u00ad": None, "\u200b": None, "\u2060": None, "\ufeff": None})


@dataclass
class Block:
    text: str
    page: int | None = None
    heading: str | None = None  # set when this block IS a heading
    level: int = 0
    edge: bool = False  # stands at the very top or bottom of its page, where running lines are

    def __post_init__(self):
        # "well-" with an invisible hyphen behind it at the end of a line: the visible one belongs to the word
        self.text, self.heading = (t and re.sub("-\u00ad\\s+(?=\\w)", "-", plain(t)).translate(PRINT_ONLY) for t in (self.text, self.heading))


@dataclass
class Extracted:
    blocks: list[Block] = field(default_factory=list)
    page_count: int | None = None
    warnings: list[str] = field(default_factory=list)
    ocr_used: bool = False
    title_hint: str = ""
    author_hint: str = ""

    @property
    def char_count(self) -> int:
        return sum(len(b.text) for b in self.blocks)


def ocr_available() -> bool:
    return shutil.which("tesseract") is not None


# A line of its own that names a part of the book, in letters of any size. For files that mark their titles in no other way.
PART_TITLE = re.compile(r"(?:chapter|part|lesson)\s+(?:\d{1,3}|[ivxl]{1,6}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b.{0,90}|"
                        r"(?:introduction|preface|foreword|prologue|epilogue|afterword|conclusion|dedication|acknowledge?ments?|(?:table of )?contents|"
                        r"about the authors?|bibliography|references|glossary|index)[.:]?|appendix\b.{0,60}", re.I)


def _pieces(lines: list[tuple[str, float]], body: float) -> list[tuple[str, int]]:
    """One block of a page as (text, level), where level 0 is plain text. A title and the text below it are often a single block:
    the big letters at its start are the title, and so is a plain "Chapter 3: ..." with empty lines around it."""
    whole = " ".join(t for t, _ in lines if t)
    if not whole:
        return []
    level = lambda some: 1 if max(size for _, size in some) >= body + 5 else 2  # noqa: E731
    n = next((i for i, (t, size) in enumerate(lines) if t and size < body + 2), len(lines))
    title = " ".join(t for t, _ in lines[:n] if t)
    out: list[tuple[str, int]] = []
    if len(re.findall(r"[^\W\d_]", title)) >= 3 and len(title) < 120:
        out.append((title, level(lines[:n])))
        lines = lines[n:]
    elif len(whole) < 120 and max(size for _, size in lines) >= body + 2:
        return [(whole, level(lines))]
    text: list[str] = []
    for i, (t, _) in enumerate(lines):
        alone = not any(near and near[0][0] for near in (lines[i - 1:i], lines[i + 1:i + 2]))
        if t and alone and PART_TITLE.fullmatch(t):
            out += [(" ".join(text), 0), (t, 1)]
            text = []
        elif t:
            text.append(t)
    return [(t, lvl) for t, lvl in [*out, (" ".join(text), 0)] if t]


def extract_pdf(data: bytes, use_ocr: bool = False, filetype: str = "pdf") -> Extracted:
    """PDFs, and photos of pages (which are treated as a one-page scan)."""
    import pymupdf
    ex = Extracted()
    doc = pymupdf.open(stream=data, filetype=filetype)
    if doc.needs_pass:
        raise ValueError("This PDF is password-protected. Remove the password and send it again.")
    ex.page_count = doc.page_count
    ex.title_hint = (doc.metadata or {}).get("title") or ""
    ex.author_hint = (doc.metadata or {}).get("author") or ""
    toc = doc.get_toc(simple=True)  # [level, title, page]
    toc_by_page: dict[int, list] = {}
    for lvl, title, pg in toc:
        toc_by_page.setdefault(pg, []).append((lvl, title))
    # font-size based heading detection as fallback
    sizes = []
    for page in doc:
        for b in page.get_text("dict").get("blocks", []):
            for line in b.get("lines", []):
                for sp in line.get("spans", []):
                    if sp["text"].strip():
                        sizes.append(round(sp["size"]))
    body = max(set(sizes), key=sizes.count) if sizes else 11
    empty_pages = []
    for i, page in enumerate(doc, start=1):
        for lvl, title in toc_by_page.get(i, []):
            ex.blocks.append(Block(text=title, page=i, heading=title, level=lvl))
        page_text_len, found = 0, []
        for b in page.get_text("dict").get("blocks", []):
            lines = [("".join(sp["text"] for sp in ln.get("spans", [])).strip(), max((sp["size"] for sp in ln.get("spans", []) if sp["text"].strip()), default=0))
                     for ln in b.get("lines", [])]
            if not any(t for t, _ in lines):
                continue
            top, bottom = (y / page.rect.height for y in (b["bbox"][1], b["bbox"][3]))
            pieces = [(" ".join(t for t, _ in lines if t), 0)] if toc else _pieces(lines, body)
            found += [Block(text=t, page=i, heading=t if lvl else None, level=lvl, edge=bottom <= 0.085 or top >= 0.9) for t, lvl in pieces]
            page_text_len += sum(len(t) for t, _ in pieces)
        parts = [b for b in found if b.heading and PART_TITLE.fullmatch(b.heading)]
        for b in parts[1:] if len(parts) > 3 else ():  # the table of contents: a list of the titles, not the chapters themselves
            b.heading, b.level = None, 0
        ex.blocks += found
        if page_text_len < 20:
            empty_pages.append(i)
    if empty_pages:
        if use_ocr and ocr_available():
            for i in empty_pages:
                try:
                    page = doc[i - 1]  # keep the page alive while its text page is used
                    tp = page.get_textpage_ocr(full=True, dpi=200)
                    for b in page.get_text("blocks", textpage=tp):
                        if b[6] == 0 and b[4].strip():
                            ex.blocks.append(Block(text=b[4].strip(), page=i))
                            ex.ocr_used = True
                except Exception as e:  # noqa: BLE001
                    ex.warnings.append(f"OCR failed on page {i}: {e}")
            ex.blocks.sort(key=lambda b: (b.page or 0))
            still = [i for i in empty_pages if not any(b.page == i for b in ex.blocks)]
            if still:
                ex.warnings.append(f"{len(still)} of {doc.page_count} pages were blank or unreadable even with text recognition (pages: {_ranges(still)}).")
        else:
            few = len(empty_pages) <= max(3, doc.page_count // 10)
            ex.warnings.append(f"{len(empty_pages)} of {doc.page_count} pages have no text on them (pages {_ranges(empty_pages)}). Usually that is the cover, a blank page or a picture." if few else
                               f"{len(empty_pages)} of {doc.page_count} pages had no extractable text (pages: {_ranges(empty_pages)}). "
                               + ("Enable OCR and reprocess to attempt recognition." if ocr_available() else "These may be scanned images; local OCR (tesseract) is not installed."))
    return ex


def _ranges(nums: list[int]) -> str:
    out, start, prev = [], None, None
    for n in nums:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append(f"{start}-{prev}" if start != prev else str(start))
            start = prev = n
    if start is not None:
        out.append(f"{start}-{prev}" if start != prev else str(start))
    return ", ".join(out[:20])


def extract_docx(data: bytes) -> Extracted:
    import docx
    ex = Extracted()
    d = docx.Document(io.BytesIO(data))
    ex.title_hint = d.core_properties.title or ""
    for p in d.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        style = (p.style.name or "").lower() if p.style is not None else ""
        if style.startswith("heading") or style == "title":
            lvl = int(re.sub(r"\D", "", style) or 1)
            ex.blocks.append(Block(text=t, heading=t, level=lvl))
        else:
            ex.blocks.append(Block(text=t))
    for table in d.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                ex.blocks.append(Block(text=" | ".join(cells)))
    if d.tables:
        ex.warnings.append(f"{len(d.tables)} table(s) were flattened to text and appended after body paragraphs.")
    return ex


def extract_markdown(text: str) -> Extracted:
    ex = Extracted()
    para: list[str] = []

    def flush():
        if para:
            ex.blocks.append(Block(text=" ".join(para).strip()))
            para.clear()
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            flush()
            ex.blocks.append(Block(text=m.group(2).strip(), heading=m.group(2).strip(), level=len(m.group(1))))
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return ex


def extract_html(raw: str, divs: bool = False) -> Extracted:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    for t in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript", "iframe"]):
        t.decompose()
    meta = soup.find("meta", attrs={"name": "author"})
    ex = Extracted(title_hint=(soup.title.string.strip() if soup.title and soup.title.string else ""),
                   author_hint=(meta.get("content") or "").strip() if meta else "")
    root = soup.find("article") or soup.find("main") or soup.body or soup
    tags = ["h1", "h2", "h3", "h4", "p", "li", "blockquote"]
    found = root.find_all(tags)
    if divs or sum(len(e.get_text()) for e in found if not e.find(tags)) < 0.5 * len(root.get_text()):  # paragraphs marked up as plain <div>s
        tags = tags + ["div"]
        found = root.find_all(tags)
    for el in found:
        if el.name in ("li", "blockquote", "div") and el.find(tags):
            continue  # its children are visited on their own; taking both would duplicate the text
        t = re.sub(r"\s+", " ", el.get_text(" ")).strip()
        if not t:
            continue
        if el.name.startswith("h"):
            ex.blocks.append(Block(text=t, heading=t, level=int(el.name[1])))
        else:
            ex.blocks.append(Block(text=t))
    return ex


def extract_epub(data: bytes) -> Extracted:
    """An EPUB is a zip of XHTML chapters; the OPF file lists them in reading order."""
    import xml.etree.ElementTree as ET
    local = lambda el: el.tag.rsplit("}", 1)[-1]  # noqa: E731
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
            raise ValueError("This EPUB unpacks to an unreasonable size.")
        names = set(z.namelist())
        opf_path = next(el.get("full-path") for el in ET.fromstring(z.read("META-INF/container.xml")).iter() if local(el) == "rootfile")
        opf = ET.fromstring(z.read(opf_path))
    except (zipfile.BadZipFile, KeyError, StopIteration, ET.ParseError) as e:
        raise ValueError("This file is not a readable EPUB.") from e
    base = posixpath.dirname(opf_path)
    text_of = lambda tag: next(((el.text or "").strip() for el in opf.iter() if local(el) == tag and el.text), "")  # noqa: E731
    ex = Extracted(title_hint=text_of("title"), author_hint=text_of("creator"))
    from urllib.parse import unquote
    items = {el.get("id"): posixpath.normpath(posixpath.join(base, unquote(el.get("href") or ""))) for el in opf.iter() if local(el) == "item"}
    chapters = [items.get(el.get("idref")) for el in opf.iter() if local(el) == "itemref"]
    encrypted = z.read("META-INF/encryption.xml").decode("utf-8", "ignore") if "META-INF/encryption.xml" in names else ""
    if "META-INF/rights.xml" in names or any(c and c in encrypted for c in chapters):
        raise ValueError("This EPUB is copy-protected (DRM), so its text can't be read. A DRM-free copy or a PDF will work.")
    missing = 0
    for c in chapters:
        if c not in names:
            missing += 1
            continue
        ex.blocks.extend(extract_html(z.read(c).decode("utf-8", "replace"), divs=True).blocks)
    if missing:
        ex.warnings.append(f"{missing} chapter file(s) listed in the EPUB were missing.")
    return ex


def extract(data: bytes, ext: str, use_ocr: bool = False) -> Extracted:
    ex = _extract(data, ext.lower(), use_ocr)
    ex.title_hint, ex.author_hint = plain(ex.title_hint), plain(ex.author_hint)
    return ex


def _extract(data: bytes, ext: str, use_ocr: bool) -> Extracted:
    if ext == ".pdf":
        return extract_pdf(data, use_ocr)
    if ext in IMAGES:
        return extract_pdf(data, True, ext.lstrip("."))
    if ext == ".docx":
        return extract_docx(data)
    if ext == ".epub":
        return extract_epub(data)
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "cp1252", "replace")
    if ext in (".md", ".markdown"):
        return extract_markdown(text)
    if ext in (".html", ".htm"):
        return extract_html(text)
    return extract_markdown(text) if re.search(r"^#{1,6} ", text, re.M) else Extracted(blocks=[Block(text=p.strip()) for p in re.split(r"\n\s*\n", text) if p.strip()])


NUMBERED = re.compile(r"\b(?:essay|sample|example|chapter|part|lesson|prompt|question|section|unit|step|exercise|draft|student|applicant|no|number)\W*$", re.I)


def _running(ex: Extracted) -> set[int]:
    """Positions of the lines that stand at the edge of page after page: the book's name, the chapter's, a copyright line. Their letters can be
    bigger than the text's, and the page number in them changes, so that number is recognised by its fixed distance from the page's place in the file."""
    seen: dict[tuple, dict[int, int]] = {}  # (line without its page number, distance) -> {page: position}
    for i, b in enumerate(ex.blocks):
        if not b.edge or not b.page or len(b.text) > 120:
            continue
        t = re.sub(r"\s+", " ", b.text).strip()
        seen.setdefault((t, None), {})[b.page] = i
        for m, rest in ((re.match(r"(\d{1,4}) (.+)", t), 2), (re.match(r"(.+?) ?(?<!\d)(\d{1,4})$", t), 1)):
            if m and not (rest == 1 and NUMBERED.search(m[1])):  # "Essay 12" at the top of every page is a title
                seen.setdefault((m[rest], int(m[3 - rest]) - b.page), {})[b.page] = i
    pages = ex.page_count or 0
    return {i for (_, away), at in seen.items() if len(at) >= max(3, 0 if away is not None else pages * 0.3) for i in at.values()}


CUT = re.compile(r"([^\W\d_]+)-\s+(?=([^\W\d_]+)(-?))")


def _mender(ex: Extracted):
    """Puts words together that were cut at the end of a line. Some books divide words there ("impor- tant"); in others every such hyphen
    is real ("first- time"). The words a book uses elsewhere tell which kind it is."""
    text = "\n".join(b.text for b in ex.blocks).lower()
    known = set(re.findall(r"(?<![\w-])[^\W\d_]+(?:-[^\W\d_]+)*(?![\w-])", text))
    cuts = CUT.findall(text)
    divides = 4 * sum(a + b in known for a, b, _ in cuts) > len(cuts)

    def mend(m: re.Match) -> str:
        a, b = m[1].lower(), m[2].lower()
        if b in ("and", "or", "to") and not m[3]:  # "short- and long-term"
            return m[0]
        return m[1] if a + b in known or (divides and f"{a}-{b}" not in known and a not in ("self", "well")) else m[1] + "-"
    return lambda t: re.sub(r"(?<=\d)-\s+(?=\w)|(?<=\w)-\s+(?=\d)", "-", CUT.sub(mend, t))


def clean_blocks(ex: Extracted) -> Extracted:
    """Remove repeated running headers/footers and bare page numbers; fix hyphenation. Never drops real content silently."""
    from collections import Counter
    counts = Counter(b.text for b in ex.blocks if not b.heading and len(b.text) < 80)
    pages = ex.page_count or 0
    repeated = {t for t, c in counts.items() if pages >= 4 and c >= max(3, pages * 0.5)}
    running, mend = _running(ex), _mender(ex) if ex.page_count else str
    kept, removed = [], 0
    for i, b in enumerate(ex.blocks):
        if i in running or b.text in repeated or re.fullmatch(r"(page\s*)?\d{1,4}(\s*of\s*\d+)?", b.text.strip(), re.I):
            removed += 1
            continue
        b.text = re.sub(r"\s+", " ", mend(b.text)).strip()
        kept.append(b)
    if removed:
        ex.warnings.append(f"Removed {removed} repeated header/footer or page-number fragments.")
    ex.blocks = kept
    return ex
