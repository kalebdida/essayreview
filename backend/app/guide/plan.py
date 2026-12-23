"""What the guide asks, for every kind of essay. Own questions and own, made-up sample answers by the MARGIN editorial team.

The way is the same for all of them: collect short answers, choose one, ask further, choose a shape, write it part by part, read it whole.
MARGIN never writes a sentence of the essay. Everything here works without the AI."""

STEPS = ["task", "collect", "choose", "dig", "shape", "write", "read"]


def Q(id, ask, hint, sample="", lead=True, fact=False):
    """One question. `lead`: its answer may become the subject. `fact`: the answer is something looked up about a college."""
    return {"id": id, "ask": ask, "hint": hint, "sample": sample, "lead": lead, "fact": fact}


def P(id, name, share, job, notes, ways, care, lesson, cards):
    """One part of an essay. `share`: of the words; `notes`: answers that belong here; `ways`: how it can begin; `cards`: kinds of principles from the library."""
    return {"id": id, "name": name, "share": share, "job": job, "notes": notes, "ways": ways, "care": care, "lesson": lesson, "cards": cards}


def S(id, name, line, draw, fits, parts):
    """A shape for the whole essay. `draw`: which picture shows it; `fits`: the answers and tests that speak for it."""
    assert sum(p["share"] for p in parts) == 100, id
    return {"id": id, "name": name, "line": line, "draw": draw, "fits": fits, "parts": parts}


# --- The tests that a subject goes through. `yes`/`no`: what MARGIN says to the answer. ---
TESTS = [
    {"id": "moment", "ask": "Is there one moment in it that a camera could film?", "yes": "Good. That moment is where a reader gets in.",
     "no": "Not yet. The next questions look for one."},
    {"id": "change", "ask": "Did something shift, in what you do or in how you see it?", "yes": "That is what the essay moves toward.",
     "no": "Then look for a doubt or an open question. An essay needs movement, not a happy ending."},
    {"id": "only", "ask": "Would it stop being true with a classmate’s name at the top?", "yes": "Then it’s yours.",
     "no": "Then the subject is shared, and the detail has to be yours. Answer the next questions as exactly as you can."},
    {"id": "new", "ask": "Does it show a side of you that your grades and activities don’t?", "yes": "Then it earns its place.",
     "no": "Look for what those lists can’t say: what you thought, doubted or got wrong."},
]
STUCK = [
    "Say it aloud to somebody who isn’t in the room. Then write down what you said.",
    "Write the worst version on purpose. Nobody gets stuck on that one, and there is usually a good line in it.",
    "Leave a gap in brackets, [what did the room smell of?], and go on.",
    "Write only what could be seen and heard, for four lines. No thoughts.",
    "Go to the part that you want to write most. The order can wait.",
    "Write the sentence that you’re avoiding. You can take it out later.",
]

