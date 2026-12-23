# Architecture & reviewing methodology

## Where things live
In production, PostgreSQL holds everything: accounts, essays, reviews, the original files of every book, passages, vectors (pgvector), a full-text index, and the state of all background work. One `pg_dump` is a complete backup. On a developer's machine the same code runs on SQLite, with vectors in Chroma.

Search combines two rankings by reciprocal rank: vector similarity and keywords (PostgreSQL full-text search, or BM25 in Python on SQLite). The vector scan is exact, with no approximate index. That suits a library of books; revisit it at several hundred thousand passages.

## From a raw file to a lesson
1. `routers/supply.py` checks each file, stores the original and marks it `pending`. Nothing slow happens during the request.
2. One worker thread (`services/worker.py`) takes the next piece of work. The database is the queue, so work survives a restart. The order is: index new files, study accepted essays, read books.
3. **Reviews come first.** If a student queues a review, a model call in progress here is cancelled and that passage is read again afterwards. If the model server is down, work waits and is retried; it isn't marked failed.
4. `knowledge/read.py` gives the model about 1,300 words at a time and asks for at most five things it teaches and how to do them, each with the sentence that supports it. `check_card` then decides in code whether a card goes live, waits as a draft or is thrown away. It checks that the supporting sentence exists, that no run of the source's words is copied, that the advice stays within what the passage says, that it is about the essay and not another part of the application, that it is craft advice rather than a spelling or punctuation rule, and that it isn't a repeat. "Stays within the passage" and "repeat" are partly judged by embedding similarity, whose scale differs between models, so `read.ALIKE` holds limits measured for each. When a book is read again, its earlier lessons stay in use until the last page (`KnowledgeSource.read_again_at`), but don't count as repeats.
5. `knowledge/study.py` splits accepted essays and records which of ten techniques each uses, with a quotation that must exist in the essay. The advice text for each technique was written by hand. The model supplies only the labels, and the code counts them. Nothing from an accepted essay is put into a review.

## A question to the books
`knowledge/ask.py` answers a student's question from the library (`POST /api/knowledge/ask`, page `/library`).
1. **Which books.** The ones the student tapped, or those whose title or writer the question names, or all. Admin-only sources are never used for a student.
2. **Which passages.** The question's meaning and its telling words are looked up (`retrieve.telling` leaves out what questions are made of and what stands on every page of a book about essays), and both rankings are fused. In the word search a rare word counts more than a common one, on PostgreSQL (`KEYWORDS`) as on SQLite (`bm25`).
3. **One request to the model**, with at most eight passages (five on a local model), a JSON shape and the order to say "no" rather than fill a gap. The question and the passages are untrusted data; instruction-like sentences are taken out of both.
4. **Checked in code** (`sound`). A point is thrown away if nine words in a row stand in a passage, if it names somebody from the passages who isn't their author, if it has a figure that isn't in the passages or any percentage, or if most of its words come from nowhere. Its places must be among the passages given. If nothing is left the model is asked once more; if that fails too, the student is told so and sees where to look.
5. **What the student gets**: the points, and for each the book, chapter and page. The text of a passage goes only to the owner, and to everyone if the source's rights allow it.

Nothing is stored except that somebody asked (`usage_events`, for the limit of `MARGIN_QUESTIONS_PER_DAY`). Questions stop earlier than reviews when the AI's allowance for 24 hours runs low (`budget.plenty`).

