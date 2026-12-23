# Supplying books, articles and accepted essays

You send files. MARGIN opens them, reads them and starts using what it learns. There are no forms to fill in.

## Send files (`/admin/supply`)
Sign in as the owner and open **Admin → Send files**. Drop files on one of the two panels, or choose them:

**Books and articles.** PDF, EPUB, Word (`.docx`), saved web pages, plain text, Markdown, photos of pages (`.png`, `.jpg`), or a ZIP of up to 300 files. Up to 100 MB each. For each file, MARGIN:
1. finds the title and author in the file itself, and leaves the author blank if it can't tell;
2. pulls out the text, using text recognition for scanned pages;
3. makes it searchable, usually within a minute or two;
4. reads it from start to end and writes down what it teaches, and how to do it, as **lessons** (Principle Cards).

The book's spine on **Your shelf** fills with colour as it is read. Choose it to see how many lessons came out, or to have it read again: the lessons it has given so far stay in use until the new ones are complete. A lesson that a student has saved is kept.

Students find the lessons in the **Library**, sorted by part of the essay, with a search. Tapping a book on the shelf shows only what that book teaches.

**Accepted essays.** One per file, or many in one file under headings such as "Essay 1". MARGIN splits them, drops commentary such as "Why this essay works", removes name labels, emails and phone numbers, and notes which of ten writing techniques each one uses. When at least three of your accepted essays use the same technique, it becomes a lesson that states the real count, such as "Seen in 7 of 12 accepted essays supplied to MARGIN".

**Accepted essays stay private** unless you tick *Each writer has agreed that students may read their essay here*. Tick it only if that is true. Private essays can't be published later by accident, and no sentence, topic or detail from them reaches a student's review. A name in the middle of an essay's text is not removed, which matters if you publish it.

Kindle files (`.mobi`, `.azw3`), old Word files (`.doc`) and a few others can't be opened; the page says what to save them as. Copy-protected and password-protected files can't be read either.

## How long it takes
These times are for a server without a graphics card. With a hosted model ([DEPLOYMENT.md](DEPLOYMENT.md)) reading doesn't have to wait for students, and it pauses while half of what may be used in 24 hours, or in the month, is used. On a free host that sleeps, a [timer](DEPLOYMENT.md#reading-at-night) can wake the site for it.

A book is searchable within minutes. Reading it to the end is slow on a CPU server: about a minute for every 1,300 words, so **a 300-page book takes roughly 1 to 1.5 hours**, and an accepted essay about a minute. It happens in the background, stops whenever a student is waiting for a review, and continues after a restart.

