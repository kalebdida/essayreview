# MARGIN AI: project status

Last updated 2026-12-21. This file records what has been built, how it was checked, and what is still open. Where something has not been tested, it says so. Numbers come from the stored files in `docs/evals/` and `docs/perf/`, or from the runs described here.

**MARGIN is ready to be put on a server. It is not online yet:** that needs a server in the owner's name ([DEPLOYMENT.md](DEPLOYMENT.md)).

## Phase 3: send files, and get off localhost

The goal: the owner only supplies raw books, articles and accepted essays; everything else happens by itself, on a real server with a real database.

| Area | State | Evidence |
|---|---|---|
| **Send files page.** Drop books, articles, photos, ZIPs or accepted essays; no forms | Done | `tests/test_supply.py`; desktop and phone screenshots checked by eye. The new Playwright step hasn't been run yet |
| **Reading.** Every source is read from start to end and turned into lessons, with rules that reject invented, copied or repeated ones | Built; full-book run in progress | `tests/test_supply.py`. A whole public-domain book is being read on the test server; the first passages produced sensible lessons |
| **Accepted essays.** Split, cleaned of contact details, studied for ten techniques, counted; private unless the writer agreed | Done | 4 fictional essays in one file on the test server: 3 lessons, each with a true count ("Seen in 3 of 4…"). Another run covered all 8 eval essays |
| **Students first.** A review interrupts reading, which resumes afterwards; work also survives restarts and a stopped model server | Done | `test_reading_waits_for_reviews_and_survives_a_missing_model`; model server stopped and restarted on the test server |
| **PostgreSQL holds everything**, including the original files, vectors (pgvector), full-text search and the work queue | Done | Fast suite passes on PostgreSQL 16; the test server ran PostgreSQL 17 |
| **Upgrading an older database** keeps its data | Done | `tests/test_migration.py` (SQLite). An older PostgreSQL database with data was not tried |
| **One-command server**: Docker image, HTTPS, install, update | Done, on a test machine | Installed from a fresh clone; ran again as an update with data and secrets unchanged |
| **Backup and restore** | Done | A backup from one test server was restored on another; counts matched, sign-in and search worked, reading resumed |
| **Installable app**, offline page, privacy page | Built; browser check pending | Pages answer on the test server. The install and offline test is written (`e2e/mobile.spec.ts`) but hasn't been run yet |
| **Play Store** | Prepared only | The site can prove ownership to Android, and has the privacy and deletion pages. No Android package has been built or submitted |

**Bugs found and fixed on the way**
- Text recognition for scanned pages had never worked. It was hidden because the test machine lacked `tesseract`.
- Uploads over 10 MB hung forever behind the website's proxy. A 60 MB ZIP now takes under a second locally.
- If the model server stopped during work, files were marked failed for good. They now wait and carry on.

**Not tested in this phase**
- A real server on the internet with a public certificate and domain. The test used the same installer and containers on this machine, with a locally trusted certificate.
- Docker's own install script, ARM servers, and a hosted PostgreSQL.
- Real published books. Only a public-domain one (Strunk, *The Elements of Style*), short test files and fictional essays were used. No comparison has been run yet of review quality with and without a supplied library.
- Several students at once on a small server. Reviews run one at a time, so they will queue.

## Phase 2: review intelligence

The goal of this phase was correct, specific, grounded feedback, at a tolerable speed, before any new features.

### Fabrication

Every report passes through a validator after the model writes it (`backend/app/analysis/engine.py`, `grounding.py`). What it does:

| Check | What happens |
|---|---|
| Quotes | Every quoted passage must exist verbatim in the essay (whitespace- and punctuation-tolerant). Otherwise the note is dropped. |
| Misquotes inside commentary | Snippets presented as the student's words that aren't in the essay cause the note to be dropped. |
| Rewrites | Rewrites that add names, numbers, dialogue or new material are withheld and replaced by a question for the student. |
| Corrections | Must be minimal: at most 3 added words, words may be respelled or inflected but not swapped ("worse" → "better" is rejected), no lowercasing of sentence starts, and no style justification such as "too vague". |
| Invented people and places | Commentary that refers to a coach, a patient, a kitchen and so on that the essay never mentions is marked low-confidence and removed from the main report. Related words count as mentions ("class" licenses "classroom"). |
| Questions | Questions that presuppose people or events not in the essay are dropped. |
| Made-up examples in advice | Proposed "e.g. '…'" wording that supplies events the essay doesn't contain is cut, and the advice around it stays. |
| Names and paragraph references | Verified against the essay. Wrong paragraph numbers are corrected. |
| Prompt evidence | Claimed evidence that a prompt requirement is met must exist in the essay. |
| Confidence | Each note is high, medium or low. Medium notes are labelled **Tentative**. Low notes move to a collapsed "Less certain" list. A score whose explanation is low-confidence shows the number without the unverified explanation. |
| Mechanics | Common errors are found deterministically. Unambiguous ones (would of, their are, missing apostrophes, unhyphenated compound numbers, alot) are fixed by rule when the model misses them, marked "Rule check", and override a conflicting model fix. Meaning-dependent ones (its/it's) are hints for the model. |
| Report consistency | A prompt requirement can't be marked met while the report's own critique says it is missing. Verdict sentences that mention invented people, places or names are removed. Template or repeated questions, leaked schema text, off-list dimensions and empty analyses are removed. |

**Evidence.**
- The fast backend tests include regression tests for every fabrication found in eval runs: the copied "patient" question, an invented "e.g." event, a style rewrite posing as a correction, a low-confidence explanation shown as fact, a "small town" verdict for a city essay, and a meaning-reversing correction.
- An eight-essay eval suite. On qwen3:4b the grounding score went from 0.19 (old engine: invented material in 7 of 8 reviews) to 1.00 (current engine: none shown).
- A manual read of every rewrite, question and recommendation in the current run. See [evals/README.md](evals/README.md).

**Residual risks, honestly.**
- A proposed sentence built from the essay's own words can still contradict the essay. One case was found in the eval: "the earring was never lost", when the essay says it was lost. Lexical checks can't catch this. Proposed wording is always shown as optional and never applied automatically.
- The checks are heuristics: word lists, overlap ratios and patterns. They can miss fabrication phrased in new ways, and occasionally hold back a valid note.

### Specificity and accuracy

- Paragraph labels (`[P#]`) go into the prompt. Every critique must name a paragraph or quote, and generic or quote-restating comments are filtered out.
- The model is asked for fewer notes (comprehensive: 3–6 line comments), and observation, interpretation, recommendation and questions are kept separate.
- Strengths are requested and shown first.
- Scores are labelled as a rough diagnostic, not a grade or a measurement.
- Eval (qwen3:4b, current engine): accuracy 0.94, specificity 0.62, actionability 0.85, prompt fit 1.00.

### Speed

Profiling came first ([PERFORMANCE.md](PERFORMANCE.md)). It showed that 97% of a warm review is the model writing tokens, so the work went into writing fewer, better tokens, keeping the model warm, sizing the context and showing honest progress. A staged pipeline was not justified.

- Across the eval suite on qwen3:4b, mean review time fell from **578 s to 395 s (−32%)** while the quality score rose from 0.74 to 0.83.
- Expect about **8–9 minutes for a full 650-word essay** on CPU.

### Models

qwen3:4b stays the default ("full" tier). Measured comparisons with qwen3:1.7b, phi4-mini and granite3.3:2b are in [MODEL_COMPARISON.md](MODEL_COMPARISON.md). In short: qwen3:4b was the only model that judged readiness correctly on every essay. qwen3:1.7b is 1.9× faster but generic, and it stays a light tier for grammar and proofreading. phi4-mini and granite3.3:2b were evaluated and not recommended. The eval also exposed validator gaps that any model could trigger: template questions, self-contradicting prompt analysis, invented settings in the verdict, leaked schema text, and meaning-changing corrections. All of them are now caught and covered by tests.

### Errors, privacy, startup

| Area | State | Evidence |
|---|---|---|
| A failed, truncated or degenerate model output is never shown as a successful report. The essay is preserved and the review can be retried. | Done | `tests/test_errors.py` (11 tests) |
| Error messages never echo model output, and admin error logs redact essay text | Done | `test_unexpected_error_is_redacted_in_admin_log`, `test_malformed_json_twice_fails_without_echoing_output` |
| Admins can't read student essays or reviews. Deleting an essay deletes its versions, reviews and suggestions. Reviews never add writing to a training set. Inference is local only. | Done | `tests/test_privacy.py` (5 tests) |
| Uploads are validated (type, size, corrupt files return 422) | Done | `test_bad_uploads_are_rejected_with_a_clear_message` |
| `./start.sh` checks prerequisites, creates a secret, migrates, health-checks services, and on Ctrl-C stops every process it started | Done | Run end to end from a fresh clone on 2026-12-21. Both services were healthy after ~75 s, and no processes were left after shutdown. See [SETUP.md](SETUP.md). |

## Platform features (from phase 1, unchanged)

| Area | State | Evidence |
|---|---|---|
| Auth (Argon2, httpOnly JWT cookie, first user becomes admin, invites), per-user isolation, admin-only routes | Done | `tests/test_auth_isolation.py`, Playwright isolation test |
| Essays: TipTap editor, autosave, versions, restore, compare, upload, DOCX/TXT export | Done | pytest, Playwright |
| Review engine: 12 modes, hybrid RAG, schema-constrained JSON, prompt-injection defences | Done | pytest; slow real-model test with an injection attempt |
| Suggestions: accept, edit, reject, reset; a version is saved before any change | Done | pytest |
| Review queue (in-process, cancel, restart recovery), quotas | Done | pytest |
| Knowledge base: file and single-page web ingestion, rights metadata, meaning + keyword search, reindex | Done | pytest, Playwright (an uploaded guide is cited in a real review) |
| Principle Cards, example essays, Writing Academy (38 original modules) | Done | pytest, Playwright |
| Applications and Essay Map, writing profile, account export/delete | Done | pytest |
| Admin: users, quotas, invites, models (pull/test/switch), usage, quality, errors, flags | Done | pytest, Playwright |
| PostgreSQL and Alembic | Done | non-slow suite passes on PostgreSQL 16; `alembic check` clean |
| Frontend design (top nav, motion, Three.js on landing and app backgrounds, review page) | Done | `tsc` clean, `next build` passes, static preview at https://kalebdida.github.io/marginai/ |

## Test results (2026-12-21)

Phase 3 so far: fast backend suite 117 passed and 1 skipped on SQLite, 118 passed on PostgreSQL 16, plus the new migration test (1 passed); `tsc` clean. The slow real-model test and Playwright haven't been re-run since phase 2. The table below is from phase 2.

| Suite | Result | Notes |
|---|---|---|
| Backend, full (`pytest`, includes the slow real-model test) | **109 passed, 0 failed** | The slow test runs a real qwen3:1.7b review with a prompt-injection attempt |
| Backend, fast (`pytest -m "not slow"`) | **108 passed** | Re-run after the last code change |
| Playwright E2E (desktop + Pixel 7), fresh database via `./start.sh` | **6 passed, 0 failed** (10.9 min) | Landing page; admin setup, model switch and knowledge upload; a real local review and accepting a suggestion; data isolation; mobile layouts |
| TypeScript (`tsc --noEmit`) | clean | |
| Production frontend build | passes | Built by `./start.sh` for the E2E run |
| `./start.sh` from a fresh clone | passes | Healthy in ~75 s; Ctrl+C leaves no processes |
| Eval suite, qwen3:4b, 8 essays × 3 engine versions | completed | [evals/README.md](evals/README.md) |
| Eval suite, qwen3:1.7b (8), phi4-mini (4), granite3.3:2b (4), grammar mode (3 × 2 models) | completed | [MODEL_COMPARISON.md](MODEL_COMPARISON.md) |
| `run_eval --rag` against a knowledge base | passes (smoke test, 2 essays) | Retrieved excerpts were cited in recommendations |

**Not run:**
- The reference i7-1255U laptop.
- Safari.
- An eval with a real knowledge library; that's waiting for your resources.

The E2E run first failed twice, for reasons outside the app:
1. The project's Playwright version expected a browser build this container doesn't have. Fixed by pointing `PW_CHROMIUM` at the installed Chromium.
2. A new catalog note mentioned "qwen3:1.7b", so the test's row lookup clicked the wrong model. Fixed in the test and the note.

## Next steps
1. Put it on a server ([DEPLOYMENT.md](DEPLOYMENT.md)).
2. Send the real books, articles and accepted essays ([KNOWLEDGE_GUIDE.md](KNOWLEDGE_GUIDE.md)), and skim the lessons that come out.
3. Measure whether they help, with the eval suite's `--rag` option.
4. With a domain and a Google Play developer account, package the Android app.

## Known limitations

- **Quality depends on the model.** At 4B parameters, the model sometimes writes clumsy rewrites, misses deliberate unconventional structure (it read a timetable-form essay as "a clear temporal sequence"), and catches only part of the grammar errors in a comprehensive review.
- **The eval scores are heuristics**, written by the same team that built the engine, on 8 fictional essays with one run each. They catch regressions; they do not prove expert-level feedback.
- **Speed.** CPU inference is slow: about 8–9 minutes for a comprehensive review of a 650-word essay on qwen3:4b. Running two reviews at once makes both much slower. None of this has been measured on the reference i7-1255U laptop, only on a 4-vCPU container.
- **The review queue is in-process.** Reviews interrupted by a restart are marked failed and not counted against quota, and it doesn't scale beyond one API process. (Reading supplied files does survive restarts.)
- **Lessons are checked for where they came from, not for whether they are wise.** A small model picks them, and some will be obvious or minor. Skim them.
- **Technique labels on accepted essays lean towards yes.** The model also found techniques in deliberately weak essays.
- **WebGL.** 3D scenes degrade gracefully without WebGL. Not tested on Safari.

## Not started

- Payments (out of scope for the free beta).
- Email delivery and a forgot-password flow.
- A durable multi-process job queue.
- Training any model. Annotation export tooling exists; nothing has been trained, and student essays are never used.