# --- The personal statement ---
ABOUT_YOU = [
    Q("hands", "What can your hands do without you?", "Fold, fix, braid, cook, type, tune. Something you no longer look at while you do it.",
      "Roll flatbread. I can keep the edge round while I argue with my brother about football."),
    Q("wrong", "What were you completely sure of, and wrong about?", "Small is good. Who or what showed you?",
      "That my grandfather was going deaf. He was tired of us."),
    Q("asked", "What do people come to you for?", "Not a title. What do they really say when they ask?",
      "“Can you read this and tell me if I sound angry?”"),
    Q("object", "What do you own that is worth nothing, and that you would never give away?", "Say where it came from and what it has been through.",
      "A bus card that ran out four years ago. The photo on it is of my cousin."),
    Q("clock", "When did you last forget the time?", "What were you doing, and what exactly held you there?",
      "Trying to make a spoon walk in a stop-motion film. I had dinner at eleven."),
    Q("job", "Which job at home is yours, though nobody gave it to you?", "Translating letters, waking everyone up, keeping two people from fighting.",
      "I ring the electricity company. I have a phone voice, and I know my mother’s birthday by heart."),
    Q("sentence", "Which sentence did somebody say to you that you can still hear?", "Their exact words, and where you stood when they said them.",
      "“You explain things as if I’d already failed.” My cousin, in our kitchen, holding her algebra book."),
    Q("bad", "What are you bad at and do anyway?", "What keeps bringing you back to it?",
      "Chess. I’ve lost 61 games to the same person, and I know his sigh by now."),
    Q("night", "What do you look up late at night, though nobody asked you to?", "The question itself, not the school subject it belongs to.",
      "Why old elevators have two sets of doors, and who decided that one was enough."),
    Q("disagree", "When did you disagree with somebody you love or look up to?", "What did they see that you didn’t? What did you keep?",
      "My coach and I, about telling Sami by text message that he was off the team."),
    Q("place", "Where do you go to be left alone, or to be most yourself?", "What does it smell or sound like there?",
      "The stairs between the fourth and the fifth floor. They hum when the elevator goes by."),
    Q("made", "What have you made, repaired or started that wasn’t homework?", "It may be ugly, unfinished or broken by now.",
      "A timetable for our bathroom. Version six is the first one that my sister follows."),
    Q("two", "Where do you have to be two people?", "Two languages, two houses, school and work, what you believe and what your friends believe.",
      "In the shop I’m “sir.” Ten minutes later, at home, I’m told to sit up straight."),
    Q("rule", "Which rule of yours would sound odd to others?", "Where does it come from, and what happens when you break it?",
      "I never say “no problem” when there was one."),
    Q("lost", "What did you lose, quit or fail at, and what did you do the week after?", "The week after says more than the day itself.",
      "I didn’t get into the choir. The week after I went anyway, and turned the pages."),
    Q("ten", "Which ten minutes of the last two years does your head play again and again?", "Not the biggest day. The one that comes back by itself.",
      "Waiting outside the vet’s with an empty cat carrier."),
    Q("laugh", "What do your friends or your family tease you about?", "There is usually something true in it.",
      "That I read instructions. All of them, and aloud."),
    Q("unseen", "What did you do that nobody noticed?", "And why did you do it anyway?",
      "For a week I sorted the returned books by the color of their backs, to see whether anybody would ask."),
]
DIG = [
    Q("moment", "Take one moment of it. Where are you, and what is right in front of you?", "As if a camera were running. Explain nothing yet."),
    Q("doing", "What do you do there? First, second, third.", "Verbs. What your hands, your feet or your mouth do."),
    Q("said", "What does somebody say? Or what does nobody say?", "Real words, as you remember them. If you’re not sure, write down what you do remember."),
    Q("before", "What did you think or want until then?", "Be fair to who you were. It made sense to you at the time."),
    Q("hard", "What made it hard, and what did you do about it?", "Your part in it counts, also where it was the wrong thing to do."),
    Q("turn", "What was the first small sign that something had changed?", "People change slowly. What did you do differently the week after?"),
    Q("think", "What do you think about it today that you couldn’t have said then?", "Write down the lesson that everybody would expect, and cross it out. What else is true?"),
    Q("open", "What about it haven’t you worked out yet?", "An honest open question is worth more than a finished lesson."),
    Q("now", "Where does it show on an ordinary Tuesday?", "Something that you do now, however small."),
]
BEGIN = ["With what your hands are doing", "With words that somebody says", "With a thing that is in the way", "With a number that only you know"]
PERSONAL = [
    S("moment", "One moment, opened up", "You stay in one scene, step out of it to explain, and come back seeing more.", "open", ["ten", "sentence", "unseen", "place", "test:moment"], [
        P("in", "In the moment", 24, "Put the reader into it. No explanation yet: what is there, what you do, what somebody says.", ["moment", "doing", "said"], BEGIN,
          "If the first line would also fit another person’s essay, start one line later.", "openings", ["opening", "specificity"]),
        P("how", "How you got there", 18, "Only what the reader needs to understand the moment. Two or three facts, no life story.", ["before"], ["With the last time it was still normal", "With what you wanted that week", "With one plain fact"],
          "Background is what most drafts have too much of.", "pacing", ["structure", "narrative"]),
        P("hard", "The hard part", 23, "Back in it: what made it difficult, and what you did. Choices, not circumstances.", ["hard", "doing"], ["With the thing you tried first", "With what you didn’t say"],
          "Say your own part plainly, also where you were wrong.", "narrative-development", ["narrative", "character"]),
        P("see", "What you see in it", 20, "Your thinking. What you believed, what got in its way, what you make of it now.", ["turn", "think"], ["With what you used to believe", "With the question it left you with"],
          "If a stranger could guess this thought from the subject alone, go one further.", "reflection", ["reflection"]),
        P("since", "Since then", 15, "One small, ordinary thing you do now. Stop there.", ["now", "open"], ["With an object from the first part, changed", "With last week", "With what you still get wrong"],
          "Don’t explain what it all means. The reader was there.", "endings", ["ending"])]),
    S("turn", "Before and after", "You were sure of something, something got in the way, and you do it differently now.", "turn", ["wrong", "disagree", "lost", "test:change"], [
        P("sure", "What you were sure of", 20, "Show yourself being sure. A habit, a sentence you used to say, a thing you did every time.", ["before", "moment"], ["With the sentence you used to say", "With what you did every time"],
          "Don’t make fun of who you were. The reader has to believe you too.", "openings", ["opening", "character"]),
        P("against", "What got in the way", 20, "The person, the fact or the failure that didn’t fit. One scene of it.", ["said", "moment"], ["With the words that somebody said", "With what you saw that didn’t fit"],
          "Give the other side its best argument.", "dialogue", ["narrative", "specificity"]),
        P("did", "What you did about it", 27, "It took more than one try. Show the clumsy ones too.", ["hard", "doing", "turn"], ["With the first try that didn’t work", "With what you did the week after"],
          "Nobody changes in a single sentence. Show the small steps.", "narrative-development", ["narrative", "character"]),
        P("see", "What you think now", 18, "What you understand today, and what it cost you to give up the old answer.", ["think"], ["With what you still like about the old idea", "With the question you ask now"],
          "Keep it as big as the story, and no bigger.", "reflection", ["reflection"]),
        P("now", "How it shows", 15, "One ordinary thing you do differently. End on it.", ["now", "open"], ["With last week", "With the same place as at the start"],
          "Leave out “this taught me.”", "endings", ["ending"])]),
    S("pieces", "Small pieces, one thread", "Three or four small scenes that look unrelated, held together by one thing, one habit or one question.", "thread", ["object", "hands", "laugh", "rule", "job", "asked"], [
        P("thread", "The thread", 16, "Show the object, the habit or the rule that ties it all together, in use.", ["moment"], ["With the object in your hand", "With the rule, and somebody who finds it odd"],
          "Don’t announce that it’s a symbol. Use it.", "openings", ["opening", "specificity"]),
        P("one", "The first piece", 22, "One scene in which the thread shows a side of you.", ["doing", "said"], ["With where you are", "With somebody’s question"],
          "One piece, one side of you.", "specificity", ["specificity", "character"]),
        P("two", "The second piece", 22, "Another place, other people, another side of you.", ["before", "hard"], ["With a different time of day", "With what went wrong"],
          "If it shows the same side again, take another piece.", "transitions", ["structure"]),
        P("three", "The third piece", 22, "The one that surprises. Where the thread nearly breaks, or means something new.", ["turn", "hard"], ["With what you didn’t expect", "With the time it didn’t work"],
          "This piece should cost you the most to write.", "structure", ["structure", "authenticity"]),
        P("sum", "What they add up to", 18, "Put into words what the pieces have in common, and that only you would say. Then go back to the thread.", ["think", "now", "open"], ["With the thread, today", "With what you see when you put them side by side"],
          "Don’t list the pieces again.", "endings", ["ending", "reflection"])]),
    S("question", "A question you keep chasing", "Something puzzled you, you went after it, and it got bigger.", "chase", ["night", "clock", "made"], [
        P("caught", "Where it caught you", 20, "The moment in which it stopped being normal and became a question.", ["moment", "before"], ["With what you were looking at", "With the wrong answer you were given"],
          "Not “I have always been interested.” One day.", "openings", ["opening", "specificity"]),
        P("first", "The first tries", 25, "What you did without being told to. Including what didn’t work.", ["doing", "hard"], ["With the first thing you took apart", "With the person you bothered with it"],
          "What you did is stronger than what you read.", "strong-verbs", ["character", "narrative"]),
        P("led", "Where it led", 24, "The turn: it wasn’t what you thought. What changed about the question?", ["turn", "said"], ["With the moment it stopped making sense", "With what somebody else knew"],
          "Explain it so that somebody without the subject can follow.", "intellectual-curiosity", ["reflection", "voice"]),
        P("see", "What you make of it", 16, "What you think today, and why it matters to you of all people.", ["think"], ["With what you’d say to somebody who asks “so what?”"],
          "No speech about the future of the world.", "reflection", ["reflection"]),
        P("open", "What is still open", 15, "The question as it stands today. Stop while it’s still open.", ["open", "now"], ["With what you’ll try next", "With what you still can’t explain"],
          "You don’t have to solve it.", "endings", ["ending"])]),
    S("worlds", "Two worlds", "You belong to two places that don’t know each other, and you’re the one who goes between them.", "cross", ["two", "job", "disagree"], [
        P("one", "The first world", 20, "One scene in it. Its sounds, its rules, who you are there.", ["moment", "doing"], ["With what you’re called there", "With a rule nobody has to say"],
          "Don’t explain a whole culture. One room is enough.", "imagery", ["opening", "specificity"]),
        P("other", "The other world", 20, "A scene in the other. What is different is felt, not listed.", ["said", "before"], ["With the way from one to the other", "With what you leave at the door"],
          "Neither of the two is the backward one.", "transitions", ["structure"]),
        P("meet", "Where they meet", 27, "The day on which both were in the same room, or in the same sentence. What did you do?", ["hard", "turn"], ["With who is standing in between", "With a word that doesn’t exist in the other language"],
          "The hard part isn’t having two. It’s the moment you have to choose.", "narrative-development", ["narrative", "character"]),
        P("see", "What you see from there", 18, "What somebody notices who belongs to both.", ["think"], ["With what people in either don’t see"],
          "Not “the best of both worlds.”", "reflection", ["reflection", "authenticity"]),
        P("carry", "How you carry both", 15, "One small picture of today, with both in it.", ["now", "open"], ["With a thing you own that belongs to both", "With last week"],
          "No conclusion about cultures. You.", "endings", ["ending"])]),
]

