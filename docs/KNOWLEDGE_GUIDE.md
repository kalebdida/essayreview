# Knowledge management guide (no code required)

Everything happens in **Admin → Knowledge base** (`/admin/knowledge`).

## Adding a resource
1. Drop a file (PDF, DOCX, TXT, Markdown, HTML; up to 25 MB by default) **or** switch to *Article URL*.
2. Fill in the metadata: title, author, publication, date, source URL, categories, tags and notes.
3. **Choose usage rights honestly:**
   | Rights | Effect |
   |---|---|
   | Public domain / Openly licensed / Permission granted / Owner-created | Used in reviews; excerpts can be shown to students |
   | Reference only | Used to inform reviews; **excerpts are hidden** from students |
   | Private research | Forced to *admin only*: never retrieved for students |

   Buying a book does not by itself authorise putting it into a commercial product.
4. Click **Add**. Processing runs automatically: validation → extraction → cleanup → section-aware chunking (about 220 words with overlap, never crossing section boundaries) → local embeddings (`nomic-embed-text`) → Chroma vector store. Progress is shown live.

URL ingestion fetches a **single** page, respects robots.txt, refuses login- or pay-walled pages and private network addresses, and requires you to confirm that you have permission. It never crawls.

## Inspecting a source
Open a source to see:
- **Extraction report**: pages without extractable text (likely scanned), flattened tables, and removed header or footer fragments. A source with incomplete extraction is marked **partial**, never silently "ready."
- **Headings and sections**, with page numbers where available.
- **Every chunk**, with its section path, page range and token estimate.
- **Reprocess** or **Reprocess with OCR**. OCR needs `tesseract` installed locally (`apt install tesseract-ocr` / `brew install tesseract`). The source records whether OCR was used.
- **Delete** removes the file, chunks and vectors.

Duplicate files are detected by SHA-256. **Re-index all** rebuilds every source, for example after changing the embedding model.

## Principle Cards (`/admin/principles`)
Structured, reviewed knowledge: name, category, description, common problem, guidance, good and weak examples, linked source and page, related cards, and a confidence class (*established principle, expert opinion, research finding, anecdotal advice, stylistic preference, contested*).
- On a source page, **Suggest cards** asks the local model to draft cards. Drafts are **never used in reviews until you approve them**.
- 12 starter cards (original MARGIN guidance) are pre-approved. Edit, archive or replace them as you like.

## Example essays (`/admin/examples`)
Add essays only with permission. Select text to annotate it as effective, ineffective or a note. Publish when ready. Annotations re-anchor automatically if you edit the text.

## Writing Academy (`/admin/academy`)
Edit any module's Markdown body, mistakes, exercises, examples and quiz. Add suggested reading only from verified sources.

## How retrieval uses your content
For each review, MARGIN builds a focused query from the review mode, the essay category and the essay's opening. It retrieves the top four chunks with hybrid semantic plus BM25 search, plus up to four approved Principle Cards, and passes only those to the model, labelled `S1…` (sources) and `C…` (Principle Cards, so they can't be confused with the `[P#]` paragraph labels). The model may cite them only by id, and invalid ids are stripped. The whole knowledge base is never sent.

## Before and after adding resources: measure it
Adding resources should make reviews better, but it is still worth checking. The evaluation suite can run with and without retrieval on the same eight fictional essays:

```bash
cd backend
python -m eval.run_eval --model qwen3:4b --label no-kb                # baseline: no retrieval
python -m eval.run_eval --model qwen3:4b --rag --label with-kb        # retrieves from backend/data/margin.db
python -m eval.report data/evals/*-no-kb.json data/evals/*-with-kb.json
```

Each run stores which sources were retrieved for every essay, so you can see whether the right material was found. A full run takes about an hour on a 4-core CPU.

**What to expect.** Measured on 2026-12-21 with one small two-section guide plus the 12 seeded Principle Cards: retrieval took 0.2–0.6 s, added about 250 prompt tokens per review (2 excerpts and 4 cards), and the recommendations cited them (`S2`, `C8`). A full library with longer excerpts will add more; we expect up to roughly 1,000–1,500 tokens, which is about 5–15 s of extra prompt reading on CPU. Generation still dominates, so a review should take seconds, not minutes, longer. Measure your own library with the `--rag` run below (see [PERFORMANCE.md](PERFORMANCE.md)).

**What helps most.** Short, well-sectioned guidance with clear headings (one idea per section) retrieves better than long narrative chapters. Approved Principle Cards are the most reliable way to steer reviews, because they're short, structured, and you've checked them.
