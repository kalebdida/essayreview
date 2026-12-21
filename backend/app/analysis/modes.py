"""The 12 review modes. Each has dedicated instructions, focus dimensions, and a retrieval query."""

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
        "label": "Comprehensive Review", "dims": ["opening", "narrative", "specificity", "reflection", "authenticity", "character", "voice", "structure", "ending", "technical"],
        "instructions": "Give a complete editorial review covering every listed dimension. Balance big-picture issues with a few precise line-level comments. Prioritise the few changes that would matter most and name what must be protected.",
        "query": "personal essay opening narrative specificity reflection voice structure ending revision",
        "scores": True, "line_comments": (3, 6), "corrections": (0, 6),
    },
    "line_by_line": {
        "label": "Line-by-Line Review", "dims": ["specificity", "voice", "technical", "concision"],
        "instructions": "Comment on exact sentences and passages in reading order. Every comment must quote the passage it is about. Aim for 6–10 comments spread across the whole essay, not just the opening. Offer a revision only when it clearly helps and keep the student's voice.",
        "query": "sentence level revision specificity word choice clarity",
        "scores": False, "line_comments": (6, 10), "corrections": (0, 6),
    },
    "grammar": {
        "label": "Grammar Review", "dims": ["technical"],
        "instructions": "Identify genuine grammar, punctuation, syntax, and spelling errors only. Do not rewrite for style. Each correction must quote the exact erroneous text and give the minimal corrected version. If a construction is a defensible stylistic choice (e.g. a deliberate fragment), say so rather than 'correcting' it.",
        "query": "grammar punctuation comma splice agreement syntax usage",
        "scores": False, "line_comments": (0, 4), "corrections": (0, 20),
    },
    "structural": {
        "label": "Structural Review", "dims": ["structure", "narrative", "opening", "ending"],
        "instructions": "Evaluate organisation: paragraph order and purpose, transitions, coherence, balance between narration and reflection, redundancy, pacing. Describe what each paragraph does. Recommend reordering, cutting, or merging only with a clear rationale.",
        "query": "essay structure paragraph organization transitions pacing coherence",
        "scores": True, "line_comments": (2, 6), "corrections": (0, 0),
    },
    "narrative": {
        "label": "Narrative Review", "dims": ["narrative", "specificity", "reflection", "character"],
        "instructions": "Evaluate storytelling: scene vs summary, progression, tension or change, concrete detail, and whether events connect to meaning. Note background that does not earn its place.",
        "query": "storytelling narrative scene detail progression show don't tell",
        "scores": True, "line_comments": (3, 7), "corrections": (0, 0),
    },
    "authenticity": {
        "label": "Authenticity Review", "dims": ["authenticity", "voice", "character"],
        "instructions": "Evaluate voice and believability: generic or borrowed language, clichés, inflated vocabulary, disproportionate emotion, manufactured vulnerability, and passages written for an imagined admissions officer rather than from genuine perspective. Identify where the writer sounds most like themself and protect those passages.",
        "query": "authentic voice cliches generic language sincerity",
        "scores": True, "line_comments": (3, 6), "corrections": (0, 0),
    },
    "reflection": {
        "label": "Reflection Review", "dims": ["reflection", "character", "ending"],
        "instructions": "Evaluate depth of reflection: does the writer explore significance, or report events? Is insight earned by what precedes it, specific rather than a general moral? Point to where reflection could deepen and pose questions the writer could answer in their own words—do not write the reflection for them.",
        "query": "reflection insight significance meaning personal growth",
        "scores": True, "line_comments": (2, 6), "corrections": (0, 0),
    },
    "prompt_compliance": {
        "label": "Prompt Compliance Review", "dims": ["prompt_fulfillment", "institutional_fit", "specificity"],
        "instructions": "First decompose the prompt into its central question and every explicit and implicit requirement. Then assess, requirement by requirement, whether the draft addresses it, quoting evidence. State what an incomplete answer would miss.",
        "query": "answering the prompt supplemental essay requirements why this college why major",
        "scores": True, "line_comments": (2, 6), "corrections": (0, 0), "needs_prompt": True,
    },
    "reader_simulation": {
        "label": "Admissions Reader Simulation", "dims": ["character", "authenticity", "specificity", "reflection", "opening", "ending"],
        "instructions": "Read as a hypothetical, attentive, time-pressed application reader would. Report what impression forms after the first paragraph, where attention drifts, what the reader learns about the writer, what questions remain, and what is memorable. You are a simulation; do not claim to represent any real admissions office or predict outcomes.",
        "query": "what readers look for personal statement impression memorable",
        "scores": False, "line_comments": (3, 6), "corrections": (0, 0),
    },
    "proofread": {
        "label": "Final Proofread", "dims": ["technical", "concision"],
        "instructions": "Pre-submission check: typos, punctuation, capitalisation, consistency (tense, spelling variant, number style), word-limit compliance, and any sentence a reader might stumble on. Be exhaustive about errors and silent about style.",
        "query": "proofreading checklist punctuation consistency",
        "scores": False, "line_comments": (0, 4), "corrections": (0, 25),
    },
    "conciseness": {
        "label": "Conciseness Review", "dims": ["concision", "structure"],
        "instructions": "Find redundancy, throat-clearing, filler, stacked modifiers, and sentences that repeat earlier ideas. For each, quote the passage and offer a tighter version that preserves meaning and voice. Estimate total words that could be saved.",
        "query": "concision cutting words redundancy wordiness",
        "scores": False, "line_comments": (4, 8), "corrections": (0, 0),
    },
    "opening_ending": {
        "label": "Opening and Ending Review", "dims": ["opening", "ending"],
        "instructions": "Evaluate only the introduction and conclusion and how they relate. Opening: curiosity, distinctiveness, direction, and whether the essay fulfils expectations it creates; not every essay needs a dramatic hook. Ending: earned closure, predictability, repetition, moralising, final impression.",
        "query": "essay opening hook first sentence conclusion ending",
        "scores": True, "line_comments": (2, 5), "corrections": (0, 0),
    },
}

CATEGORY_GUIDANCE = {
    "why_college": "WHY THIS COLLEGE: examine institutional specificity, evidence of genuine knowledge, academic fit, relevant opportunities, connection to the student's interests, research quality, personal connection, and contribution. Any institutional detail not present in the student's draft or verified research notes must be listed under needs_verification; never add facts about the institution yourself.",
    "why_major": "WHY THIS MAJOR: examine genuine intellectual curiosity, how the interest developed, relevant experiences, academic engagement, specificity, and future intellectual direction.",
    "community": "COMMUNITY: examine participation, perspective, contribution, mutual influence, and understanding of what community means here.",
    "short_answer": "SHORT ANSWER: prioritise prompt compliance, precision, distinctiveness, and effective use of very limited words.",
    "diversity": "DIVERSITY/IDENTITY: examine perspective, specificity of experience, and contribution; never pressure the student to disclose more than they choose.",
    "activity": "EXTRACURRICULAR: examine specific actions, the student's role, what changed, and what the activity reveals—not a résumé restatement.",
    "intellectual": "INTELLECTUAL CURIOSITY: examine the specificity of the idea, how the student pursued it, and the quality of thinking shown.",
    "scholarship": "SCHOLARSHIP: examine alignment with the scholarship's stated criteria, concrete evidence, and goals.",
    "personal_statement": "PERSONAL STATEMENT: do not force leadership, resilience, or hardship narratives; quiet, thoughtful essays can be excellent.",
}
