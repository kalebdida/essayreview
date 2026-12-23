"""The 12 review modes. Each has dedicated instructions, focus dimensions, and a retrieval query.

about: what the student is told about it; the instructions are for the model.
in_parts: what to say instead of the instructions when a report is written in parts (schema.PARTS) and they describe the whole of it."""

DIMENSIONS = ["opening", "narrative", "specificity", "reflection", "authenticity", "character", "voice", "structure",
              "ending", "technical", "prompt_fulfillment", "institutional_fit", "concision"]

# Diagnostic score rubric. Scores describe the draft against a criterion; they are NOT admissions predictions.
SCORE_RUBRIC = {
    1: "Missing or working against the essay: the criterion is largely absent or actively undermines the draft.",
    2: "Underdeveloped: present in places but thin, generic, or inconsistent.",
    3: "Functional: does its job adequately; clear room for targeted improvement.",
    4: "Strong: deliberate and effective, with only minor revisions worth considering.",
    5: "Exceptional for this draft: distinctive and fully realised; revising it risks making it worse.",
}

MODES = {
    "comprehensive": {
        "label": "Comprehensive Review", "dims": ["opening", "structure", "specificity", "reflection", "voice", "ending"],
        "about": "The whole essay: what holds it back, what works, and the sentences worth changing. Start here.",
        "instructions": "Give a complete editorial review covering every listed dimension. Balance big-picture issues with a few precise line-level comments. Prioritise the few changes that would matter most and name what must be protected.",
        "in_parts": "Look at the whole draft: its opening, structure, specificity, reflection, voice and ending.",
        "query": "personal essay opening narrative specificity reflection voice structure ending revision",
        "scores": True, "line_comments": (1, 4), "corrections": (0, 6),
    },
    "line_by_line": {
        "label": "Line-by-Line Review", "dims": ["specificity", "voice", "technical", "concision"],
        "about": "Sentence by sentence, from the first one to the last.",
        "instructions": "Comment on exact sentences and passages in reading order. Every comment must quote the passage it is about. Aim for 6–10 comments spread across the whole essay, not just the opening. Offer a revision only when it clearly helps and keep the student's voice.",
        "in_parts": "Read every sentence, from the first paragraph to the last, not only the opening.",
        "query": "sentence level revision specificity word choice clarity",
        "scores": False, "line_comments": (6, 10), "corrections": (0, 6),
    },
    "grammar": {
        "label": "Grammar Review", "dims": ["technical"],
        "about": "Only real errors in grammar, spelling and punctuation.",
        "instructions": "Identify genuine grammar, punctuation, syntax, and spelling errors only. Do not rewrite for style. Each correction must quote the exact erroneous text and give the minimal corrected version. If a construction is a defensible stylistic choice (e.g. a deliberate fragment), say so rather than 'correcting' it.",
        "query": "grammar punctuation comma splice agreement syntax usage",
        "scores": False, "line_comments": (0, 4), "corrections": (0, 20),
    },
    "structural": {
        "label": "Structural Review", "dims": ["structure", "narrative", "opening", "ending"],
        "about": "The order of your paragraphs, what each one does, and where the essay drags.",
        "instructions": "Evaluate organisation: paragraph order and purpose, transitions, coherence, balance between narration and reflection, redundancy, pacing. Describe what each paragraph does. Recommend reordering, cutting, or merging only with a clear rationale.",
        "query": "essay structure paragraph organization transitions pacing coherence",
        "scores": True, "line_comments": (2, 6), "corrections": (0, 0),
    },
    "narrative": {
        "label": "Narrative Review", "dims": ["narrative", "specificity", "reflection", "character"],
        "about": "How you tell it: scenes, details, and whether something changes.",
        "instructions": "Evaluate storytelling: scene vs summary, progression, tension or change, concrete detail, and whether events connect to meaning. Note background that does not earn its place.",
        "query": "storytelling narrative scene detail progression show don't tell",
        "scores": True, "line_comments": (3, 7), "corrections": (0, 0),
    },
    "authenticity": {
        "label": "Authenticity Review", "dims": ["authenticity", "voice", "character"],
        "about": "Whether it sounds like you, or like anyone.",
        "instructions": "Evaluate voice and believability: generic or borrowed language, clichés, inflated vocabulary, disproportionate emotion, manufactured vulnerability, and passages written for an imagined admissions officer rather than from genuine perspective. Identify where the writer sounds most like themself and protect those passages.",
        "query": "authentic voice cliches generic language sincerity",
        "scores": True, "line_comments": (3, 6), "corrections": (0, 0),
    },
    "reflection": {
        "label": "Reflection Review", "dims": ["reflection", "character", "ending"],
        "about": "Whether your own thinking shows, and goes further than what happened.",
        "instructions": "Evaluate depth of reflection: does the writer explore significance, or report events? Is insight earned by what precedes it, specific rather than a general moral? Point to where reflection could deepen and pose questions the writer could answer in their own words—do not write the reflection for them.",
        "query": "reflection insight significance meaning personal growth",
        "scores": True, "line_comments": (2, 6), "corrections": (0, 0),
    },
    "prompt_compliance": {
        "label": "Prompt Compliance Review", "dims": ["prompt_fulfillment", "institutional_fit", "specificity"],
        "about": "Whether your draft answers everything the prompt asks for.",
        "instructions": "First decompose the prompt into its central question and every explicit and implicit requirement. Then assess, requirement by requirement, whether the draft addresses it, quoting evidence. State what an incomplete answer would miss.",
        "query": "answering the prompt supplemental essay requirements why this college why major",
        "scores": True, "line_comments": (2, 6), "corrections": (0, 0), "needs_prompt": True,
    },
    "reader_simulation": {
        "label": "Admissions Reader Simulation", "dims": ["character", "authenticity", "specificity", "reflection", "opening", "ending"],
        "about": "What a reader in a hurry would notice and remember. A simulation, not a real admissions officer.",
        "instructions": "Read as a hypothetical, attentive, time-pressed application reader would. Report what impression forms after the first paragraph, where attention drifts, what the reader learns about the writer, what questions remain, and what is memorable. You are a simulation; do not claim to represent any real admissions office or predict outcomes.",
        "query": "what readers look for personal statement impression memorable",
        "scores": False, "line_comments": (3, 6), "corrections": (0, 0),
    },
    "proofread": {
        "label": "Final Proofread", "dims": ["technical", "concision"],
        "about": "The last check before you send it: typos, commas, and sentences a reader stumbles over.",
        "instructions": "Pre-submission check: typos, punctuation, capitalisation, consistency (tense, spelling variant, number style), word-limit compliance, and any sentence a reader might stumble on. Be exhaustive about errors and silent about style.",
        "query": "proofreading checklist punctuation consistency",
        "scores": False, "line_comments": (0, 4), "corrections": (0, 25),
    },
    "conciseness": {
        "label": "Conciseness Review", "dims": ["concision", "structure"],
        "about": "Words you can cut without losing anything.",
        "instructions": "Find redundancy, throat-clearing, filler, stacked modifiers, and sentences that repeat earlier ideas. For each, quote the passage and offer a tighter version that preserves meaning and voice. Estimate total words that could be saved.",
        "query": "concision cutting words redundancy wordiness",
        "scores": False, "line_comments": (4, 8), "corrections": (0, 0),
    },
    "opening_ending": {
        "label": "Opening and Ending Review", "dims": ["opening", "ending"],
        "about": "Your first lines, your last lines, and how they belong together.",
        "instructions": "Evaluate only the introduction and conclusion and how they relate. Opening: curiosity, distinctiveness, direction, and whether the essay fulfils expectations it creates; not every essay needs a dramatic hook. Ending: earned closure, predictability, repetition, moralising, final impression.",
        "query": "essay opening hook first sentence conclusion ending",
        "scores": True, "line_comments": (2, 5), "corrections": (0, 0),
    },
}