## What stops a bad lesson
The model proposes lessons, and fixed rules decide. A lesson is thrown away if the sentence it claims to come from isn't in the book, if it copies the book's wording (students get the idea in new words, never the author's sentences), if it says something the passage doesn't, if it is about another part of the application (recommendation letters, test scores), or if it repeats a lesson you already have. Spelling, punctuation and word-usage rules are never turned into lessons, because MARGIN checks those itself and older books are out of date on them. Lessons that mention a name or a number (other than the counts of an exercise, as in "list ten things"), or that make promises about admission, are **held back** as drafts for you to look at.

These rules check where a lesson came from. They can't judge whether it is good advice. Skim **Admin → Principles** after each book, and archive anything you disagree with; the supporting passage is shown beside each lesson.

Technique labels on accepted essays are the model's opinion, and it leans towards saying yes: in our test it also found techniques in deliberately weak essays. Read "seen in 7 of 12" as a rough count of common habits, not as proof of what gets people admitted.

To review every lesson before it is used, turn off **Use new principles at once** in Admin → Site settings. New lessons then wait as drafts.

## Rights
Everything you send starts as *Reference only*: it informs reviews, and its text is never shown to students. If you own the text or it is openly licensed, open the book, choose **Rights and details** and change that, and students may then see short excerpts.

| Rights | Effect |
|---|---|
| Public domain / Openly licensed / Permission granted / Owner-created | Used in reviews; excerpts can be shown to students |
| Reference only (default) | Used in reviews; excerpts are hidden from students |
| Private research | Admin only; never used for students |

Buying a book doesn't by itself give permission to use it in a product. Your files are stored in the database on your server, never in the public code repository.

**Credits.** Library → Credits names every shared book with its author and copyright line. MARGIN takes the line the book prints itself. If that is missing or wrong, type it under **Rights and details → Copyright line**. Sources only you can see aren't listed.

**Naming an owner is polite, but it isn't permission.** For a private test with a few people the rules above keep the risk small. Before MARGIN is public or in an app store:

1. Ask the publisher or author of each book for permission, and keep the answer. Set the book to *Permission granted* only if they also allow excerpts to be shown.
2. Remove what you have no permission for, or replace it with something openly licensed. Removing a book removes its lessons too.
3. Use files you bought or were given by their owner, never copies from a download site.
4. Set `MARGIN_CONTACT_EMAIL`, so that an owner can reach you. The address then stands on the privacy page and under Credits.

This isn't legal advice; the rules differ from country to country.

## Taking it to another server
**Save everything** at the bottom of the page gives you one private file with your originals and every lesson. Drop it into the same page on another server and it is all there, already read. See [Deployment](DEPLOYMENT.md#moving-what-margin-has-learned).

## Removing something
Choose the book on the shelf and press **Remove**. That deletes the file, its passages and every lesson read from it.

## Details, for when you want them

**Inspecting a source** (Admin → Knowledge base): headings, every passage with its page, what couldn't be read, and buttons to read it again or process it again. A source with missing text is marked **partial**, never silently "ready". You can also add one file with your own title, categories and notes, or a single web page by address. Web pages are fetched one at a time, following robots.txt; login and paywall pages are refused.

**Principle Cards** (Admin → Principles): name, common problem, guidance, examples, source, page and a confidence class. You can write your own. Twelve original starter cards are included.

**Example essays** (Admin → Example essays): select text to mark it effective, ineffective or as a note. Accepted essays arrive with notes already made from the study. Only essays with permission can be published.

**Writing Academy** (Admin → Academy content): change every part of a lesson, with a look at how students see it, hide one, write your own, or go back to MARGIN's version. A lesson you have changed is never overwritten by an update.

## How retrieval uses your content
For each review, MARGIN builds a focused query from the review mode, the essay category and the essay's opening. It retrieves the top four passages with combined meaning and keyword search, plus up to four approved Principle Cards, and passes only those to the model, labelled `S1…` (sources) and `C…` (Principle Cards, so they can't be confused with the `[P#]` paragraph labels). The model may cite them only by id, and invalid ids are stripped. The whole knowledge base is never sent.

## Before and after adding resources: measure it
Adding resources should make reviews better, but it is still worth checking. The evaluation suite can run with and without retrieval on the same eight fictional essays:

```bash
cd backend
python -m eval.run_eval --model gemma4:e4b-it-qat --label no-kb                # baseline: no retrieval
python -m eval.run_eval --model gemma4:e4b-it-qat --rag --label with-kb        # retrieves from backend/data/margin.db
python -m eval.report data/evals/*-no-kb.json data/evals/*-with-kb.json
```

Each run stores which sources were retrieved for every essay, so you can see whether the right material was found. A full run takes about an hour on a 4-core CPU.

**What to expect.** Measured on 2026-12-21 with one small two-section guide plus the 12 seeded Principle Cards: retrieval took 0.2–0.6 s, added about 250 prompt tokens per review (2 excerpts and 4 cards), and the recommendations cited them (`S2`, `C8`). A full library with longer excerpts will add more; we expect up to roughly 1,000–1,500 tokens, which is about 5–15 s of extra prompt reading on CPU. Generation still dominates, so a review should take seconds, not minutes, longer. Measure your own library with the `--rag` run below (see [PERFORMANCE.md](PERFORMANCE.md)).

**What helps most.** Short, well-sectioned guidance with clear headings (one idea per section) retrieves better than long narrative chapters. Principle Cards steer reviews most reliably, because they're short and structured.
