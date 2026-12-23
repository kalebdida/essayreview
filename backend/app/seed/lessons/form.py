"""How a lesson is written down. All texts and examples are MARGIN's own; the people and moments in them are made up."""
from zlib import crc32

YALE = ("Yale: Essays", "https://admissions.yale.edu/essays", "How an admissions office looks at essays: the way you see your topic counts for more than the topic.")
WORKED = ("Johns Hopkins: Essays That Worked", "https://apply.jhu.edu/college-planning-guide/essays-that-worked/", "Real personal statements, picked by the people who read them. Look at how they’re made. Don’t borrow from them.")
CONN = ("Connecticut College: Essays that Worked", "https://www.conncoll.edu/admission/apply/essays-that-worked/", "Essays by admitted students, each with a note by an admissions counselor on why it worked.")
UC = ("University of California: Personal insight questions", "https://admission.universityofcalifornia.edu/how-to-apply/applying-as-a-first-year/personal-insight-questions.html", "All eight questions, with the things the readers want you to think about for each.")
RICE = ("Rice: Four Tips for Writing Your Supplemental Essays", "https://admission.rice.edu/blog/in-the-know/writing-supplemental-essays", "Why specific experiences beat general praise, and how a supplement completes the rest of an application.")
MIT_PLAN = ("MIT: A Protocol for MIT Admissions Essays", "https://mitadmissions.org/blogs/entry/a-protocol-for-mit-admissions-essays/", "A graduate’s plan for revising in rounds, with a break of a week or two between them and one reader you trust.")
MIT_VOICE = ("MIT: Advice On The Essay", "https://mitadmissions.org/blogs/entry/advice_on_the_essay/", "An older post by an admissions officer. They look for your own voice, and they notice when several people have edited it away.")
TUFTS = ("Tufts: A Short Guide to the Supplemental Questions", "https://admissions.tufts.edu/blogs/inside-admissions/post/a-short-guide-to-the-tufts-supplemental-questions/", "What goes wrong in “Why us?” essays, told by people who read them.")
FLOW = ("UNC Writing Center: Flow", "https://writingcenter.unc.edu/tips-and-tools/flow/", "Why some texts can be read without stopping, and how sentences hold on to each other.")
AID = ("Federal Student Aid: Finding and Applying for Scholarships", "https://studentaid.gov/understand-aid/types/scholarships", "Where to look for scholarships in the United States, and how to tell that an offer is real.")
FTC = ("FTC: How To Avoid Scholarship and Financial Aid Scams", "https://consumer.ftc.gov/articles/how-avoid-scholarship-and-financial-aid-scams", "The warning signs. You never have to pay to apply.")


def UNC(page, name, what):
    return (f"UNC Writing Center: {name}", f"https://writingcenter.unc.edu/tips-and-tools/{page}/", what)


def Try(title, minutes, ask, steps, start, job, look):
    """The prompt that is answered on the page. `start`: words to begin with; `job`: what the piece has to do, for the AI; `look`: what the student checks themselves."""
    return dict(title=title, minutes=minutes, ask=ask, steps=steps, start=start, job=job, look=look)


def Quiz(q, options, answer, explanation):
    """The right answer gets a place that nobody can guess, unless an option such as "None of them" has to stay last."""
    at = answer if any(o.startswith("None of") for o in options) else crc32((explanation + q).encode()) % len(options)
    options = [*options]
    options[answer], options[at] = options[at], options[answer]
    return dict(q=q, options=options, answer=at, explanation=explanation)


def L(slug, title, summary, body, examples, mistakes, practice, quiz, more=(), read=(), cards=(), words=""):
    """`mistakes`: what goes wrong, and what to do about it. `more`: small exercises. `read`: official pages. `cards` and `words`: which principles of the library belong here."""
    return dict(slug=slug, title=title, summary=summary, body_md=body.strip(), examples=[dict(weak=w, strong=s, note=n) for w, s, n in examples],
                mistakes=[dict(what=a, instead=b) for a, b in mistakes], practice=practice | dict(cards=list(cards), words=words), exercises=list(more),
                quiz=[Quiz(*q) for q in quiz], reading=[dict(title=t, url=u, note=n) for t, u, n in read])