# --- The shorter answers ---
WHY_COLLEGE = {
    "collect": [
        Q("keep", "What do you already do that you want to go on doing there?", "Something with a verb in it. Not a subject and not a job title.",
          "I record how people of my grandmother’s age pronounce certain words. I’m bad at labelling the files."),
        Q("question", "Which question or problem would you take with you?", "The one you’d still work on if nobody gave grades for it.",
          "Why our street floods at the top end, and not at the bottom."),
        Q("found", "Open the college’s own website. Which course, lab, archive or group made you stop?", "Copy its exact name, and the address of the page. Not from a ranking and not from memory.",
          "(Its exact name) + (the address of the page where you read it)", lead=False, fact=True),
        Q("use", "What would you do with it in your first year?", "Not “take part in.” What would you build, ask, bring, read or play?",
          "Bring my 40 recordings and ask how they would label them.", lead=False),
        Q("second", "Find a second thing, from a different corner of the college.", "A tradition, the way classes are taught, a place, a rule about choosing courses. Exact name and address of the page again.",
          "(Its exact name) + (the address of the page where you read it)", lead=False, fact=True),
        Q("people", "Who there would get something from you, and what?", "What do you already do for others today?",
          "Whoever has the room next to mine. I cook too much, always.", lead=False),
        Q("only", "What did you find that would not be true of the next college on your list?", "Put the other college’s name into your sentence. If it still works, keep looking.",
          "That first-years may use the archive without a supervisor.", fact=True),
    ],
    "dig": [
        Q("since", "How did it begin? Take the first time that you remember.", "One day, one place."),
        Q("far", "How far have you got with it, and where are you stuck?", "Being stuck is the reason to go somewhere. Say exactly where it stops."),
        Q("there", "What does this college have that takes you past that point? One thing, by its exact name.", "Check the name once more on the college’s own page."),
        Q("week", "It’s a wet Thursday in your second month there. What are you doing at four o’clock?", "Only with things that you’ve checked."),
    ],
    "shapes": [
        S("bridge", "From what you do to what they have", "You bring something unfinished. They have what takes it further.", "bridge", ["keep", "question"], [
            P("now", "What you already do", 30, "One scene of you doing it. The reader sees what you’d bring.", ["since", "keep", "question"], ["With what you’re doing in the middle of it", "With the question itself"],
              "Not one word about the college yet. They know themselves.", "openings", ["opening", "institutional_fit"]),
            P("stuck", "Where it stops", 18, "What you can’t do alone, or not where you are.", ["far"], ["With what you tried last", "With what you don’t know"],
              "Being stuck isn’t a weakness here. It’s your reason.", "why-major", ["reflection"]),
            P("there", "What they have, and what you’d do with it", 37, "One or two things by their exact names, each with what you would do there.", ["there", "found", "use", "second", "only"], ["With the name of it, and a verb", "With the first thing you’d ask there"],
              "If the sentence works with another college’s name, it isn’t finished.", "why-college", ["institutional_fit"]),
            P("give", "What the others get", 15, "Who would notice that you’re there, and why.", ["week", "people"], ["With four o’clock on a Thursday", "With what you do for others today"],
              "No thanks, no dreams coming true. A picture.", "endings", ["ending", "institutional_fit"])]),
        S("deep", "One thing, in depth", "For very short answers: one thing they have, and why it’s for you of all people.", "open", ["only"], [
            P("thing", "The thing", 25, "Name it exactly, in the first sentence.", ["there", "only", "found"], ["With its name"], "No run-up. You have no words for it.", "short-answers", ["institutional_fit", "concision"]),
            P("why", "Why you", 45, "What you’ve already done that leads there.", ["since", "keep", "far"], ["With what you did last month"], "One thing you did beats three things you are.", "why-college", ["character", "specificity"]),
            P("do", "What you’d do", 30, "The first thing you’d do with it.", ["use", "week", "question"], ["With a verb"], "End on what you’d do, not on what you’d feel.", "endings", ["ending"])]),
    ],
}
WHY_MAJOR = {
    "collect": [
        Q("first", "When did this subject first puzzle you?", "The day on which something in it didn’t make sense.", "When I saw that the map on the bus was wrong, and that nobody minded."),
        Q("untold", "What have you done with it that no teacher asked for?", "Built, counted, collected, broken, written, taught.", "Counted how many people cross at the red light outside our school. For nine days."),
        Q("dull", "Which dull part of it do you like?", "Everybody likes the exciting parts.", "Cleaning the data. It’s like shelling peas."),
        Q("misread", "What did you misunderstand about it for a long time?", "And how did you find out?", "I thought that economics was about money. It’s about waiting."),
        Q("missing", "What in it do you still not understand?", "The thing you’d ask first if you could ask anyone.", "Why people line up without being told to."),
        Q("sees", "Where do you see it when nobody else does?", "On a bus, in a kitchen, in a game.", "In how my aunt seats people at weddings."),
    ],
    "dig": [
        Q("moment", "Take one time when you were deep in it. Where are you, and what are you doing?", "As if a camera were running."),
        Q("next", "What did it make you want to know next?", "One question that led to the next one."),
        Q("wall", "Where did you get stuck?", "What would you have needed: a tool, a person, a word for it?"),
        Q("study", "What do you want to be able to do that you can’t do today?", "“I want to be able to …”, and a verb."),
    ],
    "shapes": [S("follow", "Follow the question", "What puzzled you, what you did about it, and what you want to find out next.", "chase", ["first", "missing", "untold"], [
        P("caught", "What puzzled you", 27, "The day it stopped being a school subject.", ["first", "moment", "sees"], ["With what didn’t make sense", "With where you were standing"],
          "Not “since I was little.”", "openings", ["opening", "narrative"]),
        P("did", "What you did about it", 33, "What nobody asked you to do. Exactly.", ["untold", "next", "dull"], ["With the first thing you tried", "With a number that you counted yourself"],
          "One thing in detail beats a list.", "why-major", ["character", "specificity"]),
        P("wall", "Where it stopped", 18, "What you misunderstood, or can’t do yet.", ["wall", "misread"], ["With what you had wrong"],
          "That is what college is for.", "reflection", ["reflection"]),
        P("next", "What you want to find out", 22, "The question that you’d bring along. If the college asks about itself, say here what it has for that.", ["study", "missing"], ["With the question itself"],
          "A question, not a career plan.", "endings", ["ending", "institutional_fit"])])],
}
COMMUNITY = {
    "collect": [
        Q("miss", "Which people would notice if you stopped turning up?", "A team, a building, a family, a waiting line, people online. It doesn’t need a name.", "The four people who also take the 6:10 bus."),
        Q("know", "What do they know that outsiders don’t?", "A word, a rule, a joke, who sits where.", "That you don’t sit in the seat behind the driver. It’s Mr. Aho’s."),
        Q("lack", "What would be missing there without you?", "Something you do. Not “my positivity.”", "Somebody who remembers whose turn it is."),
        Q("rough", "When was it hard between you?", "Every group has that day.", "When we had to decide who couldn’t come along."),
        Q("taught", "Who showed you how things work there?", "What did they do, rather than what did they say?", "Lidia, who never told me I was early. She just moved over."),
        Q("elsewhere", "What do you do in other places because of them?", "A habit that you carried out of there.", "I learn the names of the people who clean."),
    ],
    "dig": [
        Q("evening", "Take one evening or one morning with them. What is going on?", "Who is there, what do they do, what does it sound like?"),
        Q("part", "What do you do there, while it’s going on?", "Verbs."),
        Q("strain", "What was the hard moment, and what did you do in it?", "Also if you did too little."),
        Q("carry", "Where else does it show, today?", "A place that has nothing to do with them."),
    ],
    "shapes": [S("inside", "Inside, your part, and beyond", "We see the group at work, then you in it, then what you carried out of it.", "open", ["miss", "know", "lack"], [
        P("inside", "Inside", 30, "One scene of the group being itself.", ["evening", "miss", "know"], ["With a rule that nobody says aloud", "With who sits where"],
          "One clause for what the group is. The rest is what happens.", "community", ["opening", "specificity"]),
        P("part", "Your part", 32, "What you do in it, and what it takes.", ["part", "lack", "taught"], ["With what you do when it goes wrong", "With who showed you"],
          "Not the history of the club. You.", "extracurricular", ["character"]),
        P("rough", "The hard day", 18, "Where it wasn’t easy between you.", ["strain", "rough"], ["With what was said"],
          "A group without a hard day sounds like an advertisement.", "narrative-development", ["narrative", "authenticity"]),
        P("carry", "What you carried out", 20, "Where it shows now, and what a college would get from it.", ["carry", "elsewhere"], ["With another place"],
          "What you would do there, not what you would feel.", "endings", ["ending", "institutional_fit"])])],
}
DIVERSITY = {
    "collect": [
        Q("word", "Which word from home has no good translation?", "What do you say instead, and what gets lost?", "“Yelugnta”: when you worry so much what they’ll think that you say no and mean yes."),
        Q("table", "What happens at your table that happens at nobody else’s?", "Food, language, who speaks first, who never sits.", "Three languages, and all of them for arguing about rice."),
        Q("explain", "What about you do you have to explain again and again?", "And what do you say by now?", "My name. I say “like the river,” and nobody knows the river."),
        Q("notice", "What did growing up there teach you to notice?", "Something that others walk past.", "Whether a shopkeeper counts the change twice."),
        Q("quarrel", "Where do two parts of you disagree?", "You don’t have to settle it.", "I pray, and I check the sources."),
        Q("yours", "Which part of this do you want to show, and which is nobody’s business?", "You decide. You don’t owe anyone your hardest story.", "The kitchen, yes. The divorce, no.", lead=False),
    ],
    "dig": [
        Q("moment", "Take one moment in which it mattered. Where are you?", "One room, one day."),
        Q("see", "What did you see there that somebody else would have missed?", "That is your perspective. The word itself says little."),
        Q("useful", "When did it help you, or somebody else?", "At school, at work, in an argument."),
        Q("bring", "What would people around you get to see because you’re there?", "In a class, a kitchen, a rehearsal."),
    ],
    "shapes": [S("eyes", "What it taught you to see", "A scene, what you see in it, and where you use those eyes.", "cross", ["word", "table", "notice", "explain", "quarrel"], [
        P("scene", "The scene", 30, "One room. We hear and see where you come from; you don’t have to explain it.", ["moment", "table", "word"], ["With the word", "With who is speaking"],
          "One table, not a whole culture.", "diversity-identity", ["opening", "specificity"]),
        P("see", "What you see there", 28, "What you notice, and others don’t.", ["see", "notice", "quarrel"], ["With what you no longer explain"],
          "Show how you look at things. The label says little.", "reflection", ["reflection", "authenticity"]),
        P("use", "Where you use it", 25, "A time when those eyes were good for something.", ["useful", "explain"], ["With somebody who asked you"],
          "Somewhere else than at home.", "specificity", ["character"]),
        P("bring", "What comes with you", 17, "What the people around you would get to see.", ["bring"], ["With a room at that college"],
          "Don’t promise to represent anyone.", "endings", ["ending"])])],
}
INTELLECTUAL = {
    "collect": [
        Q("late", "What did you last read about until far too late?", "The question, not the subject.", "Who names storms, and whether anybody ever complains."),
        Q("argue", "What do you like to argue about?", "And which argument do you lose?", "Whether a recipe can be wrong."),
        Q("link", "Which two things do you connect that others don’t?", "It may be silly.", "Bus timetables and music. Both are about waiting together."),
        Q("turned", "What changed your mind about an idea?", "What did you think before?", "I thought old maps were bad maps. They were answers to other questions."),
        Q("nobody", "Which question has nobody been able to answer for you?", "Whom have you asked?", "Why we whisper in museums."),
        Q("tried", "What have you tried just to see what happens?", "Also if nothing happened.", "Answering every question with a question, for one day. I lasted until 9:40."),
    ],
    "dig": [
        Q("start", "What exactly set it off?", "A sentence, a mistake, a thing you saw."),
        Q("path", "What did you do then? And then?", "Books, people, tries, wrong turns."),
        Q("surprise", "What was not what you had expected?", "This is the best part. Take your time."),
        Q("left", "What do you still want to know?", "The question that you’d ask today."),
    ],
    "shapes": [S("chase", "One question, chased", "What set it off, where you went, what surprised you, and what is left.", "chase", ["late", "link", "turned", "nobody", "tried", "argue"], [
        P("caught", "What set it off", 24, "The moment in which it became a question.", ["start", "late", "nobody"], ["With the question", "With the mistake"], "No “I have always loved learning.”", "intellectual-curiosity", ["opening", "narrative"]),
        P("path", "Where you went with it", 34, "What you did, step by step, wrong turns included.", ["path", "tried", "argue"], ["With whom you asked", "With what you took apart"], "Explain it for somebody from another subject.", "academic-interests", ["character", "voice"]),
        P("turn", "What surprised you", 22, "Where it turned out differently.", ["surprise", "turned", "link"], ["With what you had been sure of"], "This is where a reader sees you think.", "reflection", ["reflection"]),
        P("left", "What is left", 20, "The question as it stands today.", ["left"], ["With what you’ll try next"], "You don’t have to solve it.", "endings", ["ending"])])],
}
ACTIVITY = {
    "collect": [
        Q("dull", "Which of the things you do would you still do in a bad week?", "That one, not the most impressive one.", "Opening the food bank. It’s mostly boxes."),
        Q("wrong", "What was going wrong there when you came, or later?", "Something that annoyed you.", "People came at five, and the bread was gone by half past four."),
        Q("decided", "What did you decide, change or start?", "Small things count if they were yours.", "I put half of the bread under the table."),
        Q("hour", "Describe the least glamorous hour of it.", "What do you hear, carry or repeat?", "Flattening boxes with Mrs. Haile, who sings."),
        Q("others", "Who does something differently because of you?", "One person is enough.", "The new ones hide the bread too."),
        Q("without", "What would you miss if you had to stop?", "Not what it’s good for. What you’d miss.", "Being told off for the way I tie bags."),
    ],
    "dig": [
        Q("moment", "Take one hour of it. What is happening?", "The hour that nobody takes pictures of."),
        Q("problem", "What was the problem, exactly?", "Say it so that somebody who has never been there gets it."),
        Q("did", "What did you do about it? What didn’t work?", "First, second, third."),
        Q("after", "What is different now, there or in you?", "Something that can be seen."),
    ],
    "shapes": [S("hour", "One hour, one problem", "Not the whole activity: one hour of it, one problem, and what you did.", "turn", ["dull", "wrong", "decided", "hour"], [
        P("hour", "The hour", 28, "We’re there. The reader understands what it is from what happens.", ["moment", "hour", "dull"], ["With what you carry", "With who is there"], "No name of the club in the first line.", "extracurricular", ["opening", "specificity"]),
        P("problem", "The problem", 20, "What wasn’t working.", ["problem", "wrong"], ["With who went home without"], "One problem.", "narrative-development", ["narrative"]),
        P("did", "What you did", 32, "Your decisions, with the ones that failed.", ["did", "decided"], ["With the first try"], "“We” for the others, “I” for you.", "strong-verbs", ["character"]),
        P("after", "What stayed", 20, "What is different, and why you still go.", ["after", "others", "without"], ["With last week"], "No list of prizes. They stand elsewhere.", "endings", ["ending", "reflection"])])],
}
SHORT = {
    "collect": [
        Q("five", "Write down the first five answers that come to you.", "Don’t choose yet. One line each.", "Tea. Being early. My brother’s laugh. Maps. Rain on a tent."),
        Q("next", "And the five after those?", "The first ones are what everybody writes.", "The minute before the bell. Labels that peel off in one piece."),
        Q("smile", "Which of them made you smile, or feel caught?", "That one.", "The labels."),
        Q("detail", "What about it do only you know?", "A place, a number, a name, a habit.", "I keep them on the inside of the cupboard door. There are 212."),
    ],
    "dig": [
        Q("why", "Why that one?", "One sentence, without “because I love.”"),
        Q("other", "What would surprise somebody who thinks they know you?", "It belongs in here if there is room."),
    ],
    "shapes": [S("first", "The answer first", "Answer in the first words. Then the one detail that nobody else would write.", "open", ["smile", "five", "next", "detail"], [
        P("answer", "The answer", 35, "Right away. No “I would say that.”", ["smile", "five", "next"], ["With the answer itself"], "The first word may already be the answer.", "short-answers", ["prompt_fulfillment", "concision"]),
        P("detail", "The detail", 45, "What only you know about it.", ["detail", "why"], ["With a number", "With where it is"], "One detail. There’s no room for two.", "specificity", ["specificity"]),
        P("turn", "One more step", 20, "Something the reader didn’t see coming. Or nothing: stop if it’s done.", ["other", "why"], ["With who else knows"], "No explanation of the joke.", "concision", ["ending", "concision"])])],
}
SCHOLARSHIP = {
    "collect": [
        Q("look", "What do they say that they’re looking for?", "Copy the words from their own page, with the address.", "(Their own words) + (the address of the page)", lead=False, fact=True),
        Q("proof", "When did you last do exactly that?", "One time, with a date.", "In March, when the printer broke the evening before the science fair."),
        Q("way", "What stood in your way, and what did you do about it?", "Your part takes more words than the obstacle.", "No internet at home. I wrote the code on paper and typed it in at the library."),
        Q("possible", "What would it make possible that isn’t possible now?", "Concretely. Hours, a place, a course.", "Not working on Sundays. That’s when the lab is open."),
        Q("plan", "What do you want to have done two years after your degree?", "One thing that somebody could go and look at.", "Water that you can drink from the tap in my old school."),
        Q("more", "Who else gets something from it?", "People you could name.", "The nine who share one microscope."),
    ],
    "dig": [
        Q("moment", "Take the time that proves it best. What is happening?", "As if a camera were running."),
        Q("did", "What did you do? What came of it?", "With the numbers that you know."),
        Q("next", "What is the next step, and what is missing for it?", "The step that the scholarship is for."),
        Q("why", "Why this scholarship, and not just any?", "Look at what they say about themselves."),
    ],
    "shapes": [S("proof", "What you did, and what comes next", "They want to know what you do with a chance. Show the last one.", "bridge", ["proof", "way", "plan"], [
        P("did", "What you did", 32, "One time when you did what they’re looking for.", ["moment", "proof", "way"], ["With the problem on that day"], "Show it, and leave their words out of it.", "scholarship-essays", ["opening", "character"]),
        P("came", "What came of it", 20, "For others, and for you.", ["did", "more"], ["With who uses it today"], "Numbers only if you know them.", "specificity", ["specificity"]),
        P("next", "What comes next", 30, "The plan, and what is missing for it.", ["next", "possible", "plan"], ["With the next step"], "A step, not a dream.", "academic-interests", ["structure"]),
        P("why", "Why this one", 18, "What connects what they want with what you do.", ["why", "look", "more"], ["With the people who’d use it"], "No flattery.", "endings", ["institutional_fit", "ending"])])],
}
OTHER = {
    "collect": [
        Q("asks", "What does the question really ask? Say it as if to a friend.", "Underline the verbs in it. Every one of them wants something from you.", "They want to know what I do when I’m not the best at something.", lead=False),
        Q("usual", "Which answer comes first?", "It’s probably everybody’s. Write it down, so that it’s out of the way.", "That I practice harder."),
        Q("friend", "And which answer would you only give a friend?", "Nobody reads this but you.", "That I pretend I never wanted it."),
        Q("proof", "Which moment proves it?", "One day, one place.", "The swimming gala, when I “forgot” my goggles."),
        Q("against", "What speaks against your answer?", "The strongest thing.", "I did go back in September."),
        Q("detail", "What about it do only you know?", "A sound, a sentence, a number.", "The goggles were in my shoe."),
    ],
    "dig": [
        Q("moment", "Take that moment. Where are you, and what is in front of you?", "As if a camera were running."),
        Q("did", "What do you do?", "Verbs, one after the other."),
        Q("think", "What do you think about it today?", "Not the lesson that everybody expects. The next one."),
        Q("open", "What haven’t you worked out about it?", "It may stay open."),
    ],
    "shapes": [S("answer", "Answer, moment, thought", "Say your answer, show the moment that proves it, and think it through.", "open", ["friend", "proof", "usual", "against"], [
        P("answer", "The answer", 18, "What they asked, answered in the first lines.", ["friend", "asks", "usual"], ["With the answer itself", "With the moment, if it answers the question"], "Don’t repeat the question.", "short-answers", ["prompt_fulfillment", "opening"]),
        P("moment", "The moment", 40, "The scene that proves it.", ["moment", "did", "proof", "detail"], BEGIN, "One scene.", "narrative-development", ["narrative", "specificity"]),
        P("think", "The thought", 27, "What you make of it, and what speaks against it.", ["think", "against"], ["With what you used to say about it"], "Go one step further than the reader expects.", "reflection", ["reflection"]),
        P("end", "The last lines", 15, "Something you do now, or a question that is left.", ["open"], ["With last week"], "Then stop.", "endings", ["ending"])])],
}

