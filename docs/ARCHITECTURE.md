# Architecture & reviewing methodology

## Review pipeline (one model call per review)
1. **Snapshot**: the current draft is saved as an `EssayVersion` (`pre_review`), and the review always refers to it.
2. **Deterministic analysis** (`analysis/text_stats.py`): word count (the same regex as the frontend counter), sentences and paragraphs with offsets, sentence-length statistics, reading ease, repeated words, phrases and openers, a curated list of overused phrases, intensifiers, a passive-voice heuristic, and mechanics checks. These facts are given to the model as hints and shown to students directly.
3. **Retrieval** (feature flag `rag`): a focused query is built from the mode, category and opening. Hybrid Chroma-semantic plus BM25 search is fused by reciprocal rank, returning the top four chunks plus up to four approved Principle Cards. Admin-only sources are excluded.
4. **Prompting** (`analysis/prompts.py`): a core editorial charter (verbatim quotes only, untrusted-data rules, no invented institutional facts, no admissions predictions, taste vs. weakness, no ghostwriting), mode-specific instructions, category guidance (why-college, why-major, community and others), the score rubric, and a field guide.
5. **Constrained generation**: Ollama `format` = the JSON schema of `ReviewReport`. The output is parsed and Pydantic-validated, then sanity-checked (a real verdict and actionable content); on failure it retries once.
6. **Grounding validation** (`engine.validate_report`): every quote is located in the snapshot text (exact first, then whitespace- and typography-normalised) and given character offsets. Unverifiable quotes are removed from strengths and weaknesses. Line comments and corrections without a real passage are **dropped**. No-op corrections are dropped, and invalid source ids are stripped. Counts are stored and shown to the student.
7. Line comments and corrections become **Suggestions** (pending, with offsets). Applying one is a guarded, versioned, single-occurrence replacement.

## Prompt-injection defenses
Student text, context, research notes and retrieved chunks are wrapped in tags as untrusted data. The essay tag name is randomised per request, and a reminder follows the essay. Instruction-like sentences are detected, **withheld from the model input**, and reported to the student. Output sanity checks reject degenerate reports. Quotes can only come from the real text. A real-model regression test covers this; before these defenses, `qwen3:1.7b` obeyed an injected "reply PWNED".

## Security
Argon2 password hashing. JWT in an httpOnly SameSite=Lax cookie (Bearer is also accepted for API clients). Role-based admin guard. Every user-owned query is filtered by `user_id`, and missing and foreign rows both return the same 404. Editor HTML is sanitised to an allow-list. Uploads are validated by extension, magic bytes and size, and stored with mode 600. URL ingestion includes an SSRF guard and robots.txt checks. Login and register are rate-limited. Security headers and `no-store` are set on the API. Cascading deletes cover full account deletion, and JSON export is available.

## Phase B–D readiness (machine learning)
`dataset_items` and `annotations` support permissioned or fictional items, multiple reviewers per item, disagreement detection, hash-based deterministic train/val/test splits (duplicates can't straddle splits) and JSON export. The evaluation harness (`backend/eval`) tracks quote accuracy and fixture checks per model. No classifiers or fine-tuning are built yet, by design: they need a reliable labelled dataset first.
