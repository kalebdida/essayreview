"""The lessons about the shorter essays that colleges ask for on top."""
from .form import AID, CONN, FTC, L, RICE, TUFTS, Try, UC, UNC, WORKED, YALE

LESSONS = [
L("why-college", "Why this college", "Fit has two sides. Most people write about the college and forget to turn up themselves.",
"""
They know that they’re a good college. They don’t need to be told about their ranking, their beautiful campus or their world-class faculty. What they’d like to find out is whether you two would get on: what you’d do there on a Tuesday, whom you’d argue with, which door you’d knock on first.

So a good answer always has two halves, and they need each other: **something about you that’s already true**, and **something about them that’s really there**.

## The swap test

Put another college’s name into your essay. Does it still work? Then you’ve written about colleges. The test has a second half that almost nobody does: put another student’s name on it. If that works too, there’s nobody in it.

## Forty minutes of real research

1. **Course catalogue, 15 minutes.** Search for the thing you care about, not for your subject. Find two courses that you’d take even if they didn’t count. Read the descriptions to the end.
2. **The student newspaper, 10 minutes.** What do people there get upset about? What do they do on a Thursday evening?
3. **One department’s own page, 10 minutes.** What are students working on? Who runs it, and are they still there?
4. **Then check, 5 minutes.** Is the course still offered? May undergraduates take part? Write the address of the page next to every note. If you can’t find it on the college’s own site, it doesn’t go in.

Never invent anything. A professor who left two years ago is the fastest way to say “I didn’t really look.”

## Put a “so” between the halves

Write your side in one column and theirs in the other. Then draw lines, and put a “so” on every line. *I’ve spent two years repairing sewing machines with my aunt, so I’d go to the open workshop on Thursday nights before I’d unpacked.* No line, no place in the essay, however famous it is.

One line that’s followed all the way beats six that are only named. What would you do there first? What would you bring? What question would you take to that course?

## Leave out

Weather, location, prestige, “I fell in love on the tour,” “diverse community,” “endless opportunities.” And read it once more for names: every year somebody tells one college how much they love another.
""",
[("Your prestigious university offers world-class faculty and endless opportunities for students like me.", "I keep a notebook of wrong subtitles. So the first thing I’d do is knock on the door of your translation workshop and ask who picks the films.", "The first could be sent to four hundred colleges. In the second there’s a person with a notebook, and a door. (The college in our examples is made up.)"),
 ("I would love to take Professor Hale’s course on marine biology because marine biology fascinates me.", "In our harbour the crabs moved to the north wall two summers ago, and nobody could tell me why. The field course on harbours starts with that kind of question, and I’ve got two summers of notes to bring along.", "The course is in there because this student already has the question, and not because it’s famous.")],
[("You praise them.", "Cut every sentence that they could print in their own brochure."),
 ("You list six offers.", "Choose one or two and say what you’d do in them in your first month."),
 ("The facts come from memory, or from an AI.", "Check each one on the college’s own site, today. Write the address next to it."),
 ("You promise to “contribute to campus life.”", "Say what you’d start, repair, cook or argue about.")],
Try("The first Tuesday", 15, "It’s your first normal Tuesday there. Go through the day with real places, and say why each of them has something to do with you.",
    ["Look up two courses, one group and one place on the college’s own site. Note the addresses.", "Write next to each one what you’ve already done that leads there. Cross out the ones that have nothing.", "Write the Tuesday in about 150 words. Only what’s left may appear in it."],
    "By nine I’m already in…", "connect something the writer already does with something real at one college, and show what they would do there",
    ["With another college’s name in it, it would be wrong.", "With another student’s name on it, it would be wrong.", "Everything I say about them stands on their own site."]),
[("Which reason is strong?", ["You’re ranked in the top ten.", "Your campus is beautiful in the fall.", "I’ve got two summers of notes on our harbour, and your field course begins with that kind of question."], 2, "It has both halves: something true about the student, and something real at the college, with a “so” between them."),
 ("You read about a great professor on a forum. What now?", ["Put the name in, it shows research", "Look at the college’s own page and see whether they’re still there and teach undergraduates", "Write that you admire their many books"], 1, "A wrong name does more damage than none."),
 ("Your answer still works with another college’s name in it. What does that tell you?", ["That you can use it twice", "That it’s about colleges in general", "That it’s well written"], 1, "Go back to your research and follow one line further.")],
["Read one issue of the student newspaper. Write down one thing you’d join and one you’d argue with.", "Ask somebody to read your answer with the college’s name blacked out. Can they guess which one it is?"],
[TUFTS, RICE], ("institutional_fit", "prompt_fulfillment"), "college institution institutional research name fit"),

L("why-major", "Why this major", "Nobody falls in love with a department. It begins with a question that wouldn’t leave you alone.",
"""
“I’ve always loved science” tells a reader nothing. Nearly everybody who applies for it says so. What sets you apart is much smaller: the first thing that puzzled you, and what you did about it when nobody had told you to.

## Three steps that carry it

1. **The first question.** Try to remember its exact words. *Why does our bread rise faster at my grandmother’s? How does the elevator know where I am? Who decided that this street gets a tree?*
2. **What you did next.** You built, counted, read, asked, took something apart. Say what went wrong too. This is the longest part.
3. **The question you have now.** It should be better than the first one. That’s how a reader sees that you’ve learned something. It’s also the reason why you need four more years.

Put side by side, the first and the last question already tell a story.

## Show it on a day without homework

What have you done for this subject that no one gave you a grade for? Seven questions emailed to a bus company. A spreadsheet about pigeons. The same proof written out three times because you didn’t like how it looked. That’s your evidence, and it doesn’t have to be impressive. It only has to be yours.

## You don’t know yet?

That’s an honest answer, and many colleges expect it. Then write about **two questions that pull in different directions**, and what they might have to do with each other. “Undecided” is dull. “I can’t decide between how voices work and why people vote” is somebody I’d like to meet.

## Leave out

- The salary, and the jobs that need it.
- Your parents’ jobs, unless something happened there that belongs to you.
- The history of the subject. They know.
- “Ever since I was five,” unless you’re about to tell us what you did when you were five.
""",
[("I have always been passionate about computer science and its potential to change the world.", "Our bus display said two minutes for eleven minutes. I wrote down the times for three weeks. After that I wanted to know who had taught it to lie.", "The second student is already doing what the subject does: looking, counting, asking."),
 ("I want to study medicine because I like helping people.", "My grandmother took her pills by color. When the pharmacy changed the brand, she took the wrong ones for a week. I’d like to know who thinks about the color.", "“Helping people” would fit forty jobs. The question about the color leads straight into this one.")],
[("You write about the subject and not about yourself in it.", "Put a verb with “I” into every second sentence: I counted, I asked, I got it wrong."),
 ("You name the feeling: passion, fascination, love.", "Name the evening you forgot to eat."),
 ("Everything worked at once.", "Tell us about the attempt that failed and what it made you ask."),
 ("You end with a job title.", "End with the question you’d take to the first class.")],
Try("Two questions", 12, "Write down the first question this subject ever put into your head, and the one that’s in there now. Then tell what happened in between.",
    ["The first question, in the words you’d have used then.", "The question you have now. It may be one you can’t answer.", "Three things you did between the two that nobody asked you to do. One of them should have gone wrong.", "Join them, in about 130 words."],
    "The first time I wondered about it, I was…", "lead from the writer’s first question about a subject to the better question they have now, through things they did",
    ["The second question is better than the first.", "One thing in it went wrong.", "I haven’t used “passion” or “fascinated.”"]),
[("Which opening is stronger for “Why economics?”", ["Economics is the study of how societies use resources.", "At our market two stands sell the same tomatoes, and people line up at the more expensive one. I asked them why.", "I’ve always been good with numbers."], 1, "Somebody has noticed something and gone up to people. That’s already economics, and it’s already a person."),
 ("You really don’t know what you want to study. You write:", ["“I’m open to everything your university has to offer.”", "about the two questions that pull at you, and where they might meet", "about the most common major, to be on the safe side"], 1, "Not having decided isn’t the same as having no interests.")],
["Look through your search history of the last month. What did you look up without having to?", "Explain your question to somebody who hates the subject. What made them listen?"],
[UC, RICE], ("specificity", "reflection", "prompt_fulfillment"), "major career goals question origin field professional future"),

L("community", "The community essay", "A community is any place where somebody would notice that you’re missing.",
"""
When people read “community,” they think of big words: their country, their religion, their school. Think smaller. The four people on the 6:12 bus are one. So are the kitchen of a restaurant, a chess server, a family in which three languages take turns, the people who wait in front of the same clinic every month.

Ask yourself: **where would somebody look up and say, “Where’s…?”**

## What the reader wants to know

The question sounds as if it were about the group. It’s about what you’re like among other people. They’re about to put you in a building with hundreds of others, and they’d like to know what happens to a room when you’re in it. So four things belong in here:

1. **How it works.** One rule that isn’t written down, one word that outsiders don’t get. That takes two or three sentences.
2. **What you do there that nobody else does.** It doesn’t have to be a title. Perhaps you’re the one who remembers birthdays, or the one who tells the new ones where not to sit.
3. **A moment when it was difficult.** Somebody left, two people stopped talking, you didn’t agree with a rule. Without this part, every community sounds like an advertisement.
4. **What it has made of you**, shown in another place. You learned to wait there, and now you wait for the slow one in your group at school.

## A small trap

“We’re like one big family.” Everybody writes it. Take out the comparison and tell us what made you think of it: that Mr. Brand keeps your portion warm, that they shout at you when you’re late.

## If you’ve left it, or lost it

Then you know something about it that the others don’t. What did you notice only when it wasn’t there any more? That makes a strong essay, too.

## And there?

Some questions want to know what you’d bring to their campus. Don’t promise a club. Say what you’ll do again because you can’t help it: be the one who learns the cleaner’s name, put on too much rice, keep the list.
""",
[("My community is very close-knit and we always support each other through thick and thin.", "Nobody on the 6:12 bus knows my name. But when I was sick for a week, the driver had saved me the newspaper crosswords.", "“Close-knit” is a claim. Five saved crosswords are proof, and they’re funny and touching at once."),
 ("As president of the club, I created an inclusive environment for all members.", "New people always sat next to the door. So I moved the cookies there.", "No title, no big word, and we know exactly what this person does to a room.")],
[("You describe the group, and you aren’t in it.", "Cut the description to three sentences. Then something happens, and you’re there."),
 ("Everyone’s nice.", "Tell us about one disagreement, and what you did."),
 ("You’re the one who saves them.", "Say what they taught you, and who did it."),
 ("You choose the biggest community you can think of.", "Choose the one in which you’d be missed by lunchtime.")],
Try("Where’s…?", 12, "One day you don’t turn up. Describe the place without you, from the moment when somebody notices.",
    ["Choose the smallest group in which you’d be missed.", "Who notices first, and by what? What doesn’t get done?", "Write the scene in about 100 words. You aren’t in it.", "Then add three sentences: what you learned there that you now do somewhere else."],
    "The first one to notice is…", "show what one person does in a small community by letting the reader see it without them",
    ["I could draw the place.", "It becomes clear what I do there, without a title.", "One thing in it isn’t perfect."]),
[("Which community is “too small” for this essay?", ["Three people who repair radios on Sundays", "The people on a night shift", "None of them"], 2, "The smaller it is, the better we see you in it."),
 ("What’s often missing in community essays?", ["Praise for the others", "A difficult moment", "The history of the group"], 1, "How you behave when it’s hard says the most about what you’re like among people.")],
["Write down the unwritten rules of a place that you belong to. Which one would you like to change?", "Ask somebody there: “What would be different without me?”"],
[UC, RICE], ("character", "narrative", "institutional_fit"), "community contribute props helped disagreement listened family"),

L("diversity-identity", "Identity and background", "A label tells them nothing. They’d like to know what you can see from where you stand.",
"""
Everybody stands somewhere. From there you see some things very clearly that others walk past, and you miss a few that others find obvious. That’s what questions about identity, background or perspective are after. They want to know **what the world looks like from your window**, and what you do with the view.

## Begin with a habit, not a category

“I’m the child of immigrants” is a category, and thousands of people share it. *I read every letter twice before I give it to my mother* is a habit. It contains the category and a good deal more: the letters, the mother, the second reading, the reason for it.

So look for the places where your background comes out in something you do:

- What’s normal at your home that you had to explain to friends?
- When do you change how you speak, and what gets lost?
- What do you notice first when you enter a room?
- What have you defended although you don’t fully believe in it?
- Which question have people asked you so often that you’ve got a standard answer? What’s the true one?

## Let it be complicated

The strongest passages come from the seam where two things don’t fit together: pride and embarrassment, belonging and wanting to leave, a tradition you love and one you’ve stopped keeping. You don’t have to resolve any of it. Say how you live with it.

## Don’t become a tour guide

If you’re explaining a festival, a dish or a history for three sentences, you’ve left the essay. Give the reader just enough to follow, and return to what you did at that table. You speak for yourself. You don’t have to speak for everyone who shares your background, and you’re allowed to say that too.

## It belongs to you

You decide what you tell. You owe nobody a story about pain, and you don’t have to name anything you’d like to keep to yourself. If you think, “But I’ve nothing diverse about me”: a farm, a big family, being the only one who’s bad at sports in a house full of trophies, being left-handed at a piano. Your window counts too.

## Then turn it outward

End with something you can now do for somebody else because of where you stand. You notice who hasn’t understood the joke. You know how to sit with someone and say nothing. That’s what a college hopes to bring into its rooms.
""",
[("As a bicultural student, I bring a unique and diverse perspective to your campus.", "At home I’m the one who talks too directly. At school I’m the one who’s too polite. By now I know which of the two a room needs.", "The first says that there’s a perspective. The second has one, and we can see what it’s good for."),
 ("Lunar New Year is an important holiday that is celebrated by millions of people around the world.", "Every New Year my aunt asks whether I’ve got better grades than my cousin, and every New Year my cousin and I have agreed beforehand on what to say.", "We know the holiday. We didn’t know about the pact.")],
[("You name the category and stop.", "Ask: “And how would somebody have noticed that last Tuesday?”"),
 ("You explain a culture.", "One sentence of background. Then back to the table."),
 ("Everything’s harmonious.", "Show the seam. That’s where you’ve had to think."),
 ("You write what you believe they want from somebody like you.", "Write what surprises people about you once they know you.")],
Try("From my window", 12, "Think of a situation in which you noticed something that everybody else walked past. What do you have to thank for that?",
    ["Describe the situation in four sentences. What did the others see? What did you see?", "Go back: where did you learn to look there? A home, a language, a job, a body, a place.", "Write the two together, in about 130 words. Use no word for a group before the last third.", "End with what you do today because you see it."],
    "What nobody else at the table noticed was…", "show what the writer notices because of where they come from, in one situation, and what they do with it",
    ["Someone from the same background would have written it differently.", "I explain nothing that doesn’t matter for the moment.", "You can see what I do with my view of things."]),
[("What are questions about background really after?", ["The group you belong to", "What you see from where you stand, and what you do with it", "How hard your life has been"], 1, "The label is only the address of the window."),
 ("How much of a tradition do you need to explain?", ["As much as possible, readers may not know it", "Just enough to follow what you did", "Nothing at all"], 1, "One clear sentence usually does it. The essay happens at the table.")],
["Write down a question you’re often asked, your standard answer and the true answer.", "Describe your home as a guest would after one evening. What did they miss?"],
[RICE, WORKED], ("authenticity", "voice", "character"), "identity perspective values conflicting truth yardstick background"),

L("intellectual-curiosity", "Intellectual curiosity", "Don’t say that you’re curious. Let us watch you chase something.",
"""
You can recognize curious people by what they do when nobody’s asking. They have too many tabs open. They call up a museum. They measure something. This essay is there to show one such chase, from the first “Wait, why?” to the point where it got bigger than expected.

## Choose something you couldn’t leave alone

It doesn’t have to sound academic. Why does everybody in your family stir their tea in the same direction? How did the shop on the corner survive four supermarkets? Why does one song make a whole class quiet? A small, odd question is good, because we can follow it from the beginning. “I’m interested in quantum physics” isn’t a question yet.

## Show the way, detours included

1. **What tripped you.** The moment something didn’t fit.
2. **Your first guess.** Say it even though it was wrong. Say it *because* it was wrong.
3. **What you did.** Whom you asked, what you read, what you tried on the kitchen table.
4. **What didn’t fit again.** The best part of every search.
5. **Where you are now.** The next question, which you couldn’t have asked at the beginning.

Give the second and fourth points the most care. They’re what separates somebody who’s curious from somebody who has read an article.

## Say how it feels, but in deeds

“I was fascinated” can go. Say that you missed your stop. That you wrote a formula on a pizza box. That you were annoyed for two days because the answer was so simple.

## Explain it so that a cousin would understand

One term is enough, and you explain it with something from daily life. If a reader who knows nothing about it understands you and wants to know more, you’ve shown more ability than any technical word could.

## Get it right

Somebody who knows the field may be reading. So check what you claim, and say honestly where your knowledge ends. “I still don’t understand why” is a very good sentence in this essay.
""",
[("I have a deep intellectual curiosity and love learning new things every day.", "Our faucet sings when it’s nearly closed. It’s a G. I know that because I’ve taken it apart twice, and the second time it was still a G.", "Nobody needs to be told the word “curiosity” after that."),
 ("Reading about black holes completely blew my mind.", "I’d thought that nothing could be heard in space. Then I read that people turn measurements into sound, and I spent a Sunday finding out who decides which number becomes which note.", "There’s a wrong assumption, a surprise and a question that’s this student’s own.")],
[("You list what interests you.", "One question. Follow it all the way."),
 ("You report what you found out.", "Report how. The answer is in the encyclopedia. The way there isn’t."),
 ("You choose something that sounds clever.", "Choose the one you’ve told somebody about who hadn’t asked."),
 ("You end with the solution.", "End with the next question.")],
Try("Wait, why?", 15, "Take a question that has bothered you, however silly, and write down the chase.",
    ["The moment something didn’t fit, in two sentences.", "Your first guess, and why it was wrong.", "Three things you did to find out. At least one that isn’t “looked it up.”", "The question you’re left with. Then join it all, in about 150 words."],
    "It started because…", "follow one question of the writer’s from the first surprise over a wrong guess to a better question",
    ["My first guess is in it, and it was wrong.", "I do something in it, I don’t only read.", "A twelve-year-old would understand it.", "I’ve checked the facts."]),
[("Which sentence shows curiosity?", ["Learning is my greatest passion.", "I called the bakery at five in the morning, because I knew somebody would be there who could tell me.", "I’ve read many books about bread."], 1, "Somebody got up at five to ask a question. That can’t be faked."),
 ("Your first idea about it turned out to be wrong. Do you mention it?", ["No, it looks bad", "Yes, that’s where the search begins", "Only in brackets"], 1, "Without the wrong guess there’s nothing to discover.")],
["Write a list of ten questions you can’t answer. Which one would you ask a stranger on a train?", "Explain your question in three sentences to somebody younger than you. Note what they ask back."],
[YALE, UC], ("specificity", "reflection", "voice"), "question curiosity discover unresolved mastered learning intellectual"),

L("extracurricular", "The activity essay", "The list says what you do. Here you’ve got room for one moment that shows how.",
"""
These essays are often short, 100 to 150 words. That’s about ten sentences. People use the first three to introduce the club and the last three to say what it has taught them, and four are left for what matters.

Do it differently: **one problem, one decision, one consequence.**

*Problem:* Half the choir can’t read music and is ashamed to say so. *Decision:* You record every voice on your phone and send it around at night. *Consequence:* Somebody hums their part in the cafeteria without noticing. That’s all you need.

## Which activity?

Not necessarily the most impressive. Take the one where you can say what would have gone differently without you. An unpaid job at your uncle’s, looking after your brothers or a channel with nine followers can be stronger than being captain.

## Look for what the list can’t say

The reader already has the title, the hours and the years. They don’t have:

- what you do there first when you arrive,
- which part of it is boring, and why you do it anyway,
- what you’ve changed that’s still done your way,
- the mistake after which you worked differently,
- what you’re secretly proud of, though nobody has noticed it.

One of these is your essay.

## Verbs do the work

In a text this short, verbs are the cheapest way to be exact. *Was responsible for* costs three words and shows nothing. *Counted, drove, reminded, painted over, talked out of it* cost one or two, and we’re there.

## Numbers, if they’re true

“Helped many people” is empty. “Eleven people, then four, then nineteen” tells a story. Only use a number that you could explain if somebody asked.

## And the lesson?

In 150 words there’s room for half a sentence of thought. Put it next to the action that caused it, not at the end. If you’ve shown the decision clearly, you may not need it at all.
""",
[("As captain of the debate team, I developed strong leadership and communication skills that will help me in the future.", "Nobody wanted to argue against Amal, because she wins. So now I do it, every Monday. I’ve lost fourteen times, and the line behind me is getting longer.", "Same activity. We see what kind of captain this is, and nobody has said “leadership.”"),
 ("I volunteer at the library, where I help with various tasks.", "I put the returned books back, and I read the notes that people leave inside. There’s a shelf at home with all the shopping lists.", "It’s unimportant and unforgettable.")],
[("The first third introduces the organization.", "Begin with the problem. The name is in the list."),
 ("You describe the usual routine.", "Take the day when it went differently."),
 ("You use “we” all the time.", "Say what your two hands did. The others won’t mind."),
 ("The last sentence is a skill for later life.", "End with the consequence. What’s different there now?")],
Try("One problem, one decision", 10, "Write 120 words about one activity: what the problem was, what you decided, what came of it.",
    ["Write down the five things that the list can’t say (see above). Choose one.", "Problem, decision, consequence: one sentence each.", "Write it out in 120 words. The name of the club may appear once.", "Cut the first sentence and see whether anything’s missing."],
    "On Mondays nobody wanted to…", "show in very few words one problem in an activity, what the writer decided and what came of it",
    ["It begins with something happening.", "I decide something in it.", "No sentence is about skills."]),
[("Which activity should you choose?", ["The one with the best title", "The one where something would have gone differently without you", "The one you’ve done the longest"], 1, "Only there have you got something to tell that isn’t in the list."),
 ("You have 150 words. What do you begin with?", ["The founding of the club", "The problem", "What you’ve learned"], 1, "Then the reader is in the middle of it after one sentence.")],
["Write your activity in one sentence without its name and without any title. Does somebody guess what it is?", "Replace every “was” and “had” in your text with something you did."],
[UC, CONN], ("concision", "narrative", "specificity"), "activities achievement list scene resume leadership action"),

L("academic-interests", "Academic interests", "Pick one corner of your subject and show us around. We’ll believe you about the rest of the house.",
"""
“Tell us about an academic topic that interests you.” The temptation is to show how much you know. But the reader isn’t giving you an exam. They want to know what it’s like to sit next to you when you’re thinking about something you love.

## Go into the smallest room

History is a continent. The First World War is a country. *How mail carriers found soldiers who’d moved on since the letter was sent* is a room, and in there you can move around. The smaller the corner, the more you have to say. Name the thing you could talk about at a party for so long that people start looking for the drinks.

## Three ways of showing that you think

- **Say where it gets difficult.** “I understand the proof up to the fourth line. The fourth line I believe.” Nobody who’s only pretending would write that.
- **Connect it with something that seems to have nothing to do with it.** A knitting pattern and a program. Traffic jams and a crowd leaving a concert. These links are usually the most personal thing you have to offer.
- **Take a side.** People in every subject argue. What do they argue about in yours, and whom do you find more convincing? Say why, and say what would change your mind.

## Explain, don’t lecture

One explanation, short, and with a picture from daily life. If you need three technical terms in a row, go back a step. A good check: could your grandfather retell it at dinner?

## What have you done with it?

Reading counts. So does copying a table by hand, counting something for a month, writing to somebody, rebuilding something in a game. Say it in passing and let it speak for itself. If you name a book or a paper, it has to be one that you’ve read, because it’s the first thing that somebody will ask you about.

## Don’t mix it up with its neighbors

*Why this major?* asks how you got here. *Intellectual curiosity* wants to watch a chase. This one asks for **the thing itself**, seen with your eyes. If you write all three for one college, use three different corners.
""",
[("I am fascinated by mathematics because it is the universal language that explains our world.", "There are 17 ways to repeat a pattern on a wall. I’ve found eleven of them in my grandmother’s house. I suspect the bathroom of having a twelfth.", "It’s real mathematics, the wallpaper patterns are, and we’re in a house with a person who checks bathroom tiles."),
 ("Psychology is interesting because it helps us understand human behavior.", "I used to think that people lie to get something. Since I’ve been writing down the lies I hear at the checkout, I think that most of them are politeness.", "It takes a side, gives a reason and has evidence, all in two sentences.")],
[("You give an overview.", "Go into the smallest room, close the door."),
 ("You collect technical terms.", "Keep one and explain it with something from the kitchen."),
 ("You name books that you haven’t finished.", "Take the chapter you’ve read twice."),
 ("You only admire.", "Say what bothers you about it.")],
Try("The smallest room", 15, "Take the smallest corner of your subject that you can talk about for ten minutes, and show somebody around in it.",
    ["Write down your subject, then something smaller in it, then something smaller again. Go down four steps.", "Explain what’s in there in three sentences, with one picture from daily life.", "Add where it gets difficult for you, or what people argue about and where you stand.", "Join it, in about 150 words."],
    "The part I keep going back to is…", "take the reader into one small corner of a subject, explain it plainly and show how the writer thinks about it",
    ["It’s a room, not a country.", "Somebody without a clue understands it.", "I say what I don’t understand, or where I stand."]),
[("Which is a “room”?", ["Biology", "How plants react to their surroundings", "Why the basil on our windowsill always bends to the same side"], 2, "You can look at it, measure it and be wrong about it."),
 ("What’s the most convincing?", ["Many technical terms", "Saying exactly where your understanding ends", "Quoting a famous scientist"], 1, "Only somebody who has really been there knows where the edge is.")],
["Find a connection between your subject and something in your kitchen.", "Look for two people who disagree about your topic. Write down in a sentence what each one says."],
[UC, WORKED], ("specificity", "technical", "voice"), "technical terms knowledge explain sources genuinely significance"),

L("short-answers", "Short answers", "In fifty words there’s room for one good line and the reason for it.",
"""
In a long essay you can warm up. Here the reader has finished before you’ve got to the point. That’s why short answers are often the most honest part of an application, and why so many of them are wasted on repeating the question.

## The answer comes first

*What’s something that made you happy recently?* Don’t write: “There are many things that make me happy, but one that stands out is…” That’s fourteen words, gone. Write: *“The dentist hummed.”* Now you’ve got forty-seven left for telling us why.

A pattern that nearly always works: **answer, picture, turn.** First the answer. Then one detail that makes us see it. Then something we didn’t expect, about you.

> *A map I drew when I was seven. It shows our street, and our house is bigger than the church. I’ve kept it because I still catch myself drawing that way.*

Thirty-one words, and we know this person a bit.

## Small and true beats big and impressive

If they ask for your favorite book, name the one you’ve read four times, also if it’s about dragons. A reader of thousands of answers has met everybody who loves *Crime and Punishment*. They haven’t met the person who rereads a tractor manual because it’s so well written.

## They’re one picture together

You may have to write six of these. Lay them side by side before you polish any of them. If three of them are about chemistry, you’ve used three windows for the same view. Give each one a different side of you: something serious, something you do for others, something silly, something you doubt.

## Counting words

- Never repeat the question.
- Cut “I think,” “I believe,” “in my opinion.” Whose else would it be?
- One adjective for the whole answer, if at all.
- If you’ve got ten words left, leave them. Nobody was ever sorry that an answer was short.

## Lists

“Five things that…” is about order and variety. Mix the lengths. Put the most surprising one last. And leave out everything that would be on every list.
""",
[("One of my favorite things to do in my free time is baking, because it allows me to be creative and relax.", "Bread that fails. My brother calls it building material. I’ve written down why each one went wrong, and I’m on page nine.", "Answer first, then a picture, then something about this person: they keep a record of their failures."),
 ("The word that best describes me is determined, because I never give up on my goals.", "“Almost.” I’m almost tall enough for the shelf, almost on time, almost done with this puzzle, since April.", "Everybody can be determined. “Almost” is funny, honest and says more.")],
[("You repeat the question.", "Start with the first word that really answers it."),
 ("You choose the answer that looks good.", "Choose the one that you’d defend at dinner."),
 ("All of your answers show the same side.", "Lay them side by side. One window each."),
 ("You squeeze a whole essay into 100 words.", "One moment, one thought. Leave the rest for another question.")],
Try("Six windows", 12, "Answer these six in at most 25 words each. Then look at them together: who’s that?",
    ["What made you laugh this week? What can you explain better than anyone you know? What would you like to be asked?", "What do you own that’s worth nothing? What did you change your mind about? What do you do when nobody’s looking?", "Read all six in a row. Do two of them show the same side? Replace one.", "Take the best and let it grow to 50 words: answer, picture, turn."],
    "What made me laugh:", "answer directly, with one detail that can be seen and something unexpected about the writer",
    ["Every answer begins with the answer.", "No two of them show the same side.", "One of them made me smile."]),
[("“What do you do for fun?” Which beginning is right?", ["“There are so many things I enjoy doing in my free time.”", "“I rate benches.”", "“Fun is a relative concept.”"], 1, "Three words, and you want to hear more."),
 ("You’ve got six short answers to write. What do you look at first?", ["Whether the grammar’s right", "Whether they show six different sides", "Whether each one uses every word that’s allowed"], 1, "They’re read one after the other. Together they’re a portrait.")],
["Cut one of your short answers by half. What did you lose? Often it’s nothing.", "Let somebody read your short answers without a name. What kind of person do they describe?"],
[UC, RICE], ("concision", "prompt_fulfillment"), "short answer answers question job"),

L("scholarship-essays", "Scholarship essays", "Somebody’s giving away money for a reason. Find the reason, and show that you’re already on the way there.",
"""
Behind every scholarship is a person, or a group of people, who wanted something: more engineers from small towns, a memory of a daughter who loved to sing, neighbors who stay neighbors. Your essay is read by people who care about exactly that. So before you write a line about yourself, find out about them.

## Read like a detective

1. Look up who gives the money, and why. Often there’s a story on their site.
2. Copy the question by hand and underline the verbs: *describe, explain, how will you.* Every verb wants an answer of its own.
3. Mark the words that they use more than once: *service, perseverance, community.* That’s what they’re looking for. Don’t repeat the words in your essay. Show the thing.

## What has to be in it

- **What you’ve already done** that goes in their direction. One example, told properly.
- **What you’re planning**, as concretely as you can. “Give back to my community” isn’t a plan. “Come back and open the pharmacy in Lindley that closed in 2024” is one. (We made up the town.)
- **What the money changes.** In plain figures and hours: *It’s the difference between working twenty hours a week and eight.* They’re giving money. You’re allowed to talk about money.

## Need without begging

You may have to describe your situation. Do it like somebody explaining a budget. Say what is, without big adjectives and without an apology: *There are five of us and one income. I pay for my phone and my bus pass.* Then turn to what you make of it. Dignity comes from being exact.

## Reuse, but not lazily

You can use one good story for many applications. Change the beginning and the end so that they answer *this* question, and check the name of the foundation three times. Keep a table: who, how much, until when, what they ask for, what you’ve sent.

## Be careful

Real scholarships don’t cost anything. If somebody asks for a fee, or wants your bank details in order to “hold” your prize, stop and show it to an adult you trust. There’s a link below to the warning signs.
""",
[("I am extremely deserving of this scholarship because I work hard and have overcome many obstacles.", "With this scholarship I’d work eight hours a week and not twenty. The other twelve have a plan already: the evening lab course is on Tuesdays and Thursdays.", "Nobody can check “deserving.” The twelve hours can be checked, and there’s something in them."),
 ("I plan to use my education to give back to my community.", "The nearest physical therapist is fifty minutes from my street. My neighbor does the exercises from a photocopy, and she does them wrong. I’d like to be the reason that she doesn’t need it.", "Here’s a place, a person and a job to be done.")],
[("You send the same essay everywhere.", "The story may stay. The first and the last paragraph have to answer this question."),
 ("You call yourself deserving.", "Show the hours, the work, the plan. They’ll find the word themselves."),
 ("You describe your need until it’s the whole essay.", "Two or three exact sentences. Then what you’re doing."),
 ("You answer only half of the question.", "Underline the verbs. Is there a passage for each?")],
Try("The twelve hours", 12, "Suppose you got this money. What would you do in the first month that you can’t do now? Describe it so exactly that somebody could check.",
    ["Look up who gives the scholarship, and write down in one sentence what they’d like to see more of in the world.", "Write down what you’ve already done that goes in this direction.", "Work it out: what does the money give you in hours, in books, in journeys?", "Write the first month, in about 130 words."],
    "On the first Tuesday I’d…", "show concretely what the money would make possible, and that the writer is already on the way there",
    ["Somebody could check whether I did it.", "It fits the people who give the money.", "I don’t ask for pity, and I don’t call myself deserving."]),
[("What should you do first?", ["Write about your hardest time", "Find out who gives the money, and why", "Adapt your personal statement"], 1, "You’re writing to people with a purpose. Without knowing it, you’re guessing."),
 ("A website asks for $25 so that it can process your application. What do you do?", ["Pay, it’s little compared to the prize", "Don’t pay, and look at the warning signs", "Ask for a discount"], 1, "You never have to pay to apply for a real scholarship. That’s the advice of the Federal Trade Commission."),
 ("How do you write about money?", ["Not at all, it’s embarrassing", "In exact, calm sentences", "As dramatically as possible"], 1, "Exact sentences are believed, and they keep your dignity.")],
["Make the table: who, how much, until when, what they ask, what you’ve sent.", "Read the website of the foundation. Which word do they use most often?"],
[AID, FTC], ("prompt_fulfillment", "specificity"), "goals future answer asked prompt past values"),
]