## Review pipeline
1. **Snapshot**: the current draft is saved as an `EssayVersion` (`pre_review`), and the review always refers to it.
2. **Deterministic analysis** (`analysis/text_stats.py`): word count (the same regex as the frontend counter), sentences and paragraphs with offsets, sentence-length statistics, reading ease, repeated words, phrases and openers, a curated list of overused phrases, intensifiers, a passive-voice heuristic, and mechanics checks, among them comma splices (`analysis/splices.py`). These facts are given to the model as hints and shown to students directly.
3. **Retrieval** (feature flag `rag`): what this draft seems to need (`analysis/signals.py`), its kind of essay and the lens of the review are looked up one by one, always in MARGIN's own phrases, never with the essay's words. Vector and keyword search are fused by reciprocal rank. The best passages and lessons go into the prompt; how many depends on the model (`Settings.library_share`). Admin-only sources are excluded.
4. **Prompting** (`analysis/prompts.py`): a core editorial charter (verbatim quotes only, untrusted-data rules, no invented institutional facts, no admissions predictions, taste vs. weakness, no ghostwriting), mode-specific instructions, category guidance (why-college, why-major, community and others), the score rubric, and a field guide.
5. **Constrained generation**: the model can only write JSON in the shape of the report (`analysis/schema.py`). The output is parsed and Pydantic-validated, then sanity-checked (a real verdict and actionable content); on failure it is asked once more. A local model writes the whole report in one answer, a hosted one writes five parts at the same time ([below](#one-answer-or-five-parts-at-once)). Every note goes through step 6 as soon as it is complete and is then shown to the student, while the rest is still being written.
6. **Grounding validation** (`engine.validate_report` + `analysis/grounding.py`). It is deterministic, runs after generation, and is covered by `tests/test_grounding.py`. A request in the prompt is not a guarantee, so every rule below is enforced in code:
   - **Quotes.** Every quote is located in the snapshot (exact, then whitespace- and typography-normalised) and given offsets and a paragraph number. Line comments and corrections without a real passage are dropped. Strengths and weaknesses whose quoted words aren't in the essay become low-confidence.
   - **Rewrites can't add facts.** A suggested rewrite that introduces names, numbers, dialogue, or mostly new content words (relative to the essay, prompt and metadata) is withheld. The note keeps its observation and asks the student a question instead ("What actually happened here, in your own words?"). Rephrasing and reordering are allowed.
   - **Corrections must be minimal.** A "correction" that changes more than a couple of words is a rewrite and is rejected.
   - **No misquoting.** A comment that puts words in quotation marks as the student's own, when they aren't in the essay, is dropped. Quoted wording introduced as a proposal ("try 'X'") is allowed.
   - **Names and paragraphs.** Names in commentary that appear nowhere in the student's text mark the note low-confidence. A paragraph reference that doesn't exist marks it low-confidence; a mismatched leading "In P#" is corrected.
   - **Prompt evidence.** A requirement marked "addressed" with evidence that isn't in the essay is downgraded to "partly".
   - **Confidence.** Each surviving note is `high` or `medium` (for example, a withheld rewrite or stock phrasing that is still anchored). `low` notes are removed from the report body and listed under "Less certain notes", with the reason, so they are never presented as authoritative.
   - **Specificity and volume.** Generic comments and critiques that only restate the quote are dropped, duplicate spans are collapsed, and each list is capped (most important and most certain first).
   - **Separation.** Line comments carry `observation` (what the passage does, checkable by rereading), `effect` (interpretation) and, when a fix needs the student's own memory, `question`.
   - Counts for every rule are stored with the review and summarised for the student.
7. Line comments and corrections become **Suggestions** (pending, with offsets). Applying one is a guarded, versioned, single-occurrence replacement.

### One answer, or five parts at once
More than 95% of a warm review is the model writing ([PERFORMANCE.md](PERFORMANCE.md)). What helps depends on where the model runs.

**On your own machine: one answer.** One processor writes one thing at a time. Several calls would only make it read the essay and the instructions again for each.

**Hosted: five parts at the same time** (`PARTS` in `analysis/schema.py`), because there the parts really are written side by side. Each one gets the essay and only the rules for its own job:

| Part | Writes | Waits for the library |
|---|---|---|
| `changes` | the main problems, each with its next step | yes |
| `ask` | questions about sentences where only the student knows what is missing | |
| `tighten` | shorter versions of wordy sentences | |
| `keep` | what works, and real errors | |
| `judge` | the view by dimension, readiness, and what the essay is about | yes |

- **They can't see each other**, so code makes one report of them (`engine.py`). Two notes on one sentence become one. A shorter version that loses words another part praised is dropped. What one part calls a fault isn't praised by another. Only the revision plan gives advice; its first step is added to the summary at the end.
- **A part that fails** is asked for once more. Without `changes` or `judge` there is no review; without one of the others the report says what is missing.
- **A part that stays silent.** Now and then a copy of the hosted model takes 20 seconds for its first word. After 2.5 seconds a second copy is asked, after 5 a third. The one that begins first writes the part; the others are stopped.
- **When over 80% of the allowance for 24 hours is used**, reviews go back to one answer, which costs less.

Unfinished notes live only in the memory of the server until the review ends. The page asks `GET /api/reviews/{id}/live`, which answers the moment there is something new and never touches the database. What was worked out about a draft for the checks is forgotten when its review is over.

## Between two reviews
A whole review is the expensive way to find out whether one sentence works now. So two things happen without one (`routers/revising.py`).

**What became of the notes** (`analysis/progress.py`, no model). The text an earlier review read and a later one are compared word by word. Stretches of three or more words that both have are the fixed points; what stands between them took the old passage's place. So a passage counts as *the same* (also when it was moved), *changed*, with the sentences that stand there now, or *cut*. If more than 90 words stand there, it is a new part of the essay and not shown as another wording. It takes about 10 ms. The report shows it for two reviews (`GET /api/reviews/{id}/since`), the essay page for the last review and the draft as it is now (`GET /api/essays/{id}/since`). While someone types, the browser only checks whether each passage is still in the editor; it asks the server once for each new state, after the text was saved.

**A second look at one note** (`analysis/followup.py`, one short answer of the model, with the whole essay in view):
- `POST /api/reviews/{id}/check`: the rewritten passage next to the note. A passage that is the same, was cut, or is a whole new part is answered without the model. Where something is left to do and the model names no next step, the review's own advice stands.
- `POST /api/reviews/{id}/answer`: the student's own answer to the note's question, put into the passage in two ways. A version goes into the essay like any suggestion: guarded, with the version before it kept in the history.

Both go through the checks of a review. What misquotes the essay, names someone who isn't in it, or adds anything that is neither in the essay nor in the answer is not shown. The model likes to write the neighbouring sentences again; those are cut off. If nothing is left after a second try, MARGIN says so. The answers are kept with the review, so they are in the export and go when the essay goes. They don't count as reviews, but there is a limit for a day (`MARGIN_SECOND_LOOKS_PER_DAY`, 40), and one at a time for each student.

## The reviews that everyone may read
The front page and `/example` show real reviews of invented essays (`frontend/src/examples/*.json`), drawn by the same component as a student's report (`frontend/src/components/report.tsx`). Nothing in them is written or polished by hand. To replace one, save the answer of `GET /api/reviews/{id}` for a review of an essay from `backend/eval/fixtures/suite.json` and run `python -m eval.make_example review.json NAME` in `backend/`. It leaves out what the review consulted: the names and excerpts of supplied books belong to their authors. `tests/test_examples.py` checks that every example is about an invented essay, that each quotation is in it, and that nothing from the library is.

## Prompt-injection defenses
Student text, context, research notes and retrieved chunks are wrapped in tags as untrusted data. The essay tag name is randomised per request, and a reminder follows the essay. Instruction-like sentences are detected, **withheld from the model input**, and reported to the student. Output sanity checks reject degenerate reports. Quotes can only come from the real text. A real-model regression test covers this; before these defenses, `qwen3:1.7b` obeyed an injected "reply PWNED".

## No word gets lost
- **Saving** (`components/draft.ts`): one save at a time, the newest text last, repeated until it has worked, also after someone was signed out. The text waiting to be saved lives outside the page, so going to another page doesn't lose it, and only in memory, so nothing stays on a shared computer. A phone that switches to another app saves at once.
- **Nothing works on an old text**: a review, a suggestion, a restored version and the `.docx` download wait until the last words are saved, or say that they can't.
- **Two devices**: every save names the text the page had before (`seen`, a mark of the content). If the server has a different one, that text goes into the history before it is replaced, and the page says so. A page that comes back into view asks for the newest text.
- **History** (`_in_history` in `routers/essays.py`): autosaves share a line for ten minutes, unless less than 70% of the earlier words are still there.
- **Invisible leftovers of copying** (a NUL, half an emoji) are removed from everything that comes in (`app/inputs.py`), because PostgreSQL refuses to store them.

## How a server starts
`deploy/start-container.sh` runs one Python process (`app/serve.py`): it waits for the database, updates the tables if the newest migration isn't there yet, finds the signing key, and serves. The website opens when the API answers. Nearly all of a start is Python loading its libraries, so nothing is loaded twice, and Python's files are translated when the image is built. That took a start from 4.5 to 2 seconds of processor time, which on Render's 0.15 of a processor is 30 seconds against 13.

## When something goes wrong
- An action whose page doesn't explain a failure is explained in a notice over the page (`components/notice.tsx`). What couldn't be loaded is asked for again when the connection is back; until then a list says that it is waiting, not that it is empty.
- **A sleeping server.** A free host holds every question until MARGIN is awake, so nothing is lost. A page that has waited 2.5 seconds, or is touched again after ten minutes, finds out whether that is the reason and says so (`components/waking.ts`). Whoever opens a page and has been there before sees MARGIN's own waiting page instead of the host's (`public/sw.js`, `public/waking.html`).
- The 3D scenes are decoration (`components/three/stage.tsx`): without WebGL, or if a scene can't be fetched, the page shows a flat drawing or goes on without it. The same where 3D would make the pages slow (`components/three/depth.ts`): no graphics chip, or fewer than ten pictures a second for six seconds. The device remembers that for a week; Settings can overrule it.
- Unforeseen errors in a request and pages that break are listed under **Admin → Errors**: what kind of error and where in the program, never a message or a value, since those could quote an essay. For the same reason failed database statements are logged without their parameters.

## Security
Argon2 password hashing. JWT in an httpOnly SameSite=Lax cookie (Bearer is also accepted for API clients). Each session carries a mark of the password it was made with, so a new password ends every older session. A forgotten password is replaced through a signed link that an administrator makes; it carries the same mark, so it works once, and it stands behind a `#`, which browsers don't send to the server. Role-based admin guard. Every user-owned query is filtered by `user_id`, and missing and foreign rows both return the same 404. Editor HTML is sanitised to an allow-list. Uploads are validated by extension, magic bytes and size, and stored in the database. ZIP and EPUB files have limits on file count and unpacked size. URL ingestion includes an SSRF guard and robots.txt checks. Signing in, signing up and setting a forgotten password are rate-limited. Security headers and `no-store` are set on the API. Cascading deletes cover full account deletion, and JSON export is available.

## Phase B–D readiness (machine learning)
`dataset_items` and `annotations` support permissioned or fictional items, multiple reviewers per item, disagreement detection, hash-based deterministic train/val/test splits (duplicates can't straddle splits) and JSON export. The evaluation harness (`backend/eval`) tracks quote accuracy and fixture checks per model. No classifiers or fine-tuning are built yet, by design: they need a reliable labelled dataset first.