ALL = {
    "personal_statement": {"name": "Personal statement", "line": "The main essay of your application. One story of yours, up to 650 words.", "limit": 650, "need": 5,
                           "collect": ABOUT_YOU, "dig": DIG, "shapes": PERSONAL},
    "why_college": {"name": "Why this college", "line": "What you do, what they have, and why the two belong together.", "limit": 250, "need": 4, **WHY_COLLEGE},
    "why_major": {"name": "Why this subject", "line": "What puzzles you about it, and what you have already done about that.", "limit": 250, "need": 3, **WHY_MAJOR},
    "community": {"name": "Community", "line": "People you belong to, and your part among them.", "limit": 250, "need": 3, **COMMUNITY},
    "diversity": {"name": "Identity and background", "line": "Where you come from, and what it taught you to see.", "limit": 250, "need": 3, **DIVERSITY},
    "intellectual": {"name": "Curiosity", "line": "An idea that won’t leave you alone.", "limit": 250, "need": 3, **INTELLECTUAL},
    "activity": {"name": "An activity", "line": "One thing you do, seen from the inside.", "limit": 150, "need": 3, **ACTIVITY},
    "short_answer": {"name": "Short answer", "line": "Up to about 100 words. The answer comes first.", "limit": 100, "need": 2, **SHORT},
    "scholarship": {"name": "Scholarship", "line": "What you do with a chance.", "limit": 500, "need": 3, **SCHOLARSHIP},
    "other": {"name": "Another question", "line": "Any other question that a college asks.", "limit": 250, "need": 3, **OTHER},
}
KINDS = [{"id": k, "name": v["name"], "line": v["line"], "limit": v["limit"]} for k, v in ALL.items()]


def plan(kind: str) -> dict:
    return {k: v for k, v in ALL[kind].items()} | {"kind": kind, "steps": STEPS, "tests": TESTS, "stuck": STUCK}


def shape_of(kind: str, shape: str | None) -> dict | None:
    return next((s for s in ALL[kind]["shapes"] if s["id"] == shape), None)


def question(kind: str, step: str, id: str) -> dict | None:
    """step: "answers" (the short ones) or "dig"."""
    return next((q for q in ALL[kind]["collect" if step == "answers" else "dig"] if q["id"] == id), None)
