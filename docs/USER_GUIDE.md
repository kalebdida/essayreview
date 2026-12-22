# User guide

## Getting started
1. **Register** at `/register`. Onboarding asks about you, the feedback tone and editing intensity you want, and whether to build an optional private *writing profile*.
2. **Create an essay** (`/essays/new`). Choose *Personal statement* or *Supplemental essay*.
   - Paste a draft, or upload `.docx`, `.txt`, `.md` or `.pdf`.
   - Supplemental essays need the **exact prompt**. Add the institution, the intended major if relevant, and **verified research notes**: facts you checked on official pages. The reviewer treats those notes as the only institutional facts it has, and flags anything else under "Needs verification."

## The workspace (`/essays/:id`)
- **Editor**: rich text, undo/redo, a live word counter with limit warnings, and autosave (about 1 s after you stop typing).
- **Save version** names a checkpoint. **History** lists every version. Select two to see a word-level diff, or restore one. Restoring saves your current text first, so it is always reversible.
- **Stats**: model-free measurements, including sentence length and variation, reading ease, commonly overused phrases, repeated words and openers, and possible mechanics issues. Click an item to find it in the editor.
- **Review**: choose one of 12 modes and run it. The review analyses a snapshot of the draft taken when you start, so you can keep editing while it runs. Notes appear while the review is being written, the first ones within seconds; the whole review takes about two minutes on a server without a graphics card. You can cancel it.
- **Suggestions**: line-level comments from reviews. Each one shows the original passage, the suggested revision, the reason, the benefit and the trade-off. **Accept**, **Edit** (apply your own wording) or **Reject**. Nothing changes without your click, and a version is saved before every applied change. If you have already changed the passage, the suggestion is marked *stale* and is never forced in.
- **Export**: `.docx` or plain text.

## Review modes
Comprehensive · Line-by-Line · Grammar · Structural · Narrative · Authenticity · Reflection · Prompt Compliance (needs a prompt) · Admissions Reader Simulation · Final Proofread · Conciseness · Opening & Ending.

## Reading a report
- The verdict and readiness give the overall picture.
- Your essay is shown with highlights: green for strengths, red for weaknesses, ochre for line comments. Click a highlight to jump to its comment, or a comment to jump to its passage.
- Weaknesses are tagged *critical / important / optional*. Matters of taste are labelled as such.
- **Diagnostic scores** (in some modes) use a published 1–5 rubric with an explanation. They are **not** admission predictions.
- **Quote verification**: every quotation is checked against your text. Unverifiable quotations are removed, and the report says how many.
- **Guidance consulted** lists the knowledge-base sources and Principle Cards that informed the review.

## Applications (`/projects`)
Group essays by cycle, track institutions, prompts, limits, deadlines and status, then **Build essay map**. The map finds shared people and places, repeated phrasing, vocabulary overlap and recurring themes across essays. It flags overlap without assuming that overlap is bad.

## Writing Academy and Library
38 lessons across Personal Statement, Supplemental, Techniques and Revision, with demonstrations, exercises and quizzes. The Library holds Principle Cards, published example essays, and search over the knowledge base. You can save items for later.

## Privacy
Your essays are visible only to you and are never used to train shared models. **Settings** lets you export everything as JSON, delete your writing profile, or delete your account.
