"""The lessons about the personal statement."""
from .form import CONN, L, MIT_PLAN, MIT_VOICE, Try, UC, UNC, WORKED, YALE

LESSONS = [
L("understanding-personal-statement", "Understanding the personal statement", "The one page of your application where somebody hears you think.",
"""
Picture the person who reads it. They have opened many files today. In yours they’ve already seen your grades, your courses and a list of what you do after school. Then they come to the one page that nobody else could have filled in.

By then they have a single question left. “How good is this student?” has been answered by the rest of the file. What’s left is: “Who would we be meeting?”

An essay has done its work when the reader can close it and say one true sentence about you that stands nowhere else. *She’s the one who keeps a list of the noises machines make before they break.* *He’s the one who ended up arguing against his own petition.*

## The subject is the door, you are the room

You can write about your grandfather, a bus line or a broken radio. At the end of the page the reader should know you. There’s a quick way to check. Underline every sentence about the subject in one color. Use another color for every sentence in which you do something, decide something, wonder or change your mind. If the first color wins, you’ve written a fine text about your grandfather.

## What it isn’t

- **A list of achievements in full sentences.** The list exists already, and it’s better at being a list.
- **A contest in hardship.** Nobody gets points for pain, and nobody loses any for an ordinary life.
- **A vocabulary test.** You’ll never hear a reader say: “I want to meet the one with the long words.”
- **A promise.** Nobody can check whether you’ll change the world. They can check what you did on a Wednesday.

## Four things that strong essays share

1. **Something you care about**, visible in what you do and how you spend your time.
2. **Something open**: a doubt, a mistake, a question you haven’t finished with.
3. **A thought that surprises**, at least a little. The reader couldn’t have written your last paragraph for you.
4. **Care in the making.** The first line has something to do with the last one, and nothing is there by accident.

They don’t have to be equally strong. But when somebody says “It’s good, but…” one of the four is usually missing. Go through them in order and you’ll find out which.

## What it can’t do

An essay can’t get you in by itself, and no topic or structure is a formula. The decision also hangs on things you’ll never see. What’s in your hands is smaller and better: that the person on the page is really you.
""",
[("I am a hardworking, curious and compassionate person who always goes the extra mile.", "On Saturdays I fix the neighbors’ bikes, and they pay me in whatever they’re cooking.", "The first sentence asks to be believed. The second lets the reader draw the conclusion, and people trust their own conclusions."),
 ("My grandfather came to this country with nothing and built a successful business.", "My grandfather counts his change twice, so I learned to wait at the register. I was fifteen before I asked what he was checking for.", "It’s the same grandfather. In the second version somebody stands next to him and wonders.")],
[("You write what you think they want to read.", "There’s no secret list. Write what you’d tell somebody you respect and have only just met."),
 ("You retell your activities.", "Take one hour out of one of them. The rest is in the list."),
 ("Somebody else is the hero.", "Keep the sentences that show what this person did to you. Cut the rest of their life."),
 ("You’re waiting for something big to have happened to you.", "Look at last Tuesday.")],
Try("The sentence they say about you", 12, "The reader closes your file, turns to the others at the table and says one sentence about you. Which one would you love it to be? And which moment would make a stranger say it?",
    ["Write down the sentence you’d hate, the one that fits half of your school.", "Write down the one you’d love. It has to be true. A little odd is good.", "Now write the moment that would make a stranger say it, in about 120 words. The sentence itself can’t appear in it."],
    "It’s a quarter to seven, and I’m the only one who…", "show one moment from which a stranger could tell something true about the writer, without naming the quality",
    ["A camera could film this.", "It couldn’t be about anybody else in my class.", "I haven’t named the quality."]),
[("Somebody has read your essay about your grandmother’s kitchen. What should they know best now?", ["What your grandmother went through", "How you think and what matters to you", "How the dishes are made"], 1, "The kitchen is how they got in. You’re the one they should have met."),
 ("Which sentence would a reader still remember in the evening?", ["She is passionate about science and loves helping others.", "She leads two clubs and has won three awards.", "She keeps a list of the noises a washing machine makes before it breaks."], 2, "Awards stand in the list already, and a passion can’t be checked. Nobody forgets the noises.")],
["Ask two people who know you well: “What do I do that nobody else does?” Write down their exact words.", "Take an old essay of yours and use the two colors on it."],
[YALE, WORKED], ("character", "authenticity"), "person frame writer reveal truth values numbers statistics"),

L("finding-topics", "Finding topics", "You don’t think of a topic. You collect small true things until one of them won’t leave you alone.",
"""
Most people look for a topic by asking: “What’s impressive about me?” It’s the wrong question, and it leads everybody to the same six places: the big game, the trip, the illness, the lost competition, the grandparent, the move.

Ask smaller questions, and ask many of them. *What can my hands do without me? What was I sure of, and wrong about? Which sentence can I still hear?* The answers take a line or two each. You aren’t writing yet. You’re emptying your pockets on the table.

## Collect first, judge later

Your first five ideas are the ones everybody has, because they’re the ones that come first. The interesting ones turn up somewhere after the tenth. So set a number, not a time: twenty small things before you’re allowed to like one of them.

Good places to look:

- **Hands**: what you fold, fix, cook, braid, tune, type.
- **Errors**: what you believed for years, whom you had wrong.
- **Jobs nobody gave you**: translating letters, waking everyone up, keeping two people from fighting.
- **Things you can’t throw away**, and what they’re doing in your room.
- **Arguments** that you go on having in the shower.
- **What makes you lose track of time**, even if it sounds useless.

## Four tests

Now hold each candidate against four questions.

1. **Is there a moment in it?** “My love of music” has none. “The night the organ wouldn’t stop” has one.
2. **Did something shift?** In what you do, or only in how you see it. Both count.
3. **Would it still be true with a classmate’s name on top?** If so, you haven’t reached your part of it yet. Ask one more “which one?” or “how exactly?”
4. **Could you talk about it for ten minutes without notes?** Try it, aloud. You’ll know after three.

A topic that passes three of the four will carry an essay. Common topics can pass and strange ones can fail. Yale’s admissions office tells applicants the same thing: how you look at a subject matters more than which one you pick.

## When two are left

Don’t ask which is better. Ask which one you’d be a bit nervous to show, and which one you’d still like to be asked about in a year. Take the one with the nerves.
""",
[("I want to write about how football taught me teamwork.", "I want to write about the season I kept the scoreboard, because I noticed who looked at it first.", "Same field, same team. The second one starts from something only this person was in a position to see."),
 ("My topic is my passion for medicine.", "My topic is the drawer in our kitchen where my mother keeps other people’s pills.", "A passion is a word. A drawer can be opened.")],
[("You stop at the first idea that sounds like an essay.", "Go on until you have twenty. The first ones belong to everybody."),
 ("You pick the most impressive one.", "Pick the one with a moment in it and a thought you haven’t finished."),
 ("You drop an idea because it’s “too small.”", "Small is where the detail is. One afternoon can carry 650 words. A childhood can’t."),
 ("You choose something painful because it seems expected.", "Write about it only if you want to, and if you’ve got something to say about it that goes beyond the pain.")],
Try("Twenty small true things", 15, "Fill a page with twenty small true things about your life, one line each. No sentences that begin with “I am.” Then find the one that won’t leave you alone.",
    ["Write five lines each: what your hands can do, what you were wrong about, what somebody said that you can still hear, what you own that nobody else would keep.", "Put a star at every line you could talk about for ten minutes, and a circle at every line only you could have written.", "Take one that has both and go on with it: five sentences about one moment in it."],
    "My hands know how to…", "collect small true details from the writer’s life and open up one of them into a moment",
    ["There are at least twelve lines.", "One of them surprised me.", "The five sentences happen in one place, at one time."]),
[("Which is the strongest starting point?", ["My passion for biology", "Winning the state final", "The day I counted my grandmother’s pills and the number was wrong"], 2, "It’s a moment, something is at stake, and a reader wants to know what happened next. The other two are headings."),
 ("Your topic is common: moving to a new country. What now?", ["Drop it", "Find the part that only happened to you", "Make it more dramatic"], 1, "No topic is forbidden. The more often it’s chosen, the closer you have to get before it becomes yours.")],
["Tell your best idea to somebody and watch their face. Where do they ask a question? That’s where the essay is.", "Walk through your home and stop at three things you’d have to explain to a visitor."],
[YALE, UC], ("narrative", "character"), "small subject topic life-shaping events identify brainstorm discover meaning"),

L("meaningful-experiences", "Meaningful experiences", "An experience doesn’t come with a meaning. You find out what it did to you by looking at what you do now.",
"""
A student cleans out her closet. Another misses a bus. Somebody’s uncle stops being able to read. None of these is a topic until you can answer one question: **what is different since then, and how would anybody notice?**

That’s the whole trick, and it works in both directions. Something enormous can leave you with nothing to say yet. Something tiny can have changed how you enter a room.

## Work backwards from a habit

Most people start with the event and squeeze it until a lesson comes out. Try the other way around. Begin with something you do now, something small and a little odd, and ask where it comes from.

*I always ask patients for their name twice.* Why? *Because I once called somebody by the name on the wrong chart for a whole afternoon.* And there’s your event, with its meaning already attached.

## Three layers

1. **What happened.** Who was there, what was said, what you did with your hands.
2. **What it did to you at that moment.** The honest reaction, also when it doesn’t look good: relief, envy, boredom, the wish to leave.
3. **What you make of it today.** This is allowed to be small. “I still think about it when I…” is worth more than “It changed my life.”

Most drafts have a long first layer, skip the second and shout the third. The second is where a reader starts to trust you.

## Keep it at its real size

Readers have a fine ear for inflation. If your team lost a game, it was a lost game. If you gave out soup for one afternoon, you gave out soup for one afternoon, and the most interesting thing about it may be that you talked too much.

Growth is slow, too. “From that day on I was a different person” is hardly ever true. What’s true sounds like this: “The next week I did it again. In spring I caught myself, once, before I said it.”

## When it was hard

You never owe anybody your worst day. If you decide to write about something painful, two things help. Give the event a few lines and give your way of dealing with it the rest. And stop at any point where writing it down does you harm. An essay about bread can be just as good.
""",
[("Volunteering at the shelter was a life-changing experience that taught me gratitude.", "On my second evening at the shelter a man asked me to stop smiling. I thought about it all the way home, and he was right.", "The first says what the reader is supposed to feel. The second gives them something to think about, and it isn’t flattering, which is why we believe it."),
 ("Losing the election showed me that failure is a stepping stone to success.", "I lost by eleven votes. For a week I could tell you the names of nine people who, I was sure, had lied to me.", "The nine names are layer two: the reaction that nobody admits. The thought can start from there.")],
[("You announce that it changed everything.", "Name one thing you do differently, and how long it took."),
 ("You leave out the unflattering reaction.", "Put it back. It’s the most believable sentence you have."),
 ("The people you helped are scenery.", "Give one of them a sentence, a skill or an opinion that surprised you."),
 ("You explain the meaning before anything has happened.", "First the moment, then the thought. A reader can’t agree with a lesson they haven’t seen.")],
Try("Where does that come from?", 12, "Think of something small you always do, or never do, and that other people notice. Follow it back to the day it started.",
    ["Write the habit in one sentence, as it looks from outside.", "Write the day it comes from in six sentences, without a single feeling or lesson in them.", "Add the honest reaction you had then, even if it doesn’t look good.", "End with a sentence that begins: “I still…”"],
    "People notice that I always…", "trace a present habit of the writer back to the moment it comes from, with an honest reaction and no inflated lesson",
    ["The event is no bigger than it was.", "There’s a reaction I’d rather have left out.", "The last sentence is something I really do."]),
[("Which ending keeps its real size?", ["That day I learned that anything is possible.", "I still check the name twice, and I still get it wrong sometimes.", "From then on I was a completely different person."], 1, "It can be seen, it’s modest and it isn’t finished. That’s how change looks from inside."),
 ("You helped at a soup kitchen once. What’s worth writing about?", ["How grateful the people were", "How much you gave", "What you got wrong that afternoon"], 2, "What you got wrong shows you looking and thinking. The other two show you being admired.")],
["Write the same event as someone else who was in the room would tell it."],
[WORKED, CONN], ("authenticity", "reflection", "character"), "slower change emotion proportional helped props setback hollywood"),

L("openings", "Openings", "The first lines have one job: to make somebody want the next one.",
"""
A reader who opens your essay is polite but tired. They won’t throw it away after a weak first line. They’ll only start to read faster. A good opening makes them slow down.

Noise won’t do it. What slows people down is **a small question that they’d like to have answered.** “Forty-one is the number of noises I can tell apart” does it. So does “My mother has two ways of saying my name, and only one of them means dinner.” Neither is dramatic. Both leave something open.

## Four doors that work

1. **In the middle of something.** Somebody is already doing something, and the explanation can wait. *I’m holding the ladder, and my father is lying to a customer.*
2. **Something that was said**, if it was odd, funny or wrong. *“You can’t return a wedding dress twice,” I tell her.*
3. **A plain fact that only you would know.** *The third dryer sticks.*
4. **A statement you’ll have to defend.** *I’m good at losing arguments.*

## The second sentence matters more

This is where most openings die. The first line opens a door, and the second one shuts it with an explanation: *“The third dryer sticks. Ever since I was young, my family has owned a laundromat, which taught me many things.”*

Keep it open. Stay in the scene for two or three more sentences, and hand out the background in small pieces, one at a time, only when the reader needs it. *“The third dryer sticks, so you lift the door with your hip. My uncle does it while he’s on the phone. I still need both hands.”* Now we know about the uncle, the place and you, and nobody had to explain anything.

But be fair. By the end of the first paragraph the reader should know where they are and who’s talking. Mystery is a door. Confusion is a wall.

## Doors that are always locked

- “Webster’s dictionary defines courage as…”
- “Since the dawn of time, people have…”
- “As I look back on my life…”
- A quotation from somebody famous. The first voice on your page should be yours.
- An explosion that has nothing to do with the essay. If the first line is louder than all the others, the others look small.

## Write it last

You can’t write the right opening before you know what the essay is about. Put anything there for now. Later, look for the first sentence in your draft where something happens or somebody thinks. Very often it’s at the start of your second paragraph. Cut everything above it and see what you miss. Often it’s nothing.
""",
[("Ever since I was young, I have always been fascinated by how things work.", "The third dryer sticks, so you lift the door with your hip.", "The first line could stand on top of a thousand essays. The second could only stand on top of one, and it already contains a place, a habit and a body."),
 ("“Be the change you wish to see in the world.” This quote has always inspired me.", "The petition was my idea. By Thursday I hoped nobody else would sign it.", "Somebody else’s sentence tells us nothing about you. The second one makes us ask: what happened on Thursday?"),
 ("Have you ever wondered what it feels like to fail?", "I’ve been told to stop singing in three languages.", "A question to the reader usually gets the answer “no.” A surprising fact makes them ask one themselves.")],
[("You begin with your childhood.", "Begin on the day it matters. A half-sentence is enough for everything before."),
 ("You explain the scene right after opening it.", "Hold it for three sentences. Then give one piece of background."),
 ("The opening promises a different essay.", "Write down the question that your first line raises. If your essay never answers it, change the line."),
 ("You polish the first line for a week.", "Write the rest first. The first line gets easier when you know the last one.")],
Try("Four doors", 12, "Take one story of yours and open it four times, through four different doors. Then find out which one people want to walk through.",
    ["Write a first sentence in the middle of an action.", "Write one with something that was said, one with a plain fact that only you know, and one with a statement you’d have to defend.", "Read all four to somebody, or aloud to yourself. After which one do you want to ask something? Write the question down.", "Take that sentence and write the next three without answering the question yet."],
    "I’m holding…", "open a story so that a reader wants the next sentence, without explaining it at once",
    ["The opening I chose raises a question I can name.", "The next three sentences don’t answer it yet.", "A reader still knows where they are and who’s talking."]),
[("Which first line does its job best?", ["I am honored to apply to your prestigious institution.", "I’m good at losing arguments.", "Webster’s defines perseverance as persistence despite difficulty."], 1, "It’s plain, it’s a bit odd, and it has to be explained. You want the next sentence."),
 ("“The third dryer sticks.” What should come next?", ["“My family’s laundromat taught me responsibility.”", "“This essay will explain what I learned there.”", "“You lift the door with your hip. My uncle does it while he’s on the phone.”"], 2, "It stays in the scene and gives us the place, the uncle and the routine without explaining any of them."),
 ("When is the best time to write the opening?", ["Before anything else", "When you know how the essay ends", "Never, a title is enough"], 1, "Only then do you know which question it has to raise.")],
["Cover the first paragraph of your draft. Read from the second. Do you miss anything?", "Collect the first lines of five stories you like. What does each of them leave open?"],
[UNC("introductions", "Introductions", "What the first lines of any text have to do, and ways of finding them late."), WORKED], ("opening",), "opening open first start hook beginning problem image"),

L("narrative-development", "Narrative development", "A story moves when one thing causes the next. If you can only say “and then,” it stands still.",
"""
Here’s a test for any story. Say what happens and put a word between the events. If the word is **“and then”**, you have a list. If it’s **“but”** or **“so”**, you have a story.

*I joined the choir, and then I got a solo, and then we won.* Nothing pulls us along.

*I joined the choir, **but** I couldn’t hear my own voice in it. **So** I sang louder. **But** then nobody else could hear theirs.* We want to know how this ends, and it’s only a choir.

## The five beats

Not every essay needs all of these, and not in this order. But when a story feels flat, one of them is usually missing.

1. **What you wanted.** Small is fine: to be asked, to be left alone, to be right.
2. **What stood in the way.** It’s more interesting if part of it was you.
3. **What you did.** A choice, not a circumstance. Quiet choices count: staying, asking, not saying something.
4. **Where it turned.** Usually not when you won, but when you saw it differently.
5. **What’s different since.** Something you do now, shown in one line.

## Give the choice the most room

Look at how your words are spent. Many drafts use two thirds of the page to explain the situation and one sentence for what the writer did about it. Turn that around. The situation needs a few lines, the length of time it takes to say “Here’s where we are.” The rest belongs to you: what you tried, what went wrong, what you thought about it.

## Raise the price

Ask twice: “And why was that hard?” Then: “And what would have happened if I hadn’t?” Each answer raises what’s at stake, without any extra drama. The best stakes are personal. Nobody died if you didn’t call your cousin back. But you’d have had to sit across from him at New Year.

## Leave things out

A great deal happened. The story is the few things in it that lead to each other. If you can lift an event out and the rest still makes sense, it was there because it was true, and that isn’t reason enough.
""",
[("I started a tutoring program. We met every week. In the end, twelve students improved their grades.", "I started a tutoring program, but nobody came. So I sat in the library with a plate of my mother’s cookies and a sign that said “I don’t get chemistry either.”", "The first has results. The second has a problem, a choice and somebody we’d like to sit down with."),
 ("My family moved and I had to adapt to a new school.", "At my new school I answered every question with “I’m fine” for so long that the teacher wrote it on my report.", "A circumstance became something the writer did, and it had a consequence.")],
[("The background takes half a page.", "Give it three sentences and move the first event up."),
 ("Things happen to you, and you watch.", "Find the moment you decided something, even if you decided to stay. Put that in the middle."),
 ("The solution arrives by itself.", "Show the attempt that didn’t work. It makes the one that did believable."),
 ("Everything is told at the same speed.", "Slow down where you decided. Skip the weeks when nothing changed.")],
Try("But, so", 12, "Tell your story in seven sentences. Every sentence after the first has to begin with “But” or “So.”",
    ["Begin with what you wanted.", "Go on with But and So. If you need “And then,” leave that event out.", "Underline the sentence in which you decide something. If there is none, there’s something you haven’t told yet.", "Now write that one sentence out as a scene, in about 100 words."],
    "I wanted…", "tell a chain of events in which each one causes the next, with a decision by the writer at its center",
    ["No “and then” is left.", "I do something in it that I could have left undone.", "Something doesn’t work the first time."]),
[("Which version is a story?", ["We practiced, and then we performed, and then we won.", "We practiced, but the pianist left, so I learned the left hand in nine days.", "Practice, performance and success taught me a lot."], 1, "“But” and “so” mean that things cause each other. “And then” makes a calendar, and a row of nouns is a summary."),
 ("Where do most of the words belong?", ["The situation you were in", "What you did, tried and thought", "The success at the end"], 1, "The situation could have happened to anybody. What you did about it is yours.")],
["Draw your story as a line that goes up and down. Where does it stay flat? Cut there.", "Tell the story to somebody in one minute. What did you leave out without noticing? It can probably go."],
[CONN, WORKED], ("structure", "narrative"), "narrative arc stakes turning conflict setback resolution"),

L("reflection", "Reflection", "What happened is the smaller half. The larger one is what you make of it, and it must not be what everybody would.",
"""
Two people can miss the same bus and write completely different essays. The bus is the same. The difference is what each of them thinks while it drives away. That’s reflection, and it’s the part of the essay that only you can supply.

## Throw away the first three

Ask yourself what an experience taught you, and your head will hand you something at once: *Hard work pays off. Never give up. Family comes first.* All of it is true. But it’s the thought that lies on top, and it lies on top for everybody.

So write down five answers. Cross out the first three. The fourth and fifth usually hurt a little or make you smile, and those are signs that you’ve arrived somewhere.

## Go down the ladder

Take one moment and ask in this order:

1. What happened?
2. What did I feel? The second feeling, not the one I’d admit first.
3. Why did I react that way and not another?
4. What had I believed before, without noticing it?
5. What do I see differently now, and where does it still not work?

Most drafts stop at two. A reader leans forward at four.

Here’s somebody going down. *I translated the doctor’s words for my mother, and I made them softer.* Second feeling? *I liked it. I was the one who knew.* What had I believed? *That protecting somebody means keeping things from them.* And now? *I tell her everything, and some evenings I wish I didn’t.* That last sentence can’t be guessed from the first one. That’s what you’re after.

## Say it next to the moment

A thought is strongest close to what caused it. If all of your thinking sits in the last paragraph, take a sentence from there and put it where it first crossed your mind. Then the reader watches you think, and doesn’t just get the result.

## Leave the edges on

You’re allowed not to know. “I still can’t say whether I was right” is a stronger sentence than most conclusions, provided that it’s true. An essay needs movement. It doesn’t need an answer.
""",
[("This experience taught me the importance of communication.", "I had always thought that translating meant finding the right word. That afternoon I found it, and didn’t say it.", "The lesson everybody would expect is gone. In its place stands something the writer did, and it raises a question about them."),
 ("Through this challenge I learned to believe in myself and never give up.", "I didn’t learn to be brave. I learned that I can be scared for twenty minutes, and that it’s over after that.", "It corrects the expected lesson and replaces it with one that has a size.")],
[("The lesson comes in one sentence at the end.", "Spread it out. Put a doubt or a guess next to the moment that caused it."),
 ("The lesson would fit any essay.", "Add what you believed before. The distance between the two is the interesting part."),
 ("You explain what the scene has already shown.", "Say only what a camera couldn’t have recorded."),
 ("You’ve understood everything.", "Admit one thing that’s still open.")],
Try("Cross out the first three", 12, "What did this teach you? Write five answers, cross out the first three, and see what you’re left with.",
    ["Choose one moment and write it in two sentences.", "Write down five things it taught you. Fast, without thinking.", "Cross out the first three. They belong to everybody.", "Take one of the two that are left and write 100 words: what I believed before, what didn’t fit, what I think now, what I still don’t know."],
    "Before that day I would have said that…", "think on the page about one moment: what the writer believed before, what didn’t fit, what they think now, what is still open",
    ["A stranger couldn’t have guessed it from the topic.", "I say what I believed before.", "Something is still open."]),
[("Which one is a reflection that only this writer could have written?", ["I realized that every cloud has a silver lining.", "I realized that I had been polite to him for a year because I was afraid of him.", "I realized the value of diversity."], 1, "It’s about one person, it isn’t comfortable, and nobody could have predicted it."),
 ("Where does a thought work best?", ["Right beside the moment that set it off", "All together in the last paragraph", "In the first sentence, so that the reader knows what to expect"], 0, "There the reader can follow it. At the end they can only take note of it.")],
["Find the sentence in your draft that begins with “I learned” or “I realized.” Delete those words. Does the rest still say something?", "Write a letter of three sentences to yourself on the day before it happened. What wouldn’t you have believed?"],
[YALE], ("reflection",), "reflection insight deeper lesson question surprising"),

L("voice-authenticity", "Voice and authenticity", "Your voice is what’s left when you stop trying to sound like somebody who gets admitted.",
"""
Think of a friend who tells good stories. You’d recognize them from a voice message with the name cut off: the words they always use, where they pause, what they find funny. That’s voice. You’ve got one too. It usually disappears at the moment you open a document and call it “essay.”

## Talk first, write afterwards

This is the quickest way to get it back.

1. Choose one real person who’d like to hear the story. Not “the admissions committee.”
2. Record yourself telling it to them, two or three minutes, without notes.
3. Listen, and write down word for word the three sentences that sound most like you.
4. Build the paragraph around those three.

You’ll notice two things. You use shorter words when you speak. And you say things you’d never have dared to write, because they seemed too simple. Those are often the best ones.

## Your best clothes, but your own

Speaking isn’t the same as writing. Nobody wants the “um” and the “like.” Aim for **you on a good day**: clear, awake, a bit more precise than usual. If a sentence would make your best friend say “Since when do you talk like that?” then change it. If it would make them say “That’s so you,” keep it, also when it isn’t perfect.

## What drowns a voice

- **Borrowed words.** *Plethora, myriad, facilitate, utilize.* You don’t say them. Say *many*, *help*, *use*.
- **Speech for an audience.** *I firmly believe that… It is with great enthusiasm…* That’s how people talk when they want something.
- **Constant politeness.** If every sentence is balanced and nice, nobody’s home. Let one be blunt.
- **Forced jokes.** If you’re funny, it’ll show. If you aren’t, be exact. Exact people are good company.

## Your view is part of your voice

How you put things is one half of a voice. What you notice is the other half. Two people wait at the same clinic. One sees the clock. The other sees that the receptionist has two voices, one for the phone and one for the people in front of her. You’d know the second one again. So when a passage sounds like nobody, don’t change the words first. Ask what *you* saw there that the person next to you missed.

If English isn’t your first language, the same goes for you, only more so. A plain sentence that’s yours beats a polished one that isn’t, and an unusual turn of phrase can be the most alive thing on the page. Fix what’s unclear. Leave what’s yours.
""",
[("I possess a profound appreciation for the intricate art of culinary preparation.", "I cook when I’m angry. My brother can tell from the garlic.", "Nobody has a profound appreciation out loud. The second voice is funny, exact and belongs to one person."),
 ("Throughout my academic journey, I have cultivated strong leadership abilities.", "I’m the one who gets asked to book the room, and by now I’ve got opinions about rooms.", "It’s small and a bit dry, and we’d know this person again.")],
[("You write for “the committee.”", "Write to one person. You can take their name out later."),
 ("You reach for the bigger word.", "Take the one you’d use on the phone."),
 ("You copy the sound of a sample essay.", "Close it. Record yourself instead."),
 ("Five people have improved your sentences.", "Go back to your version and take over their questions, not their words.")],
Try("Say it to one person", 15, "Tell your story aloud to somebody who’d enjoy it, and then write down what you really said.",
    ["Write the name of the person at the top.", "Talk for two minutes. Use your phone to record it.", "Write down the three sentences that sound most like you, word for word.", "Build a paragraph of about 120 words around them, and change as little as you can."],
    "Okay, so you know how I always…", "sound like one particular person telling something to somebody they know, in words they would really use",
    ["I’d say every sentence of it out loud.", "My friends would recognize me.", "There’s something in it that I noticed and others wouldn’t have."]),
[("Which sentence sounds like a person?", ["I am deeply passionate about facilitating positive change.", "I’ve always wanted the window seat, and I’ve never once asked for it.", "My multifaceted experiences have shaped my worldview."], 1, "You can hear somebody. It’s an ordinary thing to say, and it tells you a lot."),
 ("A friend says a sentence is “a bit weird, but so you.” What do you do?", ["Replace it with something more formal", "Keep it", "Explain it in the next sentence"], 1, "That’s the best compliment an essay sentence can get.")],
["Read your draft aloud and mark every word you’ve never said out loud.", "Ask somebody to read you two of your paragraphs. Which one do they read more easily?"],
[MIT_VOICE, UNC("reading-aloud", "Reading Aloud", "How to hear what your eyes no longer see.")], ("voice", "authenticity"), "voice tone sound aloud talk speech natural"),

L("structure", "Structure", "The same moments in a different order make a different essay. Try several before you choose.",
"""
School teaches one structure: introduction, three points, conclusion. It’s useful for a report. For a personal essay it’s the wrong tool, because it tells the reader at the top what they’ll find at the bottom.

You have other shapes. Which one fits depends on what you’ve got on the table.

## Five shapes

- **One moment, opened up.** You stay in one scene, step out of it to explain, and come back seeing more. Good when you have one strong hour.
- **Before and after.** You were sure of something, something got in the way, and you do it differently now. Good when there was a real change.
- **Small pieces, one thread.** Three or four short scenes that look unrelated, held together by one object, habit or question. Good when nothing big happened, and the interesting part is how you connect things.
- **A question you keep chasing.** Something puzzled you, you went after it, and it got bigger. Good for people who look things up at night.
- **Two worlds.** You belong to two places that don’t know each other, and you’re the one who goes back and forth.

## How to choose

Write each of your moments on a slip of paper and lay them out. Move them around. With your fingers, not in your head. For each order, write only the first and the last line. Then ask: **could a reader guess the last line from the first?** If they could, try another order. You want an ending that surprises and then seems obvious.

## If you take the thread

It’s the shape with the biggest risk, because three nice scenes can remain three nice scenes. Two rules help.

1. Every piece shows a different side of you. If two pieces show that you’re patient, cut one.
2. The last piece changes how we read the first. An essay about six keys on a ring isn’t about keys. It ends with the one that doesn’t open anything any more, and suddenly we understand why you carry all the others.

## One job each

Whatever the shape, give every paragraph a job that you can name in five words: *shows how the machine works; I make it worse; what I believed about help.* If two have the same job, one of them goes. If one has two jobs, it’s two paragraphs. When all the jobs together read like a small story of their own, you’ve got your structure.
""",
[("Paragraph 1: my three greatest strengths. Paragraph 2: leadership. Paragraph 3: creativity. Paragraph 4: empathy.", "Paragraph 1: I hold the ladder. Paragraph 2: what my father tells the customer. Paragraph 3: the one I had to tell myself. Paragraph 4: the ladder again, and I’m the one on it.", "The first is a filing cabinet. In the second every paragraph needs the one before it, and the ladder means something else by the end."),
 ("I collect stamps, I play the cello and I volunteer. These experiences made me who I am.", "I keep things that other people have licked, blown into or cried on.", "The second line finds what the three have in common, and it’s a line no one else will write.")],
[("You write the five-paragraph essay from school.", "Start in the middle of something. Nobody needs an announcement."),
 ("You choose the shape first and squeeze your life into it.", "Lay out what you have, and see which shape it’s already making."),
 ("The pieces of the thread all say the same.", "Name the side of you that each one shows. Cut the doubles."),
 ("You keep to the calendar because it happened that way.", "Start at the turn and go back. A reader can follow a jump if you give them a signpost of three words.")],
Try("Three maps", 15, "Lay the same moments out in three different orders and find out which one ends where you didn’t expect.",
    ["Write down five to eight moments, a few words each.", "Order them by time. Then start at the turning point. Then let one object, habit or question lead through them.", "For each order write the first line and the last line.", "Take the one whose last line you couldn’t have guessed, and give each of its paragraphs a job in five words."],
    "First line: …", "sketch an order for the essay in which every paragraph has its own job and the ending can’t be guessed from the beginning",
    ["I tried an order that isn’t the calendar.", "Every paragraph has a different job.", "The last line changes something about the first."]),
[("You have four small scenes and no big event. Which shape fits?", ["Before and after", "Small pieces, one thread", "None, you need a bigger event"], 1, "It’s made for that. The thread does the work that a plot does elsewhere."),
 ("What’s wrong with an essay whose ending a reader can guess?", ["Nothing, it’s clear", "It isn’t formal enough", "Nothing changes while they read it"], 2, "If the end was there at the beginning, the middle was only filling.")],
["Write the job of every paragraph of your draft on a slip of paper. Mix them. Is there a better order?", "Take an essay that worked, from the links below, and write down its jobs."],
[WORKED, UNC("reorganizing-drafts", "Reorganizing Drafts", "Ways of taking a draft apart and putting it together again.")], ("structure",), "structure montage thread order paragraph organize outline"),

L("endings", "Endings", "Stop where the reader still wants something. The last lines echo longer than any others.",
"""
When people run out of story they start to explain it. *In conclusion, this experience taught me…* The reader had just understood it by themselves, and now they’re told once more, a little slower.

A good ending trusts them. It gives them one last thing to look at, and then it lets go.

## Five ways to land

1. **Come back to something.** The dryer, the ladder, the sentence from the first line, only now it means something else. This is the most reliable one, because the essay itself has done the preparation.
2. **Something you do now.** One small, ordinary action that you wouldn’t have done before. *I leave the third dryer for people who don’t know yet.*
3. **A line that somebody says**, if it leaves more open than it closes.
4. **A question that’s bigger than the first one.** Good if you’ve been chasing something.
5. **A small thing you see.** The light goes off in the shop. Somebody has left a glove.

What they share: they can be seen or heard, and they stand on their own. No sentence after them explains why they’re there.

## Surprising, and then obvious

The best endings do two things at once. You didn’t see them coming, and as soon as they’re there, you feel that it couldn’t have ended otherwise. For the second part you have to prepare it: whatever the last image is, it must have appeared before, once, casually, as if it didn’t matter. Go back and plant it.

## What spoils a landing

- **The moral.** “And that is why it’s important to…”
- **The announcement.** “Now, as I prepare to enter college…”
- **The brochure.** “…and I can’t wait to bring this to your campus.”
- **The jump.** Your essay was about bread, and in the last line you want to cure cancer.
- **The great words**: forever, truly, destiny, journey.

## How to find it

Don’t write an ending. Write the last scene, then stop at different points: after the action, after what’s said, after what you see. Read each version aloud and be quiet for three seconds. If you want to say something in those three seconds, the ending is still talking. If you want to stay a moment, leave it alone.
""",
[("In conclusion, working at the laundromat taught me valuable lessons that I will carry with me forever.", "Last week a boy was fighting with the third dryer. I waited to see whether he’d find the trick. He used his hip.", "No lesson is named. We understand what has been handed on, and we understand it ourselves."),
 ("And that is how I learned that it’s okay to ask for help.", "“Can you hold the ladder?” I said.", "It’s the first time in the whole essay that the writer asks for something. Nobody has to point it out.")],
[("The last paragraph sums up the essay.", "Cover it with your hand. If nothing’s missing, it goes."),
 ("The ending is about college.", "They know that you’re applying. End with your story."),
 ("You end on a quotation.", "Your own last word is worth more."),
 ("The last image comes from nowhere.", "Let it appear once near the beginning, in passing.")],
Try("Stop earlier", 10, "Write the last scene of your essay and stop it at three different places.",
    ["Write the scene in about 80 words. Don’t explain anything.", "Make three endings of at most two sentences: one stops after an action, one after something that’s said, one after something you see.", "Read each aloud and count to three before you go on. Which one would you like to stay in?", "Look for something near the beginning of your essay that could appear here again."],
    "The last time I…", "close the essay on something that can be seen or heard, with no lesson and no summary",
    ["There’s no “I learned,” no “now I know,” no “in the end.”", "Something from the beginning comes back.", "I’d want to be quiet for a moment after it."]),
[("Your essay about your grandfather’s chessboard needs a last line. Which one lands?", ["Chess taught me that life is all about strategy.", "I set up the pieces. He’s white, as always. I leave his first move to him.", "I will bring this strategic mindset to your campus."], 1, "You see it, and you understand something about both of them that nobody says."),
 ("An ending should feel…", ["surprising and then obvious", "like a summary of the main points", "as big as possible"], 0, "Surprising, because the reader didn’t expect it. Obvious, because you prepared it.")],
["Delete the last sentence of your draft. Then the one before. Stop when something hurts.", "Write down what your first paragraph contains: things, people, sentences. Which of them could close the essay?"],
[UNC("conclusions", "Conclusions", "What to avoid at the end of a text, and what to try."), WORKED], ("ending",), "ending end closure conclusion return moral resolution"),

L("revision-ps", "Revising the personal statement", "Go from large to small. Polishing sentences that will be cut is how good evenings are lost.",
"""
The first draft is you telling yourself the story. Revising is telling it to somebody else. The two are different jobs, so put a night between them. After a night you read like a stranger, and that’s the one thing you can’t do right away.

Then go through it four times. Each time you ask **one question only**, and you leave everything else alone, also when it itches.

## First reading: what is it about?

Read it once, without a pen. Close it. Write one sentence of at most fifteen words: *This essay shows that I…* If you can’t, the essay doesn’t know it yet either. If your sentence says something else than you intended, believe the sentence.

## Second reading: is everything in its place?

Write the job of each paragraph in the margin, in five words. Then look only at the jobs.

- Does one appear twice? Join them.
- Is one missing? Often it’s the moment you decided something, or the reaction you’d rather not tell.
- Where is the most important moment? Count the words you’ve given it. It should be among your longest passages. Often it’s the shortest.

This is the time for scissors. Move paragraphs, cut them, begin later.

## Third reading: do I believe it?

Read as somebody who doesn’t know you and has seen a lot. Put a question mark at every sentence that wants something from you: *I am passionate, I made a difference, it changed my life.* For each one, either show it or let it go.

## Fourth reading: how does it sound?

Now aloud, slowly. Mark where you stumble, where you run out of breath, where you hear somebody else. Only now do words, commas and rhythm get their turn. Last of all comes spelling. Read backwards, sentence by sentence, so that the story can’t carry you along.

## Showing it to others

Ask one or two people. Not seven. And don’t ask “Is it good?” They’ll say yes. Ask questions that they can answer:

- What do you know about me now that you didn’t before?
- Where did you get bored?
- Which sentence do you still remember?

If they tell you how to write a sentence, thank them, and write your own. Take their question, leave their words.

## When it’s finished

When you’re changing words back to what they were yesterday. When the fifteen-word sentence from the first reading is true. When you’d be glad to be asked about any line of it.
""",
[("Draft 1 → Draft 2: “very important” becomes “crucial,” and two commas move.", "Draft 1 → Draft 2: the first two paragraphs are gone, and the afternoon in the workshop has grown from 40 to 160 words.", "The first writer has polished. The second has revised."),
 ("“Can you check if my essay is good?”", "“After which paragraph would you have stopped reading, if you didn’t know me?”", "The second question gets an answer you can use.")],
[("You start with commas.", "Commas come last. The paragraph might not even stay."),
 ("You answer all the advice you get.", "Look for the one place that two people stumbled over."),
 ("You never cut anything you like.", "Move it to a page called “later.” You’ll be braver when it isn’t gone."),
 ("You revise until it’s smooth.", "Stop while it still sounds like you.")],
Try("Fifteen words", 10, "Say in fifteen words what your essay shows about you. Then find out whether your draft agrees.",
    ["Read your draft once, without a pen, and close it.", "Write one sentence of at most fifteen words: “This essay shows that I…”", "Open the draft again. Write down its three most important sentences. Do they show that?", "Write the passage that’s missing or too short, in about 100 words."],
    "This essay shows that I…", "write the passage that a draft is still missing, so that the essay shows what it is meant to show",
    ["The fifteen words aren’t a proverb.", "I found the place where the draft says something else.", "The new passage is a moment or a thought, and not an explanation."]),
[("In which order do you revise?", ["Spelling, sentences, structure", "Meaning, structure, truth, sound, spelling", "From the first line to the last"], 1, "Large things first. Otherwise you polish what you’re about to cut."),
 ("Which question gets you a useful answer?", ["Is it good?", "What do you know about me now that you didn’t before?", "Can you fix it?"], 1, "It tells you what arrived. That’s the only thing you can’t find out alone.")],
["Print the draft, or open it on another device. You’ll see different things.", "Give your essay to somebody for one minute, take it away, and ask what it was about."],
[UNC("revising-drafts", "Revising Drafts", "Why revising is more than correcting, and where to begin."), UNC("editing-and-proofreading", "Editing and Proofreading", "For the very last round."), MIT_PLAN], ("structure", "voice"), "revision fresh eyes review proofread miss strong"),
]
