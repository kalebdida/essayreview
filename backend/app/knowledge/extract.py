"""Text extraction preserving headings, sections and page references. Reports problems instead of hiding them."""
import re
import shutil
from dataclasses import dataclass, field

ALLOWED = {".pdf": "application/pdf", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
           ".txt": "text/plain", ".md": "text/markdown", ".markdown": "text/markdown", ".html": "text/html", ".htm": "text/html"}


@dataclass
class Block:
    text: str
    page: int | None = None
    heading: str | None = None  # set when this block IS a heading
    level: int = 0


@dataclass
class Extracted:
    blocks: list[Block] = field(default_factory=list)
    page_count: int | None = None
    warnings: list[str] = field(default_factory=list)
    ocr_used: bool = False
    title_hint: str = ""

    @property
    def char_count(self) -> int:
        return sum(len(b.text) for b in self.blocks)


def ocr_available() -> bool:
    return shutil.which("tesseract") is not None


def extract_pdf(path: str, use_ocr: bool = False) -> Extracted:
    import pymupdf
    ex = Extracted()
    doc = pymupdf.open(path)
    ex.page_count = doc.page_count
    ex.title_hint = (doc.metadata or {}).get("title") or ""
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
        d = page.get_text("dict")
        page_text_len = 0
        for b in d.get("blocks", []):
            lines = b.get("lines", [])
            if not lines:
                continue
            txt = " ".join("".join(sp["text"] for sp in ln.get("spans", [])) for ln in lines).strip()
            if not txt:
                continue
            page_text_len += len(txt)
            maxsize = max((sp["size"] for ln in lines for sp in ln.get("spans", [])), default=body)
            if not toc and maxsize >= body + 2 and len(txt) < 120:
                ex.blocks.append(Block(text=txt, page=i, heading=txt, level=1 if maxsize >= body + 5 else 2))
            else:
                ex.blocks.append(Block(text=txt, page=i))
        if page_text_len < 20:
            empty_pages.append(i)
    if empty_pages:
        if use_ocr and ocr_available():
            for i in empty_pages:
                try:
                    tp = doc[i - 1].get_textpage_ocr(full=True)
                    t = doc[i - 1].get_text(textpage=tp).strip()
                    if t:
                        ex.blocks.append(Block(text=t, page=i))
                        ex.ocr_used = True
                except Exception as e:  # noqa: BLE001
                    ex.warnings.append(f"OCR failed on page {i}: {e}")
            ex.blocks.sort(key=lambda b: (b.page or 0))
        else:
            ex.warnings.append(f"{len(empty_pages)} of {doc.page_count} pages had no extractable text (pages: {_ranges(empty_pages)}). "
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


def extract_docx(path: str) -> Extracted:
    import docx
    ex = Extracted()
    d = docx.Document(path)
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


def extract_html(raw: str) -> Extracted:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    for t in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript", "iframe"]):
        t.decompose()
    ex = Extracted(title_hint=(soup.title.string.strip() if soup.title and soup.title.string else ""))
    root = soup.find("article") or soup.find("main") or soup.body or soup
    for el in root.find_all(["h1", "h2", "h3", "h4", "p", "li", "blockquote"]):
        t = re.sub(r"\s+", " ", el.get_text(" ")).strip()
        if not t:
            continue
        if el.name.startswith("h"):
            ex.blocks.append(Block(text=t, heading=t, level=int(el.name[1])))
        else:
            ex.blocks.append(Block(text=t))
    return ex


def extract(path: str, ext: str, use_ocr: bool = False) -> Extracted:
    ext = ext.lower()
    if ext == ".pdf":
        return extract_pdf(path, use_ocr)
    if ext == ".docx":
        return extract_docx(path)
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    if ext in (".md", ".markdown"):
        return extract_markdown(text)
    if ext in (".html", ".htm"):
        return extract_html(text)
    return extract_markdown(text) if re.search(r"^#{1,6} ", text, re.M) else Extracted(blocks=[Block(text=p.strip()) for p in re.split(r"\n\s*\n", text) if p.strip()])


def clean_blocks(ex: Extracted) -> Extracted:
    """Remove repeated running headers/footers and bare page numbers; fix hyphenation. Never drops real content silently."""
    from collections import Counter
    counts = Counter(b.text for b in ex.blocks if not b.heading and len(b.text) < 80)
    pages = ex.page_count or 0
    repeated = {t for t, c in counts.items() if pages >= 4 and c >= max(3, pages * 0.5)}
    kept, removed = [], 0
    for b in ex.blocks:
        if b.text in repeated or re.fullmatch(r"(page\s*)?\d{1,4}(\s*of\s*\d+)?", b.text.strip(), re.I):
            removed += 1
            continue
        b.text = re.sub(r"(\w)-\s+(\w)", r"\1\2", b.text) if ex.page_count else b.text
        b.text = re.sub(r"\s+", " ", b.text).strip()
        kept.append(b)
    if removed:
        ex.warnings.append(f"Removed {removed} repeated header/footer or page-number fragments.")
    ex.blocks = kept
    return ex
