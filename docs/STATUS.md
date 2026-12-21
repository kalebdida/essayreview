# MARGIN AI: project status

Last updated 2026-12-21. This file records what has been built, how it was checked, and what is still open. It is kept honest on purpose: where something has not been tested, it says so.

## What works and how it was verified

| Area | State | Evidence |
|---|---|---|
| Auth (register/login/logout, Argon2, httpOnly JWT cookie, first user becomes admin, invites) | Done | `tests/test_auth_isolation.py` |
| Per-user data isolation, admin-only routes | Done | pytest and the Playwright isolation test (student gets 403 on admin APIs) |
| Essays: TipTap editor, autosave, versions, restore, compare, upload text, DOCX/TXT export | Done | pytest, and Playwright (autosave → "All changes saved") |
| Review engine: 12 modes, RAG, constrained JSON, validation, verbatim-quote grounding | Done | pytest (fake provider), plus real runs on qwen3:1.7b (UI E2E) and qwen3:4b (eval) |
| Specificity enforcement: `[P#]` paragraph labels, anti-vague prompt rules, generic-comment filter, duplicate-span removal, paragraph numbers on every quote | Done | `test_validation_enforces_specificity` and `test_prompt_numbers_paragraphs_and_forbids_vagueness` |
| Prompt-injection defences (random essay tag, reminder, neutralising, sanity checks, user notice) | Done | slow test `test_real_local_model_review_with_injection` passes on qwen3:1.7b |
| Suggestions: accept, edit, reject, reset; guarded replacement; version saved before change | Done | pytest pipeline test; the report page can also apply suggestions directly |
| Review queue (in-process, concurrency limit, cancel, restart recovery), quotas (rolling 30 days) | Done | pytest (429 on quota; interrupted reviews released on startup) |
| Knowledge base: PDF/DOCX/TXT/MD/HTML/URL ingestion, metadata, rights, chunking, Chroma and BM25 hybrid search, reprocess/OCR, reindex | Done | pytest, and Playwright (admin uploads a Markdown guide; it reaches "ready" and is cited in a real review) |
| Principle Cards (admin approval), example essays and annotations, Writing Academy (38 original modules, quizzes) | Done | pytest; Playwright marks an academy module complete |
| Applications and Essay Map (overlap and theme detection) | Done | pytest |
| Writing profile (consent, export, delete), account export/delete | Done | pytest |
| Admin: overview, users/quotas, invites, models (list/pull/test/switch), usage, quality, errors, flags, dataset/annotation export | Done | pytest; Playwright switches the active model in the UI |
| Evaluation harness (`python -m eval.run_eval`) | Done | qwen3:4b run on 2026-12-21: weak_generic 4/4 checks, strong_specific 4/4 (remaining fixtures were still running when this file was written) |
| PostgreSQL support and Alembic migrations | Done | full non-slow suite passes on PostgreSQL 16; `alembic upgrade head` and `alembic check` are clean |
| Frontend design: "ink & highlighter" identity, motion throughout, Three.js on landing, auth, every app page background, review progress and report | Done | `tsc` clean, `next build` passes, screenshots reviewed |

## Review page (rebuilt)

- A summary hero with the verdict, the "before you submit" explanation, animated counts and a 3D readiness orb. The orb's colour and turbulence follow the readiness level, and its beads count strengths and issues.
- The annotated essay has paragraph numbers in the gutter, colour-coded highlights that draw in, hover previews and kind filters.
- A sticky section navigator with scroll-spy and a priority filter.
- Every note shows its paragraph (`P3`), the quoted passage (click it to jump to the text), and suggestions as a word-level diff against your sentence, with gains and costs. You can apply, dismiss or copy from the report itself.
- **Walk through notes** opens a full-screen, keyboard-driven (← →) pass through every note in priority order. Each note is shown beside its paragraph in context, and you can apply or dismiss as you go.
- The revision plan is a checklist with progress, saved per device.

## Known limitations

- **Speed.** CPU inference is slow. On the reference-class container a comprehensive review takes about 7–12 minutes on qwen3:4b and 1–3 minutes on qwen3:1.7b. Running two models at once (for example the eval and a user review) makes both much slower.
- **Small-model quality.** qwen3:1.7b follows the format but gives shallower feedback, and in grammar mode it tends to give style comments rather than corrections. qwen3:4b is the default for that reason.
- **Generic-comment filter** is heuristic: a phrase list plus overlap with the quoted passage. It can miss vague feedback phrased in new ways, and rarely it can drop a terse but valid comment that has no suggestion.
- **Queue** is in-process: jobs don't survive a restart (on startup, interrupted reviews are marked failed, are not counted against quota, and no longer block new reviews), and it doesn't scale beyond one API process.
- **`./start.sh`** has been syntax-checked and its individual steps run manually, but it has not been run end to end on a fresh machine.
- **WebGL.** 3D scenes are lazy-loaded, render at reduced resolution, and are static when "reduce motion" is set. On machines without WebGL the pages still work, without the 3D layer. This hasn't been tested on Safari.
- **OCR** requires `tesseract` on the host. It is detected at runtime and reported in the admin knowledge page.

## Not started or future work

- Payments (out of scope for the free beta; plan field and quotas are in place for it).
- Email delivery and a self-service password reset (signed-in users can change their password; there is no forgot-password flow yet).
- A durable job queue (e.g. a database-backed worker) for multi-process deployment.
- Training a model on the Phase B annotation dataset (tooling and export exist; no model has been trained).
