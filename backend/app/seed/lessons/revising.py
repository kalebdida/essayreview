"""The lessons about revising a draft."""
from .form import FLOW, L, MIT_PLAN, MIT_VOICE, Try, UNC, WORKED

REVISIONS = ("MIT: My MIT Essay Revisions", "https://mitadmissions.org/blogs/entry/my-mit-essay-revisions/", "A student lays out how their own application essays changed along the way.")
YALE_AI = ("Yale: AI Policy", "https://admissions.yale.edu/ai-policy", "What one college allows and what it calls fraud.")
BROWN = ("Brown: Integrity in the Application Process", "https://admission.brown.edu/apply/how-apply/integrity-application-process", "Another college, and a much stricter rule. Compare the two.")
FRAUD = ("Common App: Fraud Policy", "https://www.commonapp.org/fraud-policy", "What you confirm when you send your application.")

LESSONS = [
L("finding-weak-passages", "Finding weak passages", "Before you repair anything, find the three places where a reader’s eyes would slide off.",
"""
You can’t see your own weak passages by looking at them for a long time. You know what you meant, so your head fills in what isn’t there. You need tricks that take this knowledge away from you.

## Five ways to find them

1. **Read it aloud, and mark with a pencil.** Every place where you stumble, speed up or change your voice gets a mark. Don’t stop to fix it.
2. **Cover it up.** Put your hand over a paragraph and read on after it. Do you miss anything? If not, neither does anybody else.
3. **Three colors.** Mark scenes, thoughts and claims. A claim is everything we have to take your word for: *I’m resilient. It was an amazing time.* Where there’s a lot of the third color, it’s weak. Where one color runs on for half a page, it’s long.
4. **The classmate.** Could this sentence stand in the essay of the person next to you? Mark it.
5. **A stranger with a pencil.** Ask somebody: “Draw a line where you’d start to skim.” That’s all they have to do. No advice.

## Now ask why

A mark isn’t a diagnosis yet. Weak passages have one of four illnesses, and each needs a different medicine.

- **It says nothing new.** The reader already knows. → Cut it.
- **It’s too general.** There’s something there, but you can’t see it. → Climb down: which one, how many, what was said?
- **It’s in the wrong place.** Good, but too early, or the reader is waiting for something else. → Move it.
- **It isn’t true.** You wrote it because it’s what one writes. → Ask yourself what was really the case.

The last one is the most common and is hardly ever noticed. You can recognize it by the fact that you’ve polished the sentence six times and it still doesn’t please you.

## Three, not thirty

Take the three worst. If you repair these, half of the small marks disappear by themselves, because they were only there due to the big ones. Then do it all over again.

And look for the opposite, too: **the best sentence you have.** Everything else has to stand up next to it. If a paragraph makes you feel sorry for that sentence, you know what to do.
""",
[("“This paragraph feels off. I’ll try some better words.”", "“This paragraph feels off. If I cover it, nothing’s missing. The story is already told in the one before.”", "The first is a guess. The second is a diagnosis, and the treatment is clear: out."),
 ("I was always there for my team, no matter what.", "When our goalie was sick, I stood in for a week. I let in nineteen.", "Illness: too general. Medicine: which time, how long, how many?"),
 ("I felt nothing but gratitude toward him.", "I was grateful, and I was glad when he left.", "Illness: not quite true. Once the second half is in, the first becomes believable.")],
[("You start repairing at the first mark.", "Go through the whole text first. The third paragraph may explain the first."),
 ("You believe every sentence has to shine.", "Some only have to carry you across. They may be plain."),
 ("You only ask people who love you.", "Add one who doesn’t know you. They’ll skim sooner."),
 ("You treat every illness with better words.", "Three out of four need cutting, moving or the truth.")],
Try("The skim line", 10, "Find the one place in your draft where a stranger would start to skim, and give it the right medicine.",
    ["Read your draft aloud and make a mark wherever something isn’t right.", "Choose the worst place. Which illness is it: nothing new, too general, wrong place, not quite true?", "Write it down: “This passage is weak because…”", "Now write the passage new, in at most 100 words. Or write what connects the two paragraphs around it once it’s gone."],
    "", "replace the weakest passage of a draft with something the reader could not have guessed",
    ["I know which of the four illnesses it was.", "The new passage tells the reader something new.", "It can stand next to my best sentence."]),
[("You cover a paragraph and miss nothing. What does that mean?", ["It’s well integrated", "It can probably go", "It needs better words"], 1, "What nobody misses doesn’t need to be repaired."),
 ("You’ve rewritten a sentence six times and still don’t like it. What’s the likely reason?", ["You’re missing the right word", "It isn’t quite true", "It’s too short"], 1, "Ask yourself what was really the case. Then it’s often there in one go.")],
["Change the font and read your essay again. It’s surprising how much you notice.", "Write a number from 1 to 5 next to each paragraph: how much would I miss it?"],
[UNC("revising-drafts", "Revising Drafts", "Looking at a draft again as if somebody else had written it."), REVISIONS], ("structure", "specificity"), "miss classmate sign nothing lost generic claim proof"),

L("cutting-words", "Cutting words", "From 812 to 650, without anybody noticing that something’s missing.",
"""
Most people begin at the bottom: a *very* here, a *really* there. After an hour they’ve saved eleven words, and the text has holes in it. Start at the top, where a single decision brings eighty.

## In this order

1. **A whole paragraph (60 to 120 words).** Which one would nobody ask about? Often it’s the first, because you were still warming up. Often it’s the second example that proves the same as the first.
2. **The run-ups and the summaries (30 to 60).** The first sentence of a paragraph announces it, and the last one repeats it. Read each paragraph without them.
3. **Everything between two moments (20 to 50).** The journey, the preparation, how it came about that… Put *By March* in its place.
4. **Sentences that say it twice (20 to 40).** You found the right picture and left the earlier attempt next to it.
5. **Only now, single words (10 to 30).** Twins, run-ups, *that*, *very*, *in order to*.

You’ll rarely have to go as far as five.

## The last twenty

You’re at 671. Now small change counts.

- *I have, it is, did not* → *I’ve, it’s, didn’t*: one word each, and it sounds more like you.
- *in order to* → *to*. *due to the fact that* → *because*. *at that point in time* → *then*.
- Two adjectives → the better one.
- *The house that belonged to my uncle* → *my uncle’s house.*
- *She told me that she…* → *She said she…*

## Don’t throw anything away

Make a second page and call it “Later.” Everything you cut goes there. It’s a trick you play on yourself: you’re braver when it isn’t gone. Hardly anybody ever fetches anything back.

## What you don’t touch

The decision. The odd detail. The thought that surprised you. If you’re tempted to save there because they’re so nice and long, something else in the text is taking up their room. Find that.

When you’ve got there, read it aloud once more. Cutting leaves sharp edges. Sometimes you need two words back.
""",
[("Growing up, I had always been a person who was very interested in the way that things were put together, and so I spent a lot of my time taking apart things around the house.", "At nine I took the doorbell apart. For a year, people had to knock.", "Thirty-five words became fourteen, and there’s more in them: an age, a doorbell, a consequence."),
 ("I was able to come to an understanding of the fact that she had not been angry with me.", "She hadn’t been angry with me.", "Nineteen words become six. The understanding is in there."),
 ("812 words → 798, after an hour with “very” and “really.”", "812 words → 655, after cutting the first paragraph and the second example.", "The big decisions are quicker, and they hurt less than you’d think.")],
[("You take a little from everywhere.", "Take a lot from one place."),
 ("You cut what’s special and keep the explanation.", "The other way around. Explanations can always be shorter."),
 ("You leave out small words until it sounds like a telegram.", "Read it aloud. If you’d never talk like that, put them back."),
 ("You fill it up to exactly 650.", "If it’s finished at 580, it’s finished.")],
Try("Eighty in one go", 10, "Cut your draft by a fifth in ten minutes, with at most five cuts.",
    ["Copy your draft or one long passage. The copy is the one you cut.", "Find the paragraph that nobody would ask about. Out.", "Take away the first and last sentence of every other paragraph. Put back only those that are missed.", "Put the new version here, or its most difficult passage. Does it still hold?"],
    "", "hold together after a large cut, with the decision, the odd detail and the thought still in it",
    ["I needed five cuts or fewer.", "The decision and the odd detail are still there.", "Read aloud, there’s no hole."]),
[("You need to lose 160 words. Where do you start?", ["With “very” and “really”", "With a paragraph that nobody would ask about", "With a smaller font"], 1, "One decision, and half of it’s done."),
 ("What do you cut last?", ["The summary at the end of the paragraph", "The way there", "The odd detail"], 2, "It’s what the reader will still know tomorrow.")],
["Cut your essay to 250 words, just as an experiment. What’s left is its core.", "Let somebody else cut 50 words. Compare: did you want to keep the same things?"],
[UNC("conciseness-handout", "Writing Concisely", "For the last twenty words."), REVISIONS], ("concision", "structure"), "cut words limit unnecessary miss weight"),

L("strengthening-paragraphs", "Strengthening paragraphs", "A paragraph’s one step. The reader should be standing somewhere else after it.",
"""
Put your finger on any paragraph in your draft and ask: **what does the reader know or feel afterwards that they didn’t before?** If you’ve got an answer in five words, it’s a paragraph. If you need “and,” it’s two. If you don’t find one, it’s a heap.

## Three places to look at

**The first sentence** opens the door. It shouldn’t announce (*Another important experience was…*). It should already be inside: *The second time, I brought my own chair.*

**The middle** is where something changes. That needs at least one thing you could see or hear, and one thing that only you know. If the middle consists of claims, the paragraph is hollow, however well it begins.

**The last sentence** has the best seat in the house, because there’s a white line after it. Whatever’s there echoes. Most drafts put a summary in it: *This showed me how important teamwork is.* Take it out and look at what’s now at the end. It’s almost always better: *Nobody had touched the cake.*

## Repairing one, step by step

> *Another experience that shaped me was my job at the bakery. I worked there every weekend and learned a lot about responsibility. I had to get up very early, which was hard at first. My boss was strict but fair. In the end, this job taught me discipline.*

1. *Job:* what’s it for? “I start wanting to be good at it.” Not: “I had a job.”
2. *First and last sentence:* out.
3. *Middle:* which morning? What did the boss do that was strict and fair?
4. *The best thing goes last.*

> *My boss weighs every roll. If one’s five grams short, it lies next to my jacket at the end of the shift, and I have to eat it on the way home. In October there were nine. Last Sunday I got to my jacket and there was nothing there. I was almost disappointed.*

It’s got the same job, the same boss and the same lesson. But now somebody’s hungry, and it’s October, and then it’s Sunday.

## Long and short

If you step back and look at your essay from across the room, it should have a pattern: thick, thin, thick. A single line standing on its own needs a good reason. If it’s got one, nothing’s stronger.
""",
[("Another important experience that taught me responsibility was babysitting.", "At eight o’clock he asked me who’d wake him up tomorrow.", "Straight into it. Responsibility is in the question already."),
 ("…and that’s how I learned that teamwork is the key to success.", "…and nobody had touched the cake.", "The last place in the paragraph belongs to something that echoes.")],
[("The paragraph begins with an announcement.", "Delete the first sentence and see whether the second is a better beginning. It often is."),
 ("Two things happen in it.", "Two paragraphs. Or one of the two can go."),
 ("It only consists of claims.", "One morning. One sentence that was said."),
 ("It ends with its lesson.", "Cover the last sentence. What’s now at the end?")],
Try("A job in five words", 12, "Take the paragraph that you like least and build it new around a single job.",
    ["Write down its job in five words: after it the reader knows or feels that…", "Cross out the first and the last sentence.", "Is there something in the middle that can be seen, and something that only you know? If not, get it.", "Write it new, in about 100 words. The best thing goes last."],
    "", "be a single step: start inside the matter, change something in the middle and end on its strongest detail",
    ["I can name its job in five words.", "It doesn’t announce anything.", "The last sentence isn’t a lesson."]),
[("Where does the strongest sentence of a paragraph belong?", ["In the middle, where it’s safe", "At the end, before the white line", "Anywhere"], 1, "It has got time to echo there."),
 ("What do you do with a paragraph that starts “Another experience that shaped me was…”?", ["Replace “another” with “a further”", "Delete the sentence and begin with what happened", "Leave it, it’s a transition"], 1, "The reader notices by themselves that it’s another experience.")],
["Read only the last sentences of your paragraphs, one after the other. Which one echoes?", "Take a paragraph and turn it around, from the last sentence to the first. Sometimes that’s the better one."],
[UNC("paragraphs", "Paragraphs", "What holds a paragraph together, step by step."), WORKED], ("structure", "specificity"), "paragraph job topic sentences expand first"),

L("improving-transitions", "Repairing the seams", "If two paragraphs don’t fit together, it’s rarely the fault of the word between them.",
"""
You read your draft and it jolts. The obvious thing is to put in a *However* or a *Moreover*. Wait. A jolt usually means that something’s in the wrong order, or that a thought’s missing. Glue won’t help with either.

## Make a map first

Write in the margin what each paragraph does, in five words. Then copy only these lines onto an empty page, one under the other. This is your essay without its clothes. Now ask after each line: **“Why does this one come next?”**

- “Because of that.” Good.
- “But then…” Good.
- “Much later…” Good, needs a signpost.
- “And also…” That’s where it jolts. The paragraph is there because it was left over.

## Then the seams

Read only pairs: the last sentence of one paragraph, the first of the next. Nothing else. You’ll hear at once where the step is too big.

Four repairs, in this order:

1. **Move it.** Does the paragraph fit better somewhere else? Try it before you write a single word.
2. **Cut it.** If it doesn’t fit anywhere, it may be a different essay.
3. **Find the missing thought.** Between *I hated the choir* and *I took over the choir* something happened. Tell us. One sentence can be enough: *Then the piano fell silent, and nobody looked at anybody but me.*
4. **Hand something over.** A word, a thing, a person from the last sentence appears in the next one.

## A seam, repaired

> *…I handed in the keys and thought I’d never go back.*
> *Furthermore, I volunteer at the same shelter every Saturday.*

What’s missing is the reason. Why did they go back? It’s the most interesting question in the whole essay, and the *Furthermore* is lying on top of it.

> *…I handed in the keys and thought I’d never go back.*
> *I’d forgotten the dog. He hadn’t forgotten me.*

## How you know that it’s done

Give somebody your paragraphs as separate slips of paper, mixed up. If they can put them in order, the order carries itself. If they put them in a different one, have a good look. Maybe theirs is better.
""",
[("I quit the orchestra. Moreover, I now lead it.", "I quit the orchestra. In March the conductor called: could I turn the pages, just for one evening?", "There was a phone call missing, not a linking word."),
 ("On the other hand, my grandmother is also important to me.", "The only person who’d asked how the game ended was my grandmother.", "The game from the paragraph before leads to her. It’s no longer a list."),
 ("After this experience, I had another experience at my summer job.", "At my summer job, there was nobody to blame it on.", "“It” reaches back, and the new sentence goes on. That’s a seam.")],
[("You start with the linking words.", "Start with the order. After that you’ll hardly need any."),
 ("You explain the jump.", "Close it, or make it bigger, so that it’s clearly intended."),
 ("A paragraph fits nowhere.", "It goes to “Later.”"),
 ("You repeat the end of the last paragraph at the start of the next.", "Hand over one word. Not the whole sentence.")],
Try("The missing step", 12, "Find the seam in your draft where it jolts most, and write what happened in between.",
    ["Write down each paragraph’s job in five words. Mark the places where only “and also” would fit.", "Copy the worst seam: the last sentence before it, the first after it.", "Why does the second come after the first? Write the honest answer in two or three sentences.", "Now write the seam new, with the missing step in it or with something that’s handed over."],
    "", "close the gap between two paragraphs with the step that was missing, or with something handed over from one to the other",
    ["I’ve tried another order first.", "There’s no “furthermore” or “moreover.”", "The reader learns something at the seam that they didn’t know."]),
[("Two paragraphs jolt. What do you check first?", ["Whether “however” would fit", "Whether they’re in the right order and whether a step is missing", "Whether they’re the same length"], 1, "The word between them is the last thing to look at."),
 ("“Why does this one come next?” Which answer is a warning?", ["“Because of that.”", "“But then…”", "“And also…”"], 2, "Then it’s only standing in a line and doesn’t lead anywhere.")],
["Cut your essay into slips of paper, mix them, and give them to somebody.", "Delete all linking words at the beginnings of your paragraphs. Which one do you miss?"],
[UNC("reorganizing-drafts", "Reorganizing Drafts", "How to make a map of what you’ve already written."), FLOW], ("structure", "narrative"), "transitions first sentences coherence logically flow paragraph"),

L("revising-conclusions", "Revising the ending", "Your essay probably ended earlier than you did.",
"""
Go to your last paragraph and work your way **backwards**. Delete the last sentence. Read. Delete the next. Read. At some point you reach a line after which you stay quiet for a moment. That’s where your essay ended. Everything after it was you, checking whether they’d understood.

## One, taken back

> *I lifted the lid, and it smelled of smoke, as it always had. My grandmother would have added salt. I added salt. In that moment I understood that traditions live on in us. This experience has taught me to value my heritage, and I’ll carry it with me to college and beyond.*

Without the last sentence: better. Without the last two: *I added salt.* Three words, and the grandmother is in the room. Stop.

## If nothing’s left

Sometimes you delete and delete, and there’s only a summary all the way up. Then the ending isn’t too long. It hasn’t been found yet. Three places to look:

1. **In the first paragraph.** What’s lying about there? A thing, a gesture, a sentence. Let it come back, changed by what has happened in between.
2. **In your week.** What do you do differently now, on an ordinary day? One action, no explanation.
3. **In the middle.** Quite often the best last sentence is in the third paragraph, where it’s wasted. Take it out and see how it looks alone.

## Read the first and the last

Copy your first and your last paragraph next to each other and read only these two. They should talk to each other, and something should have shifted. If the last one could stand at the beginning just as well, nothing happened on the way.

## The search for forbidden words

Look in the last fifty words for: *learned, taught, realized, truly, forever, journey, future, college, campus, and that is why, in conclusion.* Each one’s a flag. Not all of them are wrong. But ask each one what it’s doing there.

## The temptation

At the end you’ll get nervous. Will they get it? You’ll want to add one more sentence, just to be safe. That sentence is the reason so many endings are weak. Trust them. They’ve read your whole essay.
""",
[("I added salt. In that moment I understood that traditions live on in us, and I will carry this lesson with me to college and beyond.", "I added salt.", "Nothing was added. Something was taken away."),
 ("In the future, I hope to use what I learned to make the world a better place.", "On Thursday there are four of them already waiting at the door. One’s brought a chair.", "The future is in there as well: it’s going on, and it’s growing."),
 ("And that is why I will never forget that summer.", "I still park the bike the wrong way around, the way he did.", "Not forgetting has become something that you can see.")],
[("You add one last sentence, just to be safe.", "Take it out, wait until tomorrow and read it again."),
 ("The ending could stand in front of any other essay.", "Let something come back that only yours has."),
 ("You open up a new topic in the last paragraph.", "Either it belongs further up or it’s another essay."),
 ("Everything’s solved.", "Leave one thing open. Life does, too.")],
Try("Backwards", 8, "Delete your essay from the end, one sentence at a time, until it hurts. Then write a new last scene from there.",
    ["Copy your last two paragraphs.", "Delete the last sentence. Read. Delete the next. Stop at the line after which you stay quiet.", "Look at your first paragraph: what’s there that could come back?", "Write the last 60 to 80 words new. The final sentence shows something."],
    "", "end the essay on its true last line, with something from the beginning that has changed",
    ["None of the forbidden words is in it.", "The first and the last paragraph talk to each other.", "I haven’t explained anything to be safe."]),
[("How do you find where your essay really ends?", ["Write a summary and shorten it", "Delete from the end until you reach a line after which you stay quiet", "Ask how other essays end"], 1, "Usually it’s one to three sentences earlier than you thought."),
 ("First and last paragraph side by side: what should you see?", ["The same message twice", "That something has shifted", "That both are the same length"], 1, "Otherwise the reader has walked in a circle.")],
["Write three last sentences: an action, something that’s said, something that’s seen. Sleep on it. Which one do you still know tomorrow?", "Give somebody your essay without its last paragraph. Do they notice that something’s missing?"],
[UNC("conclusions", "Conclusions", "Kinds of endings that don’t work, and why."), WORKED], ("ending",), "conclusion ending moral return opening announcing closure summary"),

L("preserving-voice", "Keeping your voice through feedback", "Everybody who helps you makes your text a little more like themselves.",
"""
Your English teacher makes it more correct. Your father makes it more impressive. Your sister makes it funnier. Your friend puts in a sentence that they’d have liked to write. All of them mean well. After five helpers the essay is very good, and there’s nobody in it.

So get help, and learn to take the right part of it.

## Take the question, leave the sentence

When somebody writes in the margin: *“Maybe: My perseverance ultimately led me to success”*, don’t take over the sentence. Ask what was behind it. Perhaps: *“I didn’t understand how it turned out.”* That’s valuable. Now you know that something’s missing, and you write it **in your own words**.

Every piece of advice has two parts: a place where something isn’t right, and a suggestion for how to fix it. **The place is almost always right. The suggestion almost never is.**

## Two readers are enough

- **One who knows you well.** Ask only: “Where doesn’t it sound like me?”
- **One who doesn’t.** Ask only: “What do you know about me now?”

If both stumble over the same place, act. If only one does, think about it. If somebody says “I’d have done it differently,” that’s taste. Say thank you.

## Keep the first version

Before you change anything after feedback, put a copy aside. (MARGIN keeps every version by itself.) Later, lay the two side by side and look for sentences that were alive in the first and have been ironed smooth in the second. Take back at least one.

## Programs, too

A grammar checker finds what’s wrong. Good. It also finds what’s unusual, and thinks that’s wrong as well. Accept the first kind, look twice at the second. *“Consider a more formal word”* is advice for a letter to the bank.

## The test

Read your friend three openings: yours and two others. Don’t say which is which. If they recognize yours after two sentences, your voice is still there. If they hesitate, get out the first version.
""",
[("Suggested by a helper: “This experience fostered in me a profound sense of responsibility.”", "What the writer made of it: “After that I kept the spare key. All of them give me their spare keys now.”", "The helper’s right that something’s missing here. The writer has supplied it, in their own way."),
 ("“Everyone told me something different, so I put it all in.”", "“Both of them asked who Marta was. So I introduced Marta.”", "One place, two readers, one repair."),
 ("Grandpa was, in many respects, a rather particular individual.", "Grandpa was strange about spoons.", "Somebody had ironed it. The first version is back.")],
[("You ask: “What do you think?”", "Ask something that can be answered: “Where did you get bored?”"),
 ("You have five people read it.", "Two. After that, one more only for spelling."),
 ("You take over sentences because they sound better.", "They sound like somebody else. Write your own answer to the same question."),
 ("You defend yourself while they’re talking.", "Write it down and say thank you. Decide tomorrow.")],
Try("Take back one sentence", 10, "Look for the place in your text that has become too smooth, and give it back its edge.",
    ["Open an early version, or remember how you first told the story.", "Compare. Which sentence was alive and isn’t any more?", "Say it aloud, as you’d say it to a friend. Write down exactly that.", "Rebuild the passage around it, in about 100 words, and leave one thing in it that a helper would have smoothed out."],
    "What I really said was…", "sound like the writer again after others have smoothed it, with at least one sentence nobody else would have written",
    ["My friends would recognize me.", "There’s no word in it that I’ve never said.", "Something in it isn’t perfect, and that’s fine."]),
[("Your aunt has rewritten your second paragraph. What do you do?", ["Take it, she writes well", "Find out what bothered her, and solve it in your own words", "Ignore everything she says"], 1, "She’s right about the place. The sentence has to be yours."),
 ("Which question gets you the most?", ["“Do you like it?”", "“Where doesn’t it sound like me?”", "“How would you write it?”"], 1, "Somebody who knows you can answer that at once.")],
["Write down the three words that you use all the time. Is at least one of them in your essay?", "Send a friend one sentence of yours and one that somebody suggested. Which one do they think is yours?"],
[MIT_VOICE, MIT_PLAN], ("voice", "authenticity"), "voice organic thesaurus truth natural aloud feedback"),

L("avoiding-artificial-writing", "Writing that sounds like a machine", "Smooth, balanced, correct, and nobody’s there. How that happens, and how you get out of it.",
"""
A text can sound artificial although a person wrote every word of it. It happens when you write what an essay “ought to” sound like. Programs do nothing else: they write what’s most likely to come next. So does somebody who’s afraid of getting it wrong.

## What gives it away

- **Everything comes in threes.** *Challenges, growth and self-discovery.*
- **Everything’s balanced.** *Not only did I learn to lead, but I also learned to listen.* *It wasn’t about winning; it was about belonging.* Once is fine. Three times a page is a machine.
- **Big empty nouns.** *Journey, tapestry, testament, resilience, passion, impact.*
- **No names, no numbers, no places.** Nobody’s called anything, and nothing costs anything.
- **Every paragraph ends with a wise sentence.**
- **Nobody’s against it.** There’s no opinion that anybody could object to.

## The way back

There are things that no program can know, and that nobody can guess. Put one of them in each paragraph:

1. **Something that only you saw.** *The principal eats the crust first.*
2. **Something you got wrong.** Machines are never embarrassed.
3. **An opinion that somebody might not share.**
4. **An uneven rhythm.** One very long sentence. Then this.

## The rules about AI

They aren’t the same everywhere, and they’re about tools like this one, too. As of December 2026: Common App counts it as fraud if you pass off the substantial content or output of an AI as your own work. Yale says that using it for spelling and grammar, or for general advice at the start, isn’t fraud, but handing in text that it has written is. Brown doesn’t allow AI at all for the content of an application, only for checking spelling and grammar. So:

- **Look up the rule of every college on your list** before you use any AI tool. That includes MARGIN. The links are below, and rules change.
- **Never put in a sentence that you didn’t write.** Not one. MARGIN asks questions and points at places. It doesn’t write your essay, and that’s on purpose.
- **Keep your drafts.** If anybody ever asks how your essay came about, you can show every step. MARGIN keeps the versions for you.

## The simplest protection

Can you talk about every sentence in it for a minute, if somebody asks? Then it’s yours, and it’ll sound like it.
""",
[("This transformative journey was not only a testament to my resilience but also a catalyst for profound personal growth.", "I went back on Monday. I hadn’t planned to.", "The first could have been written by anybody and by nobody. The second has a day, a surprise and somebody who doesn’t quite know themselves."),
 ("Community, compassion and connection: these are the values that define me.", "I’m the one who notices when somebody’s chair is missing. I don’t always get up.", "No more threes, and there’s an admission that no machine would make."),
 ("Through hard work, dedication and perseverance, I achieved my goals.", "I’d written the wrong date on all two hundred invitations. We held it on the wrong date.", "A number, a mistake, a decision. You can’t make that up by averaging.")],
[("You let a program “improve” your text.", "Let it ask you questions instead. You write the answers."),
 ("You use “sophisticated” words so that it sounds like an essay.", "Take those you’d use on the phone."),
 ("You make mistakes on purpose, so that it looks real.", "You don’t need to. One true detail does more."),
 ("You rely on what somebody told you about the rules.", "Look at the page of the college itself, this year.")],
Try("What no machine could know", 10, "Take a smooth paragraph of yours and put four things into it that nobody could have guessed.",
    ["Mark in your draft: groups of three, “not only… but also,” big empty nouns, wise last sentences.", "Choose the paragraph with the most marks.", "Write down four things: something only you saw, something you got wrong, an opinion, a number.", "Write the paragraph new, in about 100 words, around at least two of them."],
    "", "contain things that nobody could guess or invent by averaging: something seen, something wrong, an opinion, a number",
    ["I could talk about every sentence for a minute.", "Nothing comes in threes just because it sounds good.", "Somebody might disagree with me."]),
[("What makes a text sound artificial?", ["Short sentences", "That it could be about anybody", "Spelling mistakes"], 1, "It’s correct, balanced and empty. A single name or number breaks the spell."),
 ("Your friend says that AI is fine for all colleges. What do you do?", ["Believe them", "Look up the rule on each college’s own site", "Use it a little, nobody notices"], 1, "Yale and Brown, for example, draw the line in different places."),
 ("How can a tool help without the essay being taken away from you?", ["It writes, and you change some words", "It asks, and you write", "It writes only the beginning"], 1, "Then every sentence comes from you, and you can stand behind it.")],
["Write the most artificial paragraph you can, on purpose. Then you’ll recognize it when it comes by itself.", "Read your essay aloud to somebody and ask them to raise a hand whenever they stop believing you."],
[YALE_AI, BROWN, FRAUD], ("authenticity", "voice"), "artificial natural plain impressive formal school authentic honest"),
]