# Words that find the lessons for each kind of essay (knowledge/retrieve.py).
ESSAY_TOPICS = {
    "why_college": "why this college institutional fit programs contribute campus",
    "why_major": "why this major field question curiosity developed",
    "community": "community belong role contribution group",
    "diversity": "identity background difference perspective disagreement community",
    "activity": "activity club role organization what you did",
    "intellectual": "intellectual curiosity question idea pursued field",
    "short_answer": "short answer few words direct",
    "scholarship": "scholarship criteria evidence goals achievements",
    "personal_statement": "personal statement story perspective values topic",
}

CATEGORY_GUIDANCE = {
    "why_college": "WHY THIS COLLEGE: this essay is about the student, not the college. For each college detail ask whether it is tied to something the student has done, wondered or plans; if not, say which detail is loose. If a sentence would be just as true of another college (reputation, class size, beautiful campus, diverse community), name that sentence. Look for what the student would contribute as well as gain. Any institutional detail not in the draft or the research notes goes under needs_verification; never add facts about the institution yourself.",
    "why_major": "WHY THIS MAJOR: look for how a question grew: what first puzzled the student, what they did about it without being told to, and what they still want to find out. Point out sentences that define the field, rely on a childhood origin, or claim interest with nothing done to show it.",
    "community": "COMMUNITY: look for what the student did there, not what the group is. Is there a moment of friction or change, an effect on others and on the student, and something they would carry into a new community? Small, unexpected communities are as good as large ones.",
    "short_answer": "SHORT ANSWER: the first words should already answer. Prioritise precision, one distinctive detail, and cutting any set-up or restated question.",
    "diversity": "DIVERSITY/IDENTITY: look for the particular perspective and the lived detail behind it, not the label. In an essay about disagreement, look for how the student listened and what shifted in their own thinking, not who won. Never pressure the student to disclose more than they choose.",
    "activity": "EXTRACURRICULAR: look for the student's own decisions and work, the problem they met, and what changed because of them. Point out sentences that explain the organisation or repeat titles and awards already listed elsewhere in an application.",
    "intellectual": "INTELLECTUAL CURIOSITY: examine the specificity of the idea, how the student pursued it, and the quality of thinking shown.",
    "scholarship": "SCHOLARSHIP: examine alignment with the scholarship's stated criteria, concrete evidence, and goals.",
    "personal_statement": "PERSONAL STATEMENT: the subject need not be unusual; judge how this student sees it. Scenes should let the reader watch, and the student's own thinking should say why they matter, spread through the essay and not only in the last paragraph. A single story and a set of linked moments are both good shapes. Do not force leadership, resilience or hardship; quiet, thoughtful essays can be excellent.",
}
