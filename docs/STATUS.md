# MARGIN AI: project status

Last updated 2026-12-23. This file records what has been built, how it was checked, and what is still open. Where something has not been tested, it says so. Numbers come from the stored files in `docs/evals/` and `docs/perf/`, or from the runs described here.

**MARGIN is online for its beta** of three or four testers, on Render's free plan with the database at Supabase and the AI at Cloudflare. **Reviews work:** about 10 seconds each, with the first checked notes after 3 to 4 ([PERFORMANCE.md](PERFORMANCE.md)). The whole library is searchable. The AI has studied all 168 accepted essays and is reading the books at night, with better instructions than the first time; about three more nights are left. **On 23 December reviews were paused** until about 14:30 UTC, because the night's reading had used up the free allowance (see "Reading at night").

## Phase 4: fast reviews, the real library, hosted services

| Area | State | Evidence |
|---|---|---|
| **Faster local reviews**: new default model gemma4:e4b-it-qat | Done | 395 s → 128 s per review on the same machine, same score ([MODEL_COMPARISON.md](MODEL_COMPARISON.md)) |
| **Notes appear while the review is written**, each checked first | Done | First problem 6 s after pressing Run in the real app with the local model; `tests/test_live_review.py` |
| **The owner's library**: 6 books, a university worksheet, two research reports and 168 accepted essays | In, word for word: 1,605 searchable passages, compared with the originals word by word. 265 lessons on 24 December, from both research reports, all 168 essays, the worksheet and the three guides. The worksheet and two guides have been read with the better instructions, the third guide is begun. **The rest of it and the three collections of essays are still to be read that way**: 1,079 passages, about 360 a night (reviews already search them). One guide was taken out again on 24 December, with its passages and its 21 lessons | Counted in the database after loading. After one guide was removed, 50 pages and 100 search results of the live site no longer named it, and nothing of it was left in the database. The lessons of 24 December were read as a student and compared with every book and essay: the longest run of words in common is 8, in two lessons. Kept outside this repository, because the texts are other people's |
| **No copying from books**: a note that repeats nine words in a row from a source is dropped | Done | `tests/test_hosted.py`, `tests/test_lessons.py` |
| **Credits** (Library → Credits): every shared book with its author and the copyright line it prints itself, or the one typed in by the owner. Nothing is guessed: a source without a line has none. The privacy page says the same to visitors | Done, online since 2026-12-23 | `tests/test_credits.py`, `e2e/flow.spec.ts`. Naming an owner isn't permission, see [the knowledge guide](KNOWLEDGE_GUIDE.md#rights) |
| **No student can read a book here** | Checked on 2026-12-23 in a copy with the owner's library, and with 17 answers of the live site | Signed in as a student, 109 answers of the site (search, lessons, advice, Academy, examples) were compared with every book and accepted essay: the only nine words in a row were chapter names, which say where to look. The longest run in the 190 lessons is seven words |
| **No book's text in this repository** | Checked on 2026-12-23 | Every file was compared with the owner's library. Three practice sentences in the tests and one phrase in a comment came from it and were replaced; what is left in common are everyday phrases of seven or eight words |
| **No unsourced figures**: a note or verdict sentence with a percentage or "1 in 100" that isn't in the essay is dropped | Done | `tests/test_grounding.py` |
| **Hosted model** (Cloudflare's free plan), chosen by a setting, never automatic | In use at Cloudflare. DeepInfra is built but **has never been tried** | About 50 reviews of the fictional test essays on the live site; score 0.95 over all eight, against 0.85 for the best local model ([MODEL_COMPARISON.md](MODEL_COMPARISON.md)) |
| **A review in five parts written at the same time** | In use with the hosted model | Live: 7 to 13 s, also with three students at once. A part that stays silent is asked again from another copy ([PERFORMANCE.md](PERFORMANCE.md)). All eight essays on 23 December: 0.95, in one answer 0.91 |
| **A strong essay may be done.** The main advice may be empty, a question goes when the essay already answers it, an optional complaint about a passage that is praised goes, and the summary then says that nothing has to change | Online since 2026-12-23. **It still happens now and then**: one strong essay was asked for a link that it makes | `tests/test_live_review.py`; the three strong test essays live: 6 notes instead of 9 |
| **Hard stops** ($5 a month, and an own limit for 24 hours) booked before each call; Cloudflare's free allowance stops by itself | Done | `tests/test_hosted.py`, including parallel calls at the limit and Cloudflare's own refusals. Cloudflare's stop was reached on the live site on 23 December at 00:17 UTC |
| **Supabase**: own schema that its public web API can't read | In use, through a login that can reach only MARGIN's own tables | The live site created its tables and loaded the library (12 MB, 8.5 s); Supabase's security check reports nothing; the fast suite passes on a PostgreSQL laid out the same way |
| **A 512 MB server with a tenth of a processor** | Works with the stand-in model | Starts in 60 s; whole library loads in 33 s; eight reviews at once finish in 30 to 35 s; under 300 MB |
| **Northflank's free size** (half a processor, 1 GB) | Works in a local container of that size, with the stand-in model. **Not yet run at Northflank** | Starts in 13 s; eight reviews at once finish in about 20 s; 309 MB |
| **A database address that is hard to get wrong** | Done | The password is given on its own; a wrong address or password is explained in one sentence in the log and never repeated there; `tests/test_hosted.py` |
| **Render** | Online | Built and started in 90 s; pages answer in 0.2 to 1.1 s; sign-up without the setup word, private pages without a login and the library address without its token are all refused; phone view checked by eye, 2026-12-22 |
| **A door to Cloudflare's AI without copying any token** (`deploy/cloudflare-worker.js`) | In use | `node --test deploy/cloudflare-worker.test.mjs` (5 passed); every live review goes through it |
| **Owner first**: on a public address nobody can sign up without the setup word until the owner has | Done | `tests/test_auth_isolation.py` |
| **Reading at night, with half of the AI's allowance at most.** A timer in Supabase opens the site for it | Done, and seen on the live site: on 24 December it opened at 01:00 UTC, read for 12 minutes, wrote 141 lessons and stopped by itself at its half. An hour later a review took 7 seconds | `test_reading_leaves_half_of_every_24_hours_to_students`. The first real night, 22 to 23 December: the site opened by itself at 23:00 UTC and read the last 22 accepted essays and three books, 139 new lessons. It also used up the reviews of the next day (see below) |
| **Chapters of a book** are recognised in PDFs that don't mark them, and running lines, divided words and joined letters are cleaned up | Done | `tests/test_books.py`; the owner's nine PDFs compared with the version before: nothing but running lines is gone |
| **A score never praises what the main advice wants changed** | Done | Seen once in 33 stored reviews, none caught by mistake; `test_a_score_does_not_praise_what_the_advice_wants_changed` |
| **A forgotten password**, without email: the owner makes a link under Admin → People. It works once, within 24 hours; a new password signs out every other device | Done | `tests/test_auth_isolation.py`; walked through in a browser with the owner on a computer and on a phone, 2026-12-22 |
| **No word of an essay gets lost.** Saving repeats by itself without a connection, after being signed out, or when the server is away. An essay open on two devices never overwrites itself unseen. History has a line for every ten minutes and whenever much is deleted or pasted over | Done | `tests/test_essays_reviews.py`, on both databases; Playwright; twelve situations walked through in a browser with a phone and a computer, 2026-12-22 |
| **Devices without 3D graphics, or too slow for them**: the scenes are drawn flat, the essay's own page with its strokes included. MARGIN notices it when the processor has to draw 3D for want of a graphics chip, or when a device manages fewer than ten pictures a second; Settings can overrule it | Done, online | `e2e/without-3d.spec.ts`, `e2e/slow-3d.spec.ts`; every main page opened with 3D switched off, 2026-12-22 |
| **Nothing fails silently**: buttons, lists and pages say what went wrong, and offer to try again. Unforeseen errors and broken pages are listed for the owner, without any essay text | Done | `tests/test_privacy.py`; lost connection, server away, wrong address and a broken page tried in a browser, 2026-12-22 |
| **Lessons that say how.** The reader is asked for the steps, questions and tests a book gives, not for its slogans, and two rules that threw away good lessons were corrected | Done. **The hosted model has not used it yet** | Tried on six passages of the owner's books with the local model: 29 lessons, most with something to do ("read only the first sentence of every paragraph aloud"). The limits for "stands there" and "says the same" came from another embedding model than the one used online, where they would have refused 9 of 10 honest rewordings; measured again with the right one. `tests/test_supply.py` |
| **On a phone MARGIN moves and behaves like an app.** Pages slide between bars that stay, also with the back button. Lists, dates, questions and missing fields are MARGIN's own: nothing opens the phone's grey lists or a browser window, and what is chosen carries a highlighter stroke instead of an outline or a circle. A tap on a word no longer opens Google's panel in Chrome | Done, online since 2026-12-23 | The owner's own phone showed all three problems on 23 December. `e2e/mobile.spec.ts` checks in a phone-sized Chrome that pages really move, that a tap on a word is answered (which is what keeps Google's panel away) and that no native list is left; the pages walked through by eye. **Google's panel itself can only be seen on a real phone**; the virtual one has no Google services |
| **An essay on a phone**: a bar for text, review, suggestions, history and details. A tapped note comes along into the text, with its passage marked | Done, online since 2026-12-23 | `e2e/revise.spec.ts` on a computer and a phone |
| **Accounts explain themselves**: a welcome screen, one link for testers (`/join`) that says what will happen, and **Invite testers** for the owner with that link, who has joined and a switch that closes the door | Done, online since 2026-12-23 | `e2e/mobile.spec.ts` plays a tester from the link to their first essay; the owner's first visit, a tester joining and the closed door walked through in a browser, 2026-12-23 |
| **Tone, amount, spelling and way of applying change a review.** They could be chosen before, but no review used them | Done, online since 2026-12-23 | `tests/test_wishes.py`; the usual choices (balanced, moderate) ask exactly what was asked before. One essay on the live site, read by eye: direct and light gave 4 blunt notes in 8 s, gentle and thorough 7 kinder ones in 13 s |
| **The library's index.** Lessons by part of the essay, with a search and the book chosen on the shelf; a line opens where it stands | Done | `e2e/flow.spec.ts`; walked through on a computer and a phone with 190 lessons, axe-core clean, 2026-12-23 |
| **"Show in essay" on a phone.** Words typed right after it could replace the whole passage | Found by the click tests and fixed, 2026-12-23 | `e2e/revise.spec.ts`, ten runs in a row |
| **Waking up.** One process does the start's work instead of four, and people read why they are waiting: over the open page, or on MARGIN's own waiting page | Done, online since 2026-12-23 | Measured on the live site: **45.6 → 28.6 s** from the first knock to the first answer. Processor time of a start 4.55 → 2.04 s; `tests/test_start.py`, `e2e/sw.test.mjs`; walked through in a browser on a phone and a computer against a stand-in that sleeps the way Render was measured to, 2026-12-22 |
| **What you did since the last review**: which marked passages were changed, cut or left, in the report and beside the essay, where changed ones are crossed off while you write. No AI | Done, online since 2026-12-23 | `tests/test_progress.py`, `e2e/revise.spec.ts`; walked through in a browser on a phone and a computer, 2026-12-22 |
| **A question about one passage instead of a whole review**: "Does it work now?" and "Answer it" | Online since 2026-12-23 | `tests/test_followup.py`; one of each on the live site: a cliché swapped for another was refused in 3.4 s, and an answer gave two sentences with nothing added in 1.7 s. With the local model 9 of 11 rewritten passages were judged as expected and 2 more strictly, among them one that told the AI what to answer; all 7 answers gave at least one version, none with anything added |
| **Ask the books** (Library): a question about writing is answered in new words from the books and articles, each point with its book, chapter and page. Tap a book to ask only that one | Online since 2026-12-23 | `tests/test_ask.py`, `e2e/flow.spec.ts`; two questions on the live site, answered in 5 to 6 s with book and page. Before that, eleven questions to the owner's own library with the local model, 2026-12-23: six answered well from fitting pages (how to end without a moral, with the right two pages), three only in part (bad grades, the four types of essays in one book, boring topics), and two got the plain no they should (Mongolia's capital, "Write me an opening"). No copied sentence and no name out of an essay got through. The small model's later points sometimes drift off the question |
| **The search counts rare words more**, on PostgreSQL as before on SQLite, for questions and for reviews | Done, online since 2026-12-23 | Of the 29 things reviews look up, 24 get at least one other passage among the best three. Read side by side, most are nearer to the subject (for wordiness a chapter on concise writing instead of a spelling list), a few aren't |
| **When the free AI allowance is used up**: Run says so and in how many hours reviews are back; nothing is started, and nothing failed is left behind | Done in a local copy | `test_when_the_day_is_used_up_nothing_is_started`, `test_near_the_end_of_a_free_allowance_the_service_itself_is_asked`; walked through in a browser on a phone against a stand-in that refuses as Cloudflare does, 2026-12-23. The very first review that is refused still ends as a failed one |
| **Online before the AI is connected**: everyone reads that reviews aren't switched on yet, in plain words; only the admin pages name the missing setting | Done | `tests/test_hosted.py`; the owner's link, sign-up, welcome steps, desk, library page and a review attempt walked through in a browser |
| **The way back leads to where you were.** A link opens a page at its top; the back button, the arrow back and a reload return to the place on the page that was left, on an essay's phone view to the place in the text | Done | `e2e/place.spec.ts` on a computer and a phone. Found on 2026-12-23 while looking at a picture of a new page: 6 of 28 links opened a page in the middle, and the way back always led to the top |
| **Every page fits a phone** | Done | Every page measured at 412 pixels wide, a finished report included; at 360 pixels all but sign-up and the welcome steps, 2026-12-22 |
| **Report opens with the student's own page**, a stroke for each note | Done | Checked by eye on desktop and phone; choosing a stroke opens its note |
| **Two whole reviews for everyone to read**, before signing up, and a passage of one on the front page with its real notes instead of the hand-written sample there was before | Done, online and on the preview page | `tests/test_examples.py`; `e2e/example.spec.ts` (no account, nothing sent, computer and phone); the static preview built and clicked through |
| **Accessible pages**: every page passes the WCAG 2.2 AA rules of axe-core, 4.14. The walk-through and the phone menu keep the keyboard inside and give it back. On a device set to less motion nothing slides or turns | Done, online. Automatic rules find only part of what can be wrong; **nobody has tried it with a real screen reader yet** | A check of 33 kinds of page in `e2e/flow.spec.ts`; also at phone size and with menus, the walk-through and the answer box open, 2026-12-22 |
| **Every page has a name of its own** in the browser's tab, and a report says which essay it is about | Done, online since 2026-12-23 | `e2e/flow.spec.ts` compares the names of all pages |
| **From a blank page to a draft** (`/write`): short questions, one subject chosen from the answers, further questions about it, a shape, one part at a time on a sheet with the own answers beside it, the whole read aloud. Ten kinds of essay. MARGIN asks and never writes a sentence. Everything but three buttons works without the AI | Done, online since 2026-12-23 | `tests/test_guide.py`, `e2e/guide.spec.ts` on a computer and a phone; walked through on the live site with a test account. Two of its three AI buttons were pressed there: concrete questions after 2 to 3 s. The third has only run against a stand-in |
| **38 lessons written in full**, each with weak and strong versions side by side, what usually goes wrong, a prompt to write to with a sheet that keeps the text, questions, passages from the library with book and page, and official pages. The owner can change each of them, hide it, or write their own | Done | `tests/test_academy.py`, `e2e/lesson.spec.ts`, `e2e/flow.spec.ts`. All examples are invented; the official pages were found through a search engine, not opened from here |
| **Large type, large buttons, no endless pages.** Nothing that is read is smaller than 15.5 pixels on a laptop, and buttons are at least 38 pixels high; long lists show a few rows and a search. The water moves behind every page | Done | A script measured the pages at 1440 and 400 pixels wide, 2026-12-23; the click tests on a computer and a phone |
| **Stats beside an essay**: a bar for every sentence to slide over, and words that come back, to walk through. Counted, no AI | Done | `test_the_numbers_of_a_draft_list_its_sentences_in_order`; walked through in a browser on a computer and a phone |
| **What isn't there says so**: a deleted, mistyped or someone else's address inside the workspace gets a page with a heading and a way back, not one bare line | Done, online since 2026-12-23 | Seven such addresses in `e2e/flow.spec.ts` |
| **The online version is built from exact versions** of every Python package (`backend/requirements.lock`), so a release by somebody else can't change it overnight | Done; used from the next deploy on | `tests/test_versions.py`. None of them, and none of the website's packages, has a known security hole (`pip-audit`, `npm audit`, 2026-12-22). ChromaDB has four without a fix, all in its server, which MARGIN doesn't run; it is only used on your own computer, never online |

**Bugs found and fixed on the way**
- Eight people signing in at once ran a 512 MB server out of memory and stopped it. Each password check took 64 MB; now 19 MB, two at a time.
- Checking the notes of one review took 0.34 s of processor time, which is over 3 s on a tenth of a processor. Now 0.13 s.
- The container couldn't start without a signing key even when it was meant to make one.
- Reading ahead of time the essay of a student who had not asked for a review yet is switched off for hosted models: nothing is sent before the button is pressed.
- The hosted model now and then writes nothing but blanks, or stays silent for 20 seconds. Both are noticed and asked again. A model that writes the same lines over and over, hosted or local, is stopped too (`tests/test_circles.py`); what it had finished before that is kept.
- Two parts of one review contradicted each other (one asked for a longer explanation where the other cut it). Only the revision plan gives advice now.
- "Export everything" left out ratings, the decisions on suggestions, saved items, Academy progress and some essay details, although the privacy page promises everything. A test now fails if a new table is forgotten.
- One lost connection to the AI service was shown as "reviews are unavailable". It is asked once more before saying so.
- **On a device without 3D graphics no page opened at all**, not even the sign-in page.
- **A failed save said "retrying" but didn't retry**, and an older text could take the place of a newer one that was still waiting. A suggestion applied at that moment would have replaced the unsaved words.
- History kept a single autosave that was overwritten for ever, so "delete everything and start over" removed the old text from History, too.
- The same essay open on two devices: the one that saved last silently replaced what the other had written.
- Without a connection "Your essays" said "Nothing here yet", and other pages led to the sign-in page. Many buttons did nothing.
- One invisible character, as comes along when copying from a PDF, kept a draft from being saved on PostgreSQL.
- **An essay copied from Google Docs or Word into "New essay" lost all its paragraphs.** Text from a PDF got a break at every line, and its joined letters hid words from the comments. An uploaded file showed `&#x27;` instead of apostrophes. Measured now on 48 made-up PDFs in six layouts: no wrong break, 92% of the paragraphs found, no word changed.
- A database error during a save would have put the essay's text into the server's log.
- **The Android app crashed at the moment it should have opened the site**: a page that its library switches on wasn't declared. Found on the virtual phone, before anybody had the app.
- **A browser from before 2022 showed an empty page.** It now says that it is too old and how to update it (`public/too-old.html`), seen with a real Chrome 83.
- The address after signing in (`?next=`) could lead to another website.
- Where a school's Wi-Fi answers with its own sign-in page, the editor would have said "All changes saved". Only an answer from MARGIN counts now.
- The page of a book that is still to be read asked for news every 2.5 seconds, for as long as it was open, and each time wiped what the owner was typing into its title.
- **The night's reading used up the next day's reviews.** Cloudflare's free allowance doesn't start again at 00:00 UTC, as its page says; what was used the evening before still counted. MARGIN now adds up the last 24 hours, leaves half of them to students, and asks Cloudflare itself when reviews are possible again.
- **A whole book was skipped and reported as read.** Its copyright line stands under every page in bigger letters than the text, so it was taken for the title of each page, and parts called "copyright" are skipped. In another book the contents page swallowed the first chapter. A title that covers more than such a part ever does is no longer believed.
- In one book "first" and "reflect" were written with joined letters (ﬁ, ﬂ), so a search for them found nothing; in others "first-time" had become "firsttime".
- On a day without any AI allowance left, every press on Run left a failed review and one more version of the essay, and the message named an hour in UTC.
- The website could open a few seconds before the API when a sleeping site woke up.
- The last button on the front page was dark text on a dark ground: nobody could read "Join the free beta" there.
- 32 menus on the users page, and a few elsewhere, had no name for a screen reader; in the walk-through the keyboard wandered off behind the open layer.
- A mistyped report address was answered with "Input should be a valid integer". On paper, headings could stand alone at the foot of a page.
- Blurred glass in front of the moving background took more than half of the pictures a second from the essay page on a slow device, and one small spinner kept a whole processor busy while a review ran.
- On phones, pages with a wide table had a dark patch behind the heading, and the columns were squeezed together.
- A test that only ran with a local embedding model still expected an old rule for books with a blank page. It now runs everywhere.
- **Pages didn't move on phones.** What slid in from the side made the page wider than the screen, and Chrome drops the move to the next page when the width changes. The back button showed no movement at all.
- A list on a computer closed by itself when the page was still scrolling as it opened.
- "The nurses" counted as an invented person in an essay about "a nurse", and "no professor" in one about a college. Such notes were lost.

**Not tested in this phase**
- More than three students at once on the live site (eight at once in a local copy of it).
- What the hosted model makes of the books with the new instructions (row "Lessons that say how"). So far only the local model has tried them.

## Phase 3: send files, and get off localhost

The goal: the owner only supplies raw books, articles and accepted essays; everything else happens by itself, on a real server with a real database.

| Area | State | Evidence |
|---|---|---|
| **Send files page.** Drop books, articles, photos, ZIPs or accepted essays; no forms | Done | `tests/test_supply.py`; Playwright; desktop and phone screenshots checked by eye |
| **Reading.** Every source is read from start to end and turned into lessons, with rules that reject invented, copied or repeated ones | Done | `tests/test_supply.py`; a whole public-domain book read by the real model on the test server: 5 lessons in use, none outdated. A real student review then used four of its passages and one of its lessons |
| **Accepted essays.** Split, cleaned of contact details, studied for ten techniques, counted; private unless the writer agreed | Done | 4 fictional essays in one file on the test server: 3 lessons, each with a true count ("Seen in 3 of 4…"). Another run covered all 8 eval essays |
| **Students first.** A review interrupts reading, which resumes afterwards; work also survives restarts and a stopped model server | Done | `test_reading_waits_for_reviews_and_survives_a_missing_model`. On the test server, a review started within 2 seconds while a book was being read, and reading resumed after the model server was restarted |
| **PostgreSQL holds everything**, including the original files, vectors (pgvector), full-text search and the work queue | Done | Fast suite passes on PostgreSQL 16; the test server ran PostgreSQL 17 |
| **Upgrading an older database** keeps its data | Done | `tests/test_migration.py` (SQLite). An older PostgreSQL database with data was not tried |
| **One-command server**: Docker image, HTTPS, install, update | Done, on a test machine | Installed from a fresh clone; ran again as an update, including to newer versions, with data and secrets unchanged |
| **Backup and restore** | Done | A backup from one test server was restored on another; counts matched, sign-in and search worked, reading resumed |
| **Installable app**, offline page, privacy page | Done | `e2e/mobile.spec.ts`: Chrome reports no install errors, the offline page appears, and nothing private is kept on the device |
| **Android app** (`android/`) | Built and signed | The site in a thin wrapper that wakes a sleeping server first; how to build it: docs/DEPLOYMENT.md. Run on a virtual Android 11 phone against the live site: it found the server asleep, said so, woke it and opened the site without an address bar. Not yet run on a real phone |
| **Play Store** | Prepared only | The site can prove ownership to Android, and has the privacy and deletion pages. Nothing has been submitted: that needs a domain and a developer account |

**Bugs found and fixed on the way**
- Text recognition for scanned pages had never worked. It was hidden because the test machine lacked `tesseract`.
- Uploads over 10 MB hung forever behind the website's proxy. A 60 MB ZIP now takes under a second locally.
- If the model server stopped during work, files were marked failed for good. They now wait and carry on.
- The first full read of a 1918 style guide put outdated rules into use, such as "hyphenate *to-day*". Spelling, punctuation and usage rules are now discarded, those sections are skipped, and the book was read again to check.
- The model runner kept up to 8 GB of past prompts in memory. That would have crashed the recommended 8 GB server, and it left students' essays in memory. It is now off. With the model limited to 5.5 GB of memory, half a book was read without running out.
- Reviews could look up a book's spelling lists and licence text. They no longer do.
- The rules that check lessons were then too strict and threw away good advice from a short article. They now also compare meaning, with a threshold measured on real lessons.

**Not tested in this phase**
- A real server on the internet with a public certificate and domain. The test used the same installer and containers on this machine, with a locally trusted certificate.
- Docker's own install script, ARM servers, and a hosted PostgreSQL.
- Real published books. Only a public-domain one (Strunk, *The Elements of Style*), short test files and fictional essays were used. No comparison has been run yet of review quality with and without a supplied library.
- A server with only 8 GB in total. The model alone was held to 5.5 GB on a larger machine.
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
| Comma splices ("The bus was late, I missed the exam") | The model overlooked these in every stored review of an essay that has two of them, so a rule looks for them (`analysis/splices.py`). It is careful on purpose: tried on 110,000 sentences of edited English (the 168 accepted essays, the books, software manuals), nearly every find was a real mistake or a passage cut in half; of 30 made-up ones it had never seen it found 17, and 25 after the obvious gaps were closed. The note says that a full stop is only one way to mend it, and that writers sometimes keep the comma on purpose. **Not yet on the live site.** |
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
- The model is asked for few notes (comprehensive: at most 4 problems and 4 line comments, 6 from a hosted model; optional remarks about a "slight" fault are dropped), and observation, interpretation, recommendation and questions are kept separate.
- Problems are written first, each together with its fix, because notes are shown while the review is being written.
- Lessons are chosen per essay: quick signs in the draft (a borrowed opening, an announced lesson, a claim without proof, another person as the main character, a list of awards) and the kind of essay decide which ones the model reads.
- Scores are labelled as a rough diagnostic, not a grade or a measurement.
- Eval (qwen3:4b, current engine): accuracy 0.94, specificity 0.62, actionability 0.85, prompt fit 1.00.

### Speed

Profiling came first ([PERFORMANCE.md](PERFORMANCE.md)). It showed that 97% of a warm review is the model writing tokens, so the work went into writing fewer, better tokens, keeping the model warm, sizing the context and showing honest progress. A staged pipeline was not justified there. A hosted model writes a review in five parts at the same time (phase 4).

- Across the eval suite on qwen3:4b, mean review time fell from **578 s to 395 s (−32%)** while the quality score rose from 0.74 to 0.83.
- On qwen3:4b, a full 650-word essay took about 8–9 minutes on CPU. Phase 4 changed that.

### Models

qwen3:4b stayed the default in this phase (replaced in phase 4). Measured comparisons with qwen3:1.7b, phi4-mini and granite3.3:2b are in [MODEL_COMPARISON.md](MODEL_COMPARISON.md). In short: qwen3:4b was the only model that judged readiness correctly on every essay. qwen3:1.7b is 1.9× faster but generic, and it stays a light tier for grammar and proofreading. phi4-mini and granite3.3:2b were evaluated and not recommended. The eval also exposed validator gaps that any model could trigger: template questions, self-contradicting prompt analysis, invented settings in the verdict, leaked schema text, and meaning-changing corrections. All of them are now caught and covered by tests.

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

## Test results (2026-12-23)

| Suite | Result | Notes |
|---|---|---|
| Backend, fast, SQLite | **441 passed, 1 skipped** | The skipped test needs PostgreSQL |
| Backend, fast, PostgreSQL 16 laid out like Supabase | **442 passed** | Run in parallel with the other |
| Live site: three full reviews at the same moment, twice | **8.6, 11.3, 11.7 s** and **9.1, 9.6, 12.0 s** | Fictional essays; all six read by eye |
| Live site: a student's review in a real browser at phone size, from sign-in and pasting the draft to the finished report | pass | First note after 1.1 s (a rule found it), report after 8.6 s, no page errors, 2026-12-22. All test accounts were deleted through the app afterwards, and nothing of theirs was left in the database |
| Whole app against a stand-in for Cloudflare | pass | With and without streaming; the whole library indexed in 10 s with about 7% of a day's allowance; a review with library passages read about 7,700 tokens, which is about 100 to 140 of the 10,000 daily units |
| Backend, slow, a real local model and an essay that tries to give it orders | **1 passed** | 3 minutes, qwen3:1.7b |
| Every button of every page pressed by a script, at laptop and phone size, on a copy with data | **522 presses, none without an effect**; no link leads nowhere | 2026-12-23. It was written after the tab "Analysis" of a report turned out to lead nowhere; its part had moved into "Scores". That tab is gone, and `e2e/example.spec.ts` now checks that every tab has its part |
| Backend, SQLite and PostgreSQL 16 | **530 passed, 1 skipped** and **531 passed** | 2026-12-23. The skipped test needs PostgreSQL |
| Playwright `flow.spec.ts` (desktop) and `place.spec.ts` (desktop + Pixel 7), fresh database via `./start.sh` | **14 passed** (5.8 min) | 2026-12-23, version `fc735e2`, with real local models. New: `place.spec.ts`, the top of a new page and the way back. The shorter ones (`revise`, `mobile`, `guide`, `lesson`, `example`) passed on both sizes the same evening; `lesson` had failed there now and then, because a button could stand half under the bar with the steps while the check ran, and passed nine times out of nine once the check looked from the top of the page |
| Playwright `flow.spec.ts` (desktop, the long walk through everything), fresh database via `./start.sh` | **12 passed** (8.8 min) | 2026-12-23, version `efd8b0a`, with real local models. New: from the shelf to the credits and back, and the credits for screen readers. A run before it stopped at the first upload, because the machine needed more than two minutes to load the local model from a cold disk |
| Playwright E2E (desktop + Pixel 7), fresh database via `./start.sh` | **every test passed, but not in one run** | 2026-12-23, versions `3b54910` to `bcf75df`. In the full run two tests failed because they still expected the old way into a new essay and an old field name, so seven after them didn't run. With both corrected, the main path ran again on a fresh server, a whole review by a local model included. It found that a missing lesson got the wrong error page; that is fixed and was checked again |
| Live site as a temporary student: all 38 lessons with their exercise and reading, a real review by the hosted model, Stats | pass | 2026-12-23, version `38d6b4e`. First note after 3 s, whole review after 19 s, near the end of the free allowance; six quotes, all in the essay. The account was deleted through the app |
| Playwright E2E (desktop + Pixel 7), fresh database via `./start.sh` | **26 passed, 2 skipped** (5.5 min) | 2026-12-23, version `b56ff5d`. The two skipped ones are for phones and ran in the phone half. Two runs before it had found a list that closed by itself while the page was still scrolling, and a logo outside of every region for screen readers |
| Live site: the owner's own steps of that morning, played by a new tester on a phone-sized screen: invitation, account, three steps, new essay, a tap on a word, a list | pass | 2026-12-23, version `b56ff5d`. No list of the browser's, every page change moved, the tap selected nothing and was answered. The test account was deleted through the settings page |
| Playwright E2E (desktop + Pixel 7), fresh database via `./start.sh` | **24 passed** | 2026-12-23, version `94bc2ac`. An earlier run had found the phone bug in "Show in essay". Real local models for the reading, one review and one question to the books. New since `b31acfb` (16 passed): asking the books, the example reviews, every page checked with axe-core, wrong addresses. The run on `f07f7f0` had found a button without a name. In the run on `efec28e` (22 passed, 13.0 min) the small model wrote up to its limit in the review's first try, which alone took 6.5 minutes. In five more tries it didn't happen again, so what it wrote is unknown; a model that repeats itself is now stopped after seconds. Before: 12 passed (13.4 min) on `7e97366`, the version that is online |
| Live site: the editor without a connection, signed out, on a phone and a computer at once, left in the middle of a word, and with everything deleted | **12 of 12** | 2026-12-22, version `7e97366`, with the real database. The test account was deleted through the app, and nothing of it was left |
| Live site: sign-in, the owner's link, the front page, a cut-off password link and a wrong address, with and without 3D graphics | pass | 2026-12-22, version `7e97366`, at phone size; no page errors, nothing wider than the screen |
| Printing a report | pass | Found and fixed on 2026-12-22: notes not yet scrolled into view were blank on paper and the text was pale. Checked on a computer-size and a phone-size window; the E2E review test now checks it too |

## Test results (2026-12-21)

Phase 3, on the final code:

| Suite | Result | Notes |
|---|---|---|
| Backend, fast, SQLite | **120 passed, 1 skipped** | The skipped test needs PostgreSQL |
| Backend, fast, PostgreSQL 16 | **121 passed** | Runs on the migrated schema |
| Backend, slow real-model test | **1 passed** | A real qwen3:1.7b review with a prompt-injection attempt |
| Playwright E2E (desktop + Pixel 7), fresh database via `./start.sh` | **9 passed** (7.4 min) | Includes sending files, a real reading, a real review, data isolation, app install and offline page |
| TypeScript, production build, static preview build | pass | |
| `deploy/install.sh`: fresh clone, re-run, update to a newer version | pass | On this machine, with a locally trusted certificate |
| `deploy/backup.sh` and restore onto another server | pass | |

From phase 2, not repeated because the review engine hasn't changed: the eval suites ([evals/README.md](evals/README.md), [MODEL_COMPARISON.md](MODEL_COMPARISON.md)).

Never tested: Safari, and the reference i7-1255U laptop.

## Next steps
1. Score the five-part version on all eight test essays, once a fresh day's allowance is there.
2. Let the AI finish reading the books (about three more nights from 24 December), and skim the lessons that come out.
3. Measure whether they help, with the eval suite's `--rag` option.
4. With a domain and a Google Play developer account, submit the Android app.

## Known limitations

- **Quality depends on the model.** At 4B parameters, the model sometimes writes clumsy rewrites, misses deliberate unconventional structure (it read a timetable-form essay as "a clear temporal sequence"), and catches only part of the grammar errors in a comprehensive review.
- **The eval scores are heuristics**, written by the same team that built the engine, on 8 fictional essays with one run each. They catch regressions; they do not prove expert-level feedback.
- **Speed on your own machine.** Without a graphics card a comprehensive review takes about two to three minutes on the default model (it was 8–9 on qwen3:4b). Running two reviews at once makes both much slower. None of this has been measured on the reference i7-1255U laptop, only on a 4-vCPU container.
- **The first look ("If someone only skims") is a word count, not a judgement.** It finds the writer's thinking by phrases such as "I wondered", and says so on the page.
- **The review queue is in-process.** Reviews interrupted by a restart are marked failed and not counted against quota, and it doesn't scale beyond one API process. (Reading supplied files does survive restarts.)
- **Lessons are checked for where they came from, not for whether they are wise.** A small model picks them, and some will be obvious or minor. Skim them.
- **Technique labels on accepted essays lean towards yes.** The model also found techniques in deliberately weak essays.
- **WebGL.** 3D scenes degrade gracefully without WebGL. Not tested on Safari.

## Not started

- Payments (out of scope for the free beta).
- Email delivery. (A forgotten password is replaced through a link the owner makes.)
- A durable multi-process job queue.
- Training any model. Annotation export tooling exists; nothing has been trained, and student essays are never used.
