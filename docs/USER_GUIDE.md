# User guide

**See first what comes back.** Two whole reviews are open to everyone at `/example`, without an account. MARGIN wrote them about essays invented for testing, and they are shown word for word. You can open every note, walk through them and try a fix.

## Getting started
**The owner** opens the site first, with the setup word if one is set, and makes the first account. The desk then shows one link for everybody else, and **Invite testers** (in the menu) keeps it: the link, what testers will do, who has joined, and a switch that closes the door again.

**Testers** open that link (`/join`) on any phone or computer. It says what happens, step by step: create an account, paste an essay, read the notes. There is no code to type and no email to confirm.

1. **Create an account.** Three short questions follow: about you, how MARGIN should talk to you, and an optional private *writing profile*.
   - **Your choices are used in every review**: the tone (*Gentle*, *Balanced*, *Direct*), how much MARGIN marks (*Light*, *Moderate*, *Thorough*), American or British spelling, and how you apply (first-year, transfer, international). A gentle review names the same problems as a direct one. Change them under Settings at any time.
2. **Create an essay** (`/essays/new`). Choose *Personal statement* or *Supplemental essay*.
   - Paste a draft, or upload `.docx`, `.txt`, `.md` or `.pdf`.
   - Supplemental essays need the **exact prompt**. Add the institution, the intended major if relevant, and **verified research notes**: facts you checked on official pages. The reviewer treats those notes as the only institutional facts it has, and flags anything else under "Needs verification."

**"MARGIN is waking up."** On a free server MARGIN sleeps when nobody has used it for a quarter of an hour, and the next visitor waits about half a minute. The page says so. You can go on writing meanwhile; it is saved as soon as MARGIN is awake.

**Old or slow devices.** Some of MARGIN's pictures are drawn in 3D. Where that would make the pages slow, MARGIN shows flat ones by itself. You can decide it yourself under Settings, "This device".

**Forgot your password?** Ask the person who runs the site. They can make you a link for choosing a new one; it works once, within 24 hours. Your essays stay as they are, and devices that were signed in with the old password are signed out. To change a password you still know, open Settings.

**Without a mouse, or with a screen reader.** Every page can be used with the keyboard and names what is on it. In "Walk through notes" the arrow keys move, Esc closes. If your device is set to reduce motion, MARGIN keeps still.

## The workspace (`/essays/:id`)
On a computer the essay stands on the left and its tools beside it. **On a phone** a bar at the bottom switches between **Text**, **Review**, **Suggestions**, **History** and **Details**. Tap a note under Review and it comes along into the text: its passage is marked, and above it are buttons for rewriting it and for the next note.

- **Editor**: rich text, undo/redo, a live word counter with limit warnings, and autosave (about 1 s after you stop typing). Without a connection you can go on writing on the open page: it says that your last changes aren't saved yet and saves them by itself when the connection is back. Don't close the page before that.
- **Several devices**: open the same essay on a phone and a computer. When you come back to a page that was open the whole time, it shows the newest text. If both changed the essay, the last one to save wins, MARGIN tells you, and the other text is kept under History.
- **Save version** names a checkpoint. **History** lists every version: a line for about every ten minutes of writing (the last 20 are kept), one before every review and applied suggestion, and one whenever much of the text was deleted or replaced, so "delete everything and start over" can be undone. Select two to see a word-level diff, or restore one. Restoring saves your current text first, so it is always reversible.
- **Stats**: model-free measurements, including sentence length and variation, reading ease, commonly overused phrases, repeated words and openers, and possible mechanics issues. Click an item to find it in the editor.
- **Review**: choose one of 12 modes and run it. The review analyses a snapshot of the draft taken when you start, so you can keep editing while it runs. Notes appear while the review is being written, the first ones within seconds; the whole review takes about two minutes on a server without a graphics card. You can cancel it.
- **From your last review**, under Review: what only you can do about the last report, as a list to work through while you write. The passages it is about are underlined in your essay; click one to find its note, or a note to find its passage. A passage you have changed is crossed off by itself. You can also leave one as it is.
  - **Does it work now?** MARGIN reads the new version of just that passage next to its note and answers "Yes, this works now", "Better, but not there yet" or "Not yet", with a reason and, if something is left, the next step. That takes a few seconds and doesn't count as a review.
  - **Answer it**: where MARGIN asked you something, write down what really happened, unpolished. **Fit it in** shows two ways of putting your answer into the sentence, made of your own words and nothing else. Use one, copy it, or write your own.
  - You can ask up to 40 of these small questions in 24 hours.
- **Suggestions**: line-level comments from reviews. Each one shows the original passage, the suggested revision, the reason, the benefit and the trade-off. Where MARGIN asked you something, you can answer it here as well. **Accept**, **Edit** (apply your own wording) or **Reject**. Nothing changes without your click, and a version is saved before every applied change. If you have already changed the passage, the suggestion is marked *stale* and is never forced in.
- **Export**: `.docx` or plain text.

## Review modes
Comprehensive · Line-by-Line · Grammar · Structural · Narrative · Authenticity · Reflection · Prompt Compliance (needs a prompt) · Admissions Reader Simulation · Final Proofread · Conciseness · Opening & Ending.

## Reading a report
- The verdict and readiness give the overall picture.
- **Since your review of …** appears from the second review on: which of the passages marked last time you changed, cut or left as they were, with your changes drawn into the old sentence, and whether there is a new note in the same place. You can compare with any earlier review of the essay. MARGIN compares the two drafts word by word for this, without the AI. It can see *that* you changed something; whether it is better is for you to judge.
- **A question for you**: press **Answer it** and MARGIN shows how your answer could go into the sentence.
- Your essay is shown with highlights: green for strengths, red for weaknesses, ochre for line comments. Click a highlight to jump to its comment, or a comment to jump to its passage.
- Weaknesses are tagged *critical / important / optional*. Matters of taste are labelled as such.
- **Diagnostic scores** (in some modes) use a published 1–5 rubric with an explanation. They are **not** admission predictions.
- **Quote verification**: every quotation is checked against your text. Unverifiable quotations are removed, and the report says how many.
- **Guidance consulted** lists the knowledge-base sources and Principle Cards that informed the review.

## Applications (`/projects`)
Group essays by cycle, track institutions, prompts, limits, deadlines and status, then **Build essay map**. The map finds shared people and places, repeated phrasing, vocabulary overlap and recurring themes across essays. It flags overlap without assuming that overlap is bad.

## Writing Academy and Library
38 lessons across Personal Statement, Supplemental, Techniques and Revision, with demonstrations, exercises and quizzes. You can save lessons for later.

**Library → Ask the books**: ask anything about writing your essay ("How do I end without a moral?"). MARGIN looks through all the books and articles it has, answers in up to four points, and names the book and page of each, so you can check or read on. Tap a book to ask only that one, or name its writer in the question. It says so when the books don't answer something. It never shows sentences from the books, never retells anyone's essay, and won't write an opening for you. Up to 30 questions a day; neither the questions nor the answers are saved, so copy what you want to keep. Below it are the lessons MARGIN has drawn from its reading, and published example essays.

## Privacy
Your essays are visible only to you and are never used to train shared models. **Settings** lets you export everything as JSON, delete your writing profile, or delete your account.
