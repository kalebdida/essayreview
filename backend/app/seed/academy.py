"""Original Writing Academy content by the MARGIN editorial team. No third-party quotations.
Suggested reading lists are intentionally empty: the owner adds verified sources through the admin UI."""


def M(slug, track, title, summary, body, examples=(), mistakes=(), exercises=(), quiz=()):
    return dict(slug=slug, track=track, title=title, summary=summary, body_md=body.strip(),
                examples=[dict(weak=w, strong=s, note=n) for w, s, n in examples], mistakes=list(mistakes), exercises=list(exercises),
                quiz=[dict(q=q, options=o, answer=a, explanation=e) for q, o, a, e in quiz], reading=[])


PS, SUP, TECH, REV = "Personal Statement", "Supplemental Essays", "Writing Techniques", "Revision"

MODULES = [
M("understanding-personal-statement", PS, "Understanding the personal statement",
  "What the personal statement is for, and what it isn't.",
  """
The personal statement is the one place in an application where a reader hears you think. Grades and activities show *what* you've done; the essay shows *how you see*.

It is not a résumé in paragraph form, a list of virtues, or a performance of hardship. It is a short piece of reflective writing about something that matters to you, written so a stranger understands why.

**What readers generally value**
- A recognisable person behind the words
- Concrete moments rather than claims
- Thinking that goes somewhere: a change, a question, a tension
- Clear, controlled prose (not ornate prose)

**What the essay cannot do** — guarantee an outcome. Essays are one factor among many, and no structure or topic is a formula.
""",
  examples=[("I am a hardworking, curious, and compassionate person.", "On Saturdays I fix the neighbours' bikes in exchange for whatever they're cooking.", "Claims vs. evidence: the second lets the reader infer the traits.")],
  mistakes=["Treating the essay as an activities list", "Writing what you think a reader wants rather than what you think", "Assuming a dramatic topic is required"],
  exercises=["Write three sentences that start 'Most people don't know that I…'. Which one could become 600 words?", "List five things you've changed your mind about."],
  quiz=[("Which is the personal statement's main job?", ["Summarise achievements", "Show how you think and what you value", "Prove you overcame hardship"], 1, "Achievements appear elsewhere; the essay is where your perspective is visible.")]),
M("finding-topics", PS, "Finding topics", "Generating and testing topic ideas.",
  """
Good topics are often small. A ritual, an object, a job, an argument, a habit, a question you can't stop asking. The size of the topic matters less than the depth of thinking you can bring to it.

**Test a topic with three questions**
1. Can I tell a specific moment from it, not just a summary?
2. Does it let me reflect — did something change in how I think or act?
3. Could only I write this version of it?

If a topic fails the third test (\"winning the big game\"), it might still work if your angle is genuinely yours.
""",
  mistakes=["Choosing the 'most impressive' experience by default", "Picking a topic with no change or tension", "Writing about someone else more than yourself"],
  exercises=["Brainstorm 20 topics in 10 minutes without judging. Star the three that make you want to keep talking.", "For one starred topic, write the single most specific moment you remember."],
  quiz=[("A topic is strongest when…", ["It's unusual", "Only you could write your version of it", "It involves a famous achievement"], 1, "Distinctiveness comes from your angle, not rarity.")]),
M("meaningful-experiences", PS, "Meaningful experiences", "Turning an experience into meaning without inflating it.",
  """
An experience becomes meaningful on the page when the reader sees what it did to you. That rarely requires a dramatic event. It requires noticing.

Ask: *What did I believe before? What happened that complicated it? What do I believe or do now?* The answer doesn't need to be a triumph; uncertainty honestly explored is often more compelling than a neat lesson.
""",
  mistakes=["Overstating impact ('it changed my life forever')", "Turning someone else's hardship into your lesson", "Ending with a moral the story didn't earn"],
  exercises=["Write a 'before / during / after' table for your experience in bullet points."]),
M("openings", PS, "Openings", "Starting with direction, not fireworks.",
  """
An opening has two jobs: make the reader want the next sentence, and point the essay somewhere. A quiet, precise first line often does both better than a dramatic one.

**Common opening strategies** — a concrete moment, a surprising observation, a question you genuinely had, a plain statement with an unexpected detail.

**Check:** Does the essay keep the promise the first line makes? A thrilling first line followed by a résumé paragraph is a broken promise.
""",
  examples=[("Webster's Dictionary defines courage as…", "The first time I corrected my father's English, he thanked me, and I felt worse.", "Definitions are generic; a specific moment with tension pulls the reader in.")],
  mistakes=["Dictionary definitions and famous quotations", "Shock openings the essay can't sustain", "Long background before anything happens"],
  exercises=["Write five different first sentences for your essay. Pick the one that most honestly points at what the essay is about."],
  quiz=[("An opening is weakest when it…", ["Is quiet but specific", "Promises something the essay doesn't deliver", "Starts mid-scene"], 1, "Unfulfilled promises damage trust.")]),
M("narrative-development", PS, "Narrative development", "Building movement through an essay.",
  """
Narrative development is the sense that the essay is *going somewhere*. Each paragraph should move the reader forward — in time, in understanding, or in tension.

Balance **scene** (moment-by-moment, sensory) with **summary** (compressing time). Use scene for the moments that matter; summarise the rest.
""",
  mistakes=["All summary, no scene", "Scenes that don't connect to the essay's meaning", "Chronology as the only organising principle"],
  exercises=["Highlight scene in one colour and summary in another. Is the scene spent on the most important moments?"]),
M("reflection", PS, "Reflection", "Exploring significance rather than reporting events.",
  """
Reflection is where you think on the page. It answers *so what?* — but specifically, in relation to the moments you've shown.

Strong reflection is often **specific and modest**: what you noticed, what you now do differently, what you still don't understand. Weak reflection is general and grand: \"I learned the importance of perseverance.\"
""",
  examples=[("This taught me never to give up.", "I still hate losing, but I've started asking for the scoresheet afterward.", "Concrete behavioural change shows growth without announcing it.")],
  mistakes=["Morals that could end any essay", "Reflection crammed into the last paragraph only", "Claiming complete transformation"],
  exercises=["After each paragraph, write one sentence beginning 'This matters because…'. Keep the ones that are specific."],
  quiz=[("Which reflection is strongest?", ["I learned to be a leader.", "I stopped finishing my teammates' sentences.", "This experience shaped who I am."], 1, "Specific behavioural change earns the insight.")]),
M("voice-authenticity", PS, "Voice and authenticity", "Sounding like yourself on purpose.",
  """
Voice is the texture of your thinking: what you notice, how you phrase it, what you find funny. Authenticity is believability — the reader trusts that this person wrote this.

Both erode when writers reach for vocabulary they wouldn't use, or emotion they don't feel. They grow when you write precisely about what you actually observed.

A useful test: read a paragraph aloud to someone who knows you. Would they recognise you?
""",
  mistakes=["Thesaurus substitutions", "Manufactured vulnerability", "Letting an editor (human or AI) rewrite your sentences wholesale"],
  exercises=["Record yourself telling the story aloud for two minutes. Transcribe it. Which phrases are more 'you' than your draft?"]),
M("structure", PS, "Structure", "Organising for meaning.",
  """
There is no single correct structure. Common shapes include chronological, **montage** (several moments linked by a theme), **circular** (ending returns to the opening image with new meaning), and **problem → exploration → shift**.

Choose the structure that best reveals the change or idea at the heart of the essay. Then check that every paragraph has a job.
""",
  mistakes=["Choosing a clever structure that obscures meaning", "Unequal proportions (half the essay is background)"],
  exercises=["Write a one-line job description for every paragraph. Reorder them on paper and see which order is clearest."]),
M("endings", PS, "Endings", "Closing without summarising.",
  """
Endings should feel inevitable but not predictable. Strong endings often land on an image, an action, or a forward-looking thought rooted in the essay's specifics.

Try deleting your final paragraph. If the essay still works — or works better — your real ending may be earlier.
""",
  mistakes=["'In conclusion…'", "Repeating the introduction", "Abrupt moralising"],
  exercises=["Write three alternative last sentences: one image, one action, one question."]),
M("revision-ps", PS, "Revising the personal statement", "A staged approach from big to small.",
  """
Revise in passes, from largest to smallest: **(1)** Is this the right story and the right angle? **(2)** Is the structure clear? **(3)** Does each paragraph earn its place? **(4)** Are the sentences specific and in your voice? **(5)** Proofread.

Fixing commas before deciding whether a paragraph should exist wastes effort. Keep every version — MARGIN saves them automatically so you can compare.
""",
  exercises=["Run a Structural Review in MARGIN before a Line-by-Line Review, and compare the priorities."]),

M("why-college", SUP, "Why this college?", "Specific, verified, personal.",
  """
A strong 'why us' essay connects **verified** institutional specifics to **your** history and plans. The test: could this paragraph be sent to another school by changing the name? If yes, it isn't specific enough.

Research from the institution's own pages (department sites, course catalogues, student organisations). Record what you found in MARGIN's research-notes field — the reviewer will treat those as the only institutional facts and flag anything else for verification.
""",
  mistakes=["Praising rankings, prestige, or weather", "Listing programs without saying what you'd do", "Facts copied without verifying they're current"],
  exercises=["For each specific you mention, write: what it is, where you verified it, and what you'd do with it."],
  quiz=[("Which sentence is most effective?", ["The university has world-class faculty.", "I want to join the undergraduate research program in soil microbiology I read about on the department site, because…", "The campus is beautiful."], 1, "Specific, verified, and connected to the student's plans.")]),
M("why-major", SUP, "Why this major?", "Showing intellectual curiosity and its development.",
  """
Show how your interest **developed**: what sparked it, how you pursued it, what questions you're pursuing now. Specific ideas, problems, or texts beat statements of passion.
""",
  mistakes=["'I have always been passionate about…'", "Career outcomes as the only motivation", "No evidence of engagement beyond class"],
  exercises=["Name one specific question in your field you'd like to answer. Write about how you came to it."]),
M("community", SUP, "Community essays", "Participation, contribution, mutual influence.",
  """
Community prompts ask what a community means to you, what you contribute, and how it shaped you. Define the community specifically; show your role in action; reflect on influence in both directions.
""",
  mistakes=["Describing the community without your place in it", "Generic 'diversity' praise"]),
M("diversity-identity", SUP, "Diversity and identity", "Perspective on your own terms.",
  """
These prompts invite perspective, not disclosure. You decide what to share. Focus on how an aspect of your identity or background shapes how you see, act, or contribute — with specific moments.
""",
  mistakes=["Feeling obliged to share trauma", "Writing about identity in the abstract only"]),
M("intellectual-curiosity", SUP, "Intellectual curiosity", "Showing a mind at work.",
  """
Show an idea you pursued beyond requirements: what you read, built, tested, argued about. The quality of your thinking — questions, doubts, revisions — matters more than the prestige of the topic.
""", exercises=["Write about the last time you went down a research 'rabbit hole'. Where did it end?"]),
M("extracurricular", SUP, "Extracurricular activities", "Beyond the résumé line.",
  """
Pick one activity and show a specific moment: what you did, what changed, what you learned about the work or yourself. Avoid restating titles and hours already listed in your application.
"""),
M("academic-interests", SUP, "Academic interests", "Connecting coursework to curiosity.",
  """
Describe a specific idea, problem, or text and how you engaged with it. Connect it, if the prompt asks, to what you want to study and why.
"""),
M("short-answers", SUP, "Short answers", "Precision under tight limits.",
  """
In 50–150 words, every phrase must work. Answer directly in the first sentence. Use one concrete detail rather than three general ones. Cut introductions entirely.
""",
  examples=[("I would like to take this opportunity to explain why I love reading, which has always been a passion of mine.", "I reread the last chapter of every library book before returning it.", "Direct and specific uses the limit well.")],
  quiz=[("In a 100-word answer, the first sentence should…", ["Restate the prompt", "Answer the question directly", "Give background"], 1, "Short answers can't afford warm-up.")]),
M("scholarship-essays", SUP, "Scholarship essays", "Aligning with stated criteria.",
  """
Read the scholarship's criteria closely and make sure your essay offers concrete evidence for each one. Be specific about goals and how support would help — without exaggeration.
"""),

M("show-dont-tell", TECH, "Show, don't tell", "When to dramatise and when to state.",
  """
'Showing' uses action, detail, and dialogue so the reader infers meaning; 'telling' states it. Both have a place: show the moments that matter, tell to move efficiently between them. Reflection is a form of telling — and it's essential.
""",
  examples=[("I was nervous.", "I read the first line of my speech four times before I realised I was holding it upside down.", "Detail lets the reader feel the nerves.")],
  quiz=[("Is 'telling' always wrong?", ["Yes", "No — it's useful for transitions and reflection"], 1, "Balance, not prohibition.")]),
M("specificity", TECH, "Specificity", "The detail that proves the claim.",
  """
Replace categories with instances: not 'food' but 'my aunt's burnt-edge injera'; not 'many hours' but 'every Thursday after chemistry'. Specificity creates credibility and voice simultaneously.
""", exercises=["Circle every abstract noun in a paragraph. Replace two with concrete instances."]),
M("imagery", TECH, "Imagery", "Using the senses with restraint.",
  """
One precise sensory detail beats a paragraph of adjectives. Choose images that carry meaning in the essay — the image should do work beyond decoration.
"""),
M("metaphors", TECH, "Metaphors", "Comparison that clarifies.",
  """
A good metaphor makes something clearer or more surprising. Avoid stacking metaphors, mixing them, or extending one across the whole essay unless it really holds.
""", mistakes=["Mixed metaphors", "Clichéd comparisons (journey, puzzle pieces, rollercoaster)"]),
M("sentence-variation", TECH, "Sentence variation", "Rhythm as emphasis.",
  """
Vary length and structure to control pace. Short sentences land. Longer sentences can carry the reader through complexity, gathering detail as they go. Watch for runs of identical openers.
""", exercises=["Count words per sentence in one paragraph. Rewrite to include at least one very short sentence where emphasis matters."]),
M("concision", TECH, "Concision", "Saying it once, clearly.",
  """
Cut throat-clearing, redundant pairs ('each and every'), intensifiers, and nominalisations ('make a decision' → 'decide'). Concision buys space for detail.
""", examples=[("Due to the fact that I was very tired, I made the decision to go home.", "Exhausted, I went home.", "Same meaning, a third of the words.")]),
M("transitions", TECH, "Transitions", "Logical bridges, not filler.",
  """
Transitions show how ideas relate: contrast, consequence, time, escalation. The best transitions often come from content (a repeated image, a question answered) rather than words like 'Furthermore'.
"""),
M("strong-verbs", TECH, "Strong verbs", "Letting verbs carry the action.",
  """
Replace 'was + adjective' and weak verb + adverb combinations with precise verbs: 'walked slowly' → 'shuffled'. Watch for overused passive voice where the actor matters.
"""),
M("pacing", TECH, "Pacing", "Spending words where they matter.",
  """
Slow down (scene, detail) at turning points; speed up (summary) through context. If a minor event takes as many words as the central moment, rebalance.
"""),
M("avoiding-cliches", TECH, "Avoiding clichés", "Replacing borrowed phrases with your own.",
  """
Clichés ('outside my comfort zone', 'changed my life') are borrowed language: they signal a feeling without conveying yours. MARGIN flags common ones automatically — but context decides whether they're a problem. Replace them with what actually happened.
"""),
M("dialogue", TECH, "Dialogue", "Short, purposeful speech.",
  """
Use dialogue sparingly, for lines that reveal character or turn a moment. Keep it short; punctuate correctly; avoid dialogue that only transmits information.
"""),
M("reflection-technique", TECH, "Writing reflection", "Sentence-level techniques for thinking on the page.",
  """
Techniques: contrast past and present understanding; name a specific change in behaviour; admit an unresolved question; connect the moment to a broader pattern you've noticed in your life.
"""),

M("finding-weak-passages", REV, "Finding weak passages", "Diagnosing before fixing.",
  """
Signs of a weak passage: you skim it when rereading; it could appear in anyone's essay; it explains what a previous scene already showed. Mark these first, then decide: cut, sharpen, or replace.
"""),
M("cutting-words", REV, "Cutting unnecessary words", "Getting under the limit without losing voice.",
  """
Cut in order: whole sentences that repeat ideas → throat-clearing → intensifiers → redundant modifiers. Use MARGIN's Conciseness Review for targeted suggestions; accept only those that keep your voice.
"""),
M("strengthening-paragraphs", REV, "Strengthening paragraphs", "One job per paragraph.",
  """
Each paragraph should have a clear purpose and a sentence that carries it. Move or remove sentences that belong to a different job.
"""),
M("improving-transitions", REV, "Improving transitions", "Making the logic visible.",
  """
Read the last sentence of each paragraph and the first of the next. Is the relationship clear? If not, add a bridge from content, or reorder.
"""),
M("revising-conclusions", REV, "Revising conclusions", "Finding the real ending.",
  """
Many drafts end one paragraph too late. Try ending at the strongest image or realisation and see if anything essential is lost.
"""),
M("preserving-voice", REV, "Preserving voice", "Revising without sanding yourself away.",
  """
Every suggestion — from a teacher, friend, or MARGIN — is optional. Before accepting a change, read the sentence aloud in both versions. If the new one sounds less like you, adapt it or reject it. MARGIN never applies a change without your click and keeps every version.
"""),
M("avoiding-artificial-writing", REV, "Avoiding artificial writing", "Why AI-generated prose hurts essays.",
  """
Generated prose tends toward the generic: balanced triplets, abstract nouns, tidy morals, vocabulary no student uses. Readers notice. Use tools to *find problems*, then fix them in your own words. MARGIN is built to critique, not ghostwrite.
""", quiz=[("The best use of AI feedback is…", ["Accept every rewrite", "Use it to find problems, then revise in your own words", "Ignore it entirely"], 1, "Your words, informed by feedback.")]),
]
