"""The lessons about the craft: how sentences and scenes are made."""
from .form import FLOW, L, Try, UNC, WORKED

SHOW = ("MIT: Show, Don’t Tell!", "https://mitadmissions.org/blogs/entry/show_dont_tell_the_college_ess-2/", "An older post from MIT’s admissions blog about this one skill.")
VERBS = ("Purdue OWL: Paramedic Method", "https://owl.purdue.edu/owl/general_writing/academic_writing/paramedic_method.html", "First aid for slow sentences: find the action, find who does it, cut the rest.")
IMAGES = ("Purdue OWL: Using Metaphors in Creative Writing", "https://owl.purdue.edu/owl/resources/writing_tutors/tutoring_creative_writing_students/metaphors_in_creative_writing.html", "Kinds of metaphors, and what happens when two of them get mixed up.")

LESSONS = [
L("show-dont-tell", "Show, don’t tell", "Give the reader the evidence and let them reach the verdict.",
"""
*My father was proud of me.* You’ve got to take my word for it.

*My father told the man at the gas station my grade, to one decimal place.* Now you’re the one who thinks: he was proud.

That’s the whole difference. People believe a conclusion much more firmly when they’ve drawn it themselves. So your job is to put things in front of them that leave only one conclusion open.

## How to do it

1. **Underline the verdicts.** Every word that judges somebody or names a feeling: *kind, nervous, hardworking, devastated, close.*
2. **Ask: how did I know?** What did I see or hear at that moment? Not in general. That once.
3. **Write down only that.**
4. **Cross out the verdict.** This is the hard part, because you’ll want to leave it in to be safe. If the evidence is good, you won’t need it. If it doesn’t work without it, look for better evidence.

*She was nervous.* How did I know? *She’d ironed the shirt twice, and it was a T-shirt.*

## Look out for the ready-made body

Hearts that pound, palms that sweat, tears that stream, breath that’s held. That’s telling in disguise, because every nervous person in every essay has the same heart. Look for what this person did, and nobody else would have. *I read the fire instructions. All of them.*

## When telling is right

If you showed everything, you’d need forty pages, and your reader would be worn out. So **tell what’s only needed on the way** (*We moved twice that year*) and **show where the essay turns**. In 650 words there’s room for two or three shown moments. Choose the ones on which everything else depends.

And thinking isn’t telling. “I’d wanted him to fail” is no verdict that you’re handing over. It’s something that no camera could have seen, and only you can say it.
""",
[("My grandmother is a very generous person.", "My grandmother buys two umbrellas every fall, because she knows that she’ll give one away.", "The umbrella does the work. “Generous” comes up in the reader’s head all by itself."),
 ("I was extremely nervous before the performance.", "I read the fire instructions behind the stage. Then I read them again, in Polish.", "No heart, no palms. Anybody can see how nervous this person is, and it’s funny."),
 ("Our team worked really hard.", "By March we knew the night janitor’s kids by name.", "How late it must have been, and how often, is for us to work out.")],
[("You show something and then explain it.", "Cut the explanation. “He told the man at the gas station my grade. He was so proud.” The second sentence takes away the reader’s part."),
 ("You use the ready-made body.", "What did you do with your hands, with the door, with your phone?"),
 ("You show everything, even breakfast.", "Two or three moments. The rest gets one sentence each."),
 ("The evidence proves something else.", "Read it to somebody and ask: “What’s this person like?”")],
Try("How did I know?", 10, "Choose a person who matters to you and one word for them: generous, stubborn, lonely, funny. Prove it to me without using the word.",
    ["Write down the word. Under it: how do I know? List five things that you’ve seen or heard.", "Cross out those that would fit anybody with this quality.", "Turn the best one into a small scene of about 80 words.", "Give it to somebody. Do they say your word? A better one is fine, too."],
    "Every time the phone rings, she…", "prove one quality of a person through what they do and say, without naming it",
    ["The word isn’t in it.", "Nobody’s heart is pounding.", "I’ve added no sentence of explanation."]),
[("Which one shows?", ["He was the kindest man I’ve ever known.", "He sharpened every pencil in the exam room before we came in.", "His kindness touched my heart deeply."], 1, "You see somebody bent over forty pencils. Kind is your word, and nobody gave it to you."),
 ("When may you simply tell?", ["Never", "When it’s only needed to get to the next important place", "Whenever a feeling is strong"], 1, "Tell quickly, show slowly. Strong feelings are exactly where you should show.")],
["Find three words in your draft that praise you. Replace each by something you did.", "Watch somebody for five minutes on the bus or at dinner. Describe their mood without naming it."],
[SHOW, WORKED], ("specificity", "character"), "show telling action quality observable evidence balance"),

L("specificity", "Specificity", "General sentences are true for everybody. That’s why they don’t belong to anybody.",
"""
Take the word *food*. You see nothing. *Bread*: a bit. *My aunt’s rye bread*: now you can smell it. *The burnt edge of my aunt’s rye bread, which she cuts off and eats herself standing up*: now you know my aunt.

It’s a ladder, and most drafts stand on the top two rungs. You want to climb down until a picture appears, and then one more, to the point where the picture says something about a person.

## Five questions that lead down

- **Which one?** Not a book. The one with the library stamp of a town you’ve never been to.
- **How many?** Not *many*. Eleven.
- **What did it say on it? What was it called?** Names are the shortest details there are.
- **What did they say, exactly?** Not *she encouraged me*. “You’re not good yet,” she said. “Stay for tea.”
- **When? At what time?** *Late* is a mood. *Ten past two* is a night.

## A detail needs a job

The danger comes afterwards, when you’ve got the taste for it: the blue cup, the wooden table, the old lamp, the ticking clock. Four details, and no meaning. Everything that gets a place on the page should do at least one of these jobs: show **who somebody is**, show **what’s at stake**, or **come back later** and mean more.

Ask of each one: “Why this?” If the cup is blue because it was blue, leave it in the cupboard.

## Exact about feelings, too

*Sad* is a top rung as well. There are fifty kinds. *The kind of sad where you tidy up. The kind where you’re glad that somebody’s late.* You find them in the same way: which one, exactly?

## The classmate test

Read each sentence and imagine the person who sits next to you in class. Could they have written it about their own life? Then it’s still a place-holder. That’s nothing to be ashamed of. First drafts are full of them, and they show you where you’ve got to go down.
""",
[("I spent a lot of time practicing and it was difficult.", "I played the same four bars until my neighbor whistled them back at me.", "Four bars, a neighbor, a wall between them. You can hear how long it has been."),
 ("We used to eat traditional dishes on special occasions.", "On birthdays there’s the soup that takes two days, and nobody’s allowed to open the kitchen window.", "The two days and the window give us the smell, the rules and the family."),
 ("I felt really bad about what I had done.", "I offered to wash his car. He doesn’t have a car.", "It’s exact about a feeling without naming it, and we see somebody losing their head.")],
[("You describe everything with the same care.", "Choose one detail per paragraph and give it room."),
 ("You use adjectives where a noun would do.", "Not “a small, old, red car” but “a Fiat with one door that opened.”"),
 ("You round things off: many, often, always, everything.", "How many? When was the last time?"),
 ("You explain a name for three lines.", "Put it in and let the sentence around it do the explaining.")],
Try("Down the ladder", 10, "Take the most general sentence in your draft, or one of these: “I love my family.” “School was hard.” “I learned a lot there.” Climb down until only you could have written it.",
    ["Write the sentence at the top of the page.", "Write it again five times. Each time answer one question: which one, how many, what was it called, what was said, when?", "Circle the version in which a picture appears.", "Go on from that one with three more sentences. No detail without a job."],
    "To be exact, …", "turn a general statement into details that only the writer could know, each of them with a purpose",
    ["The person next to me in class couldn’t have written this.", "Every detail does something.", "There’s at least one name, number or word that was really said."]),
[("Which is the most specific?", ["She worked long hours to support us.", "She worked very hard at several different jobs.", "She came home at ten past two, and the bakery started at four."], 2, "Two times on a clock, and we’ve worked out for ourselves how much sleep there was in between."),
 ("You’ve described a room with six details. What now?", ["Add the smell", "Keep the one or two that say something about you or somebody else", "Put them in alphabetical order"], 1, "Six details describe a room. One describes a person.")],
["Go through your draft and mark: many, some, things, always, everyone, a lot. Replace three of them.", "Describe a person by means of their bag."],
[WORKED, UNC("word-choice", "Word Choice", "Finding the word that says exactly what you mean.")], ("specificity",), "specific specificity concrete exact detail classmate"),

L("imagery", "Imagery", "Take the reader to one place, with two senses and one thing they didn’t expect.",
"""
If you ask people to describe a kitchen, they write what they see: table, stove, window. We’re so used to looking that we forget how much of a memory comes in through other doors. **Smell and sound are faster than sight.** The hiss of a gas flame takes you there more quickly than three lines about the tiles.

## Go back before you write

Images can’t be invented at the desk. You’ve got to fetch them.

1. Close your eyes and stand in that place for two minutes. What’s under your feet? What’s humming? Is your neck cold?
2. Write down ten things without choosing.
3. Cross out the ones that anybody would have written: the smell of coffee, the ticking clock, the sun through the blinds.
4. Look at what’s left. Usually there are one or two odd ones. Those are the ones you want.

## Two jobs at once

A picture that only decorates gets skipped. A good one tells us about the place **and** about the person who’s noticing it. Two people wait outside the same office. One sees the plant. The other sees that the plant is made of plastic and has been watered. The second one tells us that somebody in there means well, and that somebody out here is looking very closely.

## Little is more

One strong image per paragraph. If you’ve got three, they fight, and the reader remembers none. And lay it on nouns and verbs, not on adjectives: *the wet, cold, gray, miserable morning* is four attempts. *The dog wouldn’t go out* is a morning.

## Let one come back

If an image turns up a second time, it has got heavier in the meantime. The plastic plant at the beginning is a joke. On the last page, when you’re the one who waters it, it isn’t any more. You need only one of these per essay. Look for it among the things you’ve already got.
""",
[("The kitchen was warm and smelled delicious, and the sunlight was streaming through the window.", "The window was fogged up to the height of my mother, and above that you could see the street.", "One line, and there’s warmth, steam, a person and how tall she is. Nobody had to say “warm.”"),
 ("It was a dark, cold, scary hallway.", "I counted the doors by touching them.", "The darkness is in the hand. So is the fear."),
 ("The hospital was sad and depressing.", "Somebody had drawn a face on the hand-sanitizer. It had been there so long that the smile was worn off.", "We feel how long people wait here, and we feel it without a word like “sad.”")],
[("You only write what can be seen.", "Add a sound or something your skin noticed. One’s enough."),
 ("You stack adjectives.", "Take them all out. Put back the one that you miss."),
 ("The picture’s pretty, but it could be anywhere.", "What’s in this room that wouldn’t be in any other?"),
 ("Every paragraph opens with weather.", "Weather only if it does something to somebody.")],
Try("Ten things with your eyes closed", 10, "Go back to one place in your story, for two minutes, with your eyes closed. Then bring me there with three sentences.",
    ["Two minutes, eyes closed. What’s humming, what’s cold, what does it smell of?", "List ten things. Cross out seven: first all those that anybody would have named.", "Write three or four sentences with what’s left. At most one adjective each.", "Is there something in it that could come back at the end of your essay? Mark it."],
    "You hear it before you see it:", "bring the reader into one place through two senses and one unexpected thing that also says something about the writer",
    ["There’s a sound, a smell or a touch in it.", "There’s one thing that surprises.", "You learn something about me, not only about the place."]),
[("Which image does two jobs?", ["The sky was a beautiful shade of blue.", "He’d ironed a crease into his work pants.", "The room had four walls and a table."], 1, "You see the pants, and you know what the job means to him."),
 ("You’ve got three good images in one paragraph. What now?", ["Keep all three, more is better", "Keep the strongest", "Join them into a longer sentence"], 1, "They take the light away from each other.")],
["Describe your way to school for somebody who can’t see.", "Take a photo of yours and write down what isn’t in it: the sound, the smell, what was said."],
[WORKED], ("specificity", "voice", "technical"), "imagery sensory sights details atmosphere visual scene"),

L("metaphors", "Metaphors", "A good image is a discovery. It lets you see something that you hadn’t noticed before.",
"""
*Life is a journey.* You’ve read that so often that you no longer see a road. *My grandfather’s memory is a house where somebody’s switching off the lights, room by room.* You see it, and you understand something: that the rooms are still there.

A metaphor says that two things are alike which nobody had put side by side. It’s worth its place only if the reader thinks: “Yes, exactly.”

## Take them from your own world

Somebody who repairs bikes thinks in chains that jump off. Somebody who sews knows that every seam has a side you don’t show. Your best images come from what your hands know, for two reasons: they’re exact, and nobody else will have them. A sailor’s metaphor from somebody who’s never been on a boat is a costume.

## Check it twice

1. **Take it literally.** *I was drowning in homework.* Really? Water, no air? If it becomes silly, it’s either worn out or too big.
2. **Look for the place where it limps.** Every comparison limps somewhere. If learning a language is like moving house, what are the boxes? If you find something there, too, you’ve got a strong image. If it falls apart at once, let it go.

## One at a time

*We planted the seeds of a bridge that would light the way.* Three pictures in one sentence, and the reader is standing in a garden, on a building site and in the dark. Decide on one.

## An image that carries the whole essay

It’s possible: a ring with six keys, a pot that’s never washed out, a crossword. Three rules.

- It must really exist in your life. Don’t go shopping for one.
- It turns up at the start, comes back once or twice and has changed by the end.
- **You never explain it.** Not “The keys symbolize my different identities.” If it’s clear, you don’t need to say it. If it isn’t, change the essay and not the sentence.

## Often the plain sentence wins

*He left* is stronger than anything that a door, a wind or an fall could do for it. The more serious the moment, the simpler the words.
""",
[("My brain is like a sponge that soaks up knowledge.", "My brain is like our kitchen drawer: you’ll find what you need, but only while you’re looking for something else.", "Everybody has a sponge. The drawer is an observation, it’s funny, and it fits."),
 ("Moving to a new country was a rollercoaster of emotions.", "For the first year I spoke like somebody walking in borrowed shoes: carefully, and always looking down.", "The shoes tell us what it felt like and how it looked. A rollercoaster tells us only that there was a lot going on."),
 ("The keys on my ring symbolize the many parts of my identity.", "I still carry the key to the apartment on Weaver Street. It opens nothing. I check every morning that it’s there.", "The meaning is in the action. Explaining it would only make it smaller.")],
[("You decorate.", "Ask what the comparison makes clearer. If it’s nothing, take it out."),
 ("You mix two pictures.", "Draw it. If you can’t, it’s two."),
 ("You use one from the common stock: journey, puzzle, tapestry, rollercoaster, blank canvas.", "Say what it was like in plain words. The image often comes by itself then."),
 ("You explain the symbol.", "Delete the explanation and give the essay to somebody. They’ll have understood.")],
Try("From my own workshop", 10, "Explain something that’s hard to explain, a feeling, a person or a change, with something that your hands know well.",
    ["Write down five things that you can do or that you use every day: tools, moves, mistakes that happen.", "Write down what’s hard to explain.", "Try out all five: “It’s like when…” Three of them will be nonsense. That’s part of it.", "Go on with the best one for three or four sentences. Where does it still fit? Where does it limp?"],
    "It’s like when you…", "explain something hard to put into words through one image from the writer’s own everyday life",
    ["The image comes from my own life.", "It’s one image, not two.", "I don’t explain what it stands for."]),
[("Which comparison earns its place?", ["Her smile lit up the room.", "She argues the way other people play chess: silent, and then you’ve lost.", "Life is like a box of chocolates."], 1, "It tells you how she argues, and you hadn’t known it before. The other two you’ve known for years."),
 ("The key in your essay stands for your old home. Do you say so?", ["Yes, or somebody will miss it", "No, show what you do with it", "Only in the last sentence"], 1, "A reader who has found it alone keeps it. One who’s been told forgets it.")],
["Collect worn-out images for a day: in songs, in ads, in conversations.", "Take one from your draft and delete it. Does the sentence get weaker or stronger?"],
[IMAGES, UNC("cliches", "Clichés", "How to notice images that no longer show anything.")], ("voice", "technical", "authenticity"), "metaphor image objects symbols emotions visual unusual"),

L("sentence-variation", "Sentence rhythm", "Long sentences carry, short ones stop. A text needs both, in the right places.",
"""
Count the words of each sentence in a paragraph of yours. If you get 14, 15, 13, 16, 14, you’ve got a refrigerator. It hums, and after a minute nobody hears it any more.

Now listen to this:

> *I’d practiced the sentence on the stairs, on the bus and twice in front of the bathroom mirror, with a pause where she’d probably interrupt me. She opened the door. I said: “Hi.”*

Twenty-six words, then four, then three. The long one takes the run-up, and the short ones are the wall.

## What long sentences are good for

For everything that piles up, runs on, gets out of control: a list of excuses, a night without sleep, a thought that you can’t stop. They carry the reader along with *and* and *because* and commas. But they need a spine. The reader has to know who’s doing what **within the first few words**. Then you can go on for as long as you like.

## What short ones are good for

For the turn. For the decision. For what you’d rather not say. *I didn’t call.* A short sentence says: look here. That’s why there can’t be too many. Six in a row sound like orders.

## Look at the beginnings

*I went… I saw… I thought… I was…* It’s your essay, so “I” is allowed. It gets tiring only when it’s always in the same place. Begin with a place (*In the stairwell*), a time (*By four*), a thing (*The letter*) or with somebody else. Don’t twist yourself, though. If “I” is the natural beginning, leave it.

## How to work on it

1. Read the paragraph aloud and note the number of words behind each sentence.
2. Find the most important sentence. Make it the shortest, or put it after the longest.
3. Join two sentences that belong together. Split one that wants to say two things.
4. Read it again. You should run out of breath where the person in the story does.

Paragraphs have a rhythm as well. One line standing alone after three thick ones makes more noise than an exclamation mark.
""",
[("I walked into the room. I saw my old teacher. I felt very surprised. I did not know what to say.", "She was sitting in the waiting room with her coat on and her shoes polished, exactly as she’d sat behind the desk for six years, and she was the one who looked down first. I said good morning.", "Thirty-four words, then four. The surprise is in the rhythm, so it doesn’t have to be named."),
 ("Although it was difficult for me, I eventually decided that it was important to tell the truth to my parents about the situation.", "I told them. It took from the soup to the coffee.", "The decision is short, as it should be. How hard it was we can read off the meal.")],
[("All sentences have the same length.", "Write the numbers next to them. Double one, halve one."),
 ("You use short sentences everywhere because they sound dramatic.", "Two per page. Otherwise it sounds like a trailer."),
 ("A long sentence loses its way.", "Put person and action at the start. Then hang things on."),
 ("You vary because somebody told you to.", "Vary where something changes. Rhythm follows what’s happening.")],
Try("Long, short", 10, "Write one moment as a sentence of at least 35 words. Put a sentence of at most four after it.",
    ["Choose a moment in which something was building up: a run, a wait, a quarrel, a phone that’s ringing.", "Write the long sentence. Begin with who’s doing what, then let it run.", "Now the short one. What stops it?", "Read both aloud. Then swap the lengths, short first and long afterwards. What changes?"],
    "I ran past…", "let the rhythm of the sentences follow what happens: one long sentence that builds up and a very short one that stops it",
    ["You know at once who’s doing what.", "The short sentence carries the most important thing.", "I had to breathe where the person in it does."]),
[("Four sentences in a row have 15 words. What’s the problem?", ["None, that’s balanced", "They hum, and the important one doesn’t stand out", "They’re too long"], 1, "The eye goes on, but the ear has switched off."),
 ("Where does the short sentence belong?", ["At the beginning of each paragraph", "Where something turns or gets decided", "Wherever a long one was before"], 1, "Short means: look here. So there has to be something there.")],
["Copy a paragraph you love and write down the number of words behind each sentence. Write your own with the same numbers.", "Join two short sentences in your draft with “because.” Is it true? Then you’ve just found a thought."],
[FLOW, UNC("style", "Style", "What makes one sentence sound different from another.")], ("technical", "voice"), "sentence rhythm vary length short"),

L("concision", "Writing tight", "Say it as you would through the closing doors of a train.",
"""
In a tight text every word has something to do. It may still be a long one. You can tell because you can’t take anything out without missing it.

Imagine that your friend is on the train and the doors are closing. You’ve got one sentence. You wouldn’t shout: “I just wanted to take this opportunity to let you know that the keys are currently located under the mat!” You’d shout: “Keys! Under the mat!” Somewhere between the two is a good essay sentence.

## Six usual suspects

1. **Run-ups.** *I think that, It is important to note that, What I realized was that.* Start where the sentence starts.
2. **Twins.** *Hopes and dreams, each and every, help and support.* One of them can go home.
3. **Verbs dressed up as nouns.** *Made a decision* → decided. *Had a conversation* → talked. *Came to the realization* → realized.
4. **There is, there are, it was… that.** *There were three people who helped me* → *Three people helped me.*
5. **Words that make others weaker.** *Very, really, quite, somewhat, kind of, truly.* If you need “very,” the word after it is too weak.
6. **Beginnings of beginnings.** *Began to run, started to feel, tried to explain, was able to finish.* Ran, felt, explained, finished. Unless the attempt is the point.

## Watch one shrink

*It was at that moment that I really began to come to the realization that my grandfather was in the process of slowly losing his memory.* (26 words)

→ *That was when I realized that my grandfather was losing his memory.* (12)

→ *My grandfather asked me who’d painted the picture. He had.* (10)

The first step cuts words. The second replaces them with something better. Always try the second one, too.

## What has to stay

A joke. An odd detail. A repetition that you want. A short “I think” in a place where you really aren’t sure. If you cut until nobody’s left in the text, you’ve cut too much. Don’t ask “Is this needed for the information?” Ask **“Would I miss it?”**
""",
[("Due to the fact that I was not in possession of a car, I made the decision to utilize the bus.", "I had no car, so I took the bus.", "Twenty-one words become nine, and nothing’s gone except for the necktie."),
 ("There were many people in my life who gave me help and support during this very difficult period of time.", "That winter, Mrs. Adeyemi left soup outside our door and never knocked.", "Shorter, and above all somebody’s there now."),
 ("I began to start to feel somewhat nervous.", "I got nervous.", "Three run-ups for one feeling. One verb’s enough.")],
[("You cut the details and keep the frame.", "The other way around. The frame is what goes."),
 ("You make every sentence as short as possible.", "Tight isn’t choppy. A long sentence can be tight."),
 ("You cut while you’re writing.", "Let the first draft talk. Clean up afterwards."),
 ("You replace a short word with an impressive one.", "Use is shorter than utilize, and it means the same.")],
Try("Half of it", 10, "Take a passage of yours of about 100 words and say the same thing in 50. Then put back what you miss.",
    ["Copy a passage from a draft, or tell quickly what happened to you today.", "Mark the six suspects.", "Write it new, in half as many words. Don’t look at the first version while you do it.", "Compare. What do you miss? Put exactly that back."],
    "", "say what the longer version said in half the words, without losing what makes it the writer’s own",
    ["None of the six suspects is left.", "The odd detail is still there.", "It still sounds like me."]),
[("Which is the tightest version that still says everything?", ["In my personal opinion, I believe that it was unfair.", "It was unfair.", "It was, to a certain degree, rather unfair."], 1, "Whose opinion would it be, if not yours?"),
 ("What should you cut last?", ["The run-up to the sentence", "The odd detail that only you know", "The second of two twins"], 1, "It costs eight words and carries the paragraph.")],
["Set yourself a price: every word costs a cent. What would you save on?", "Search your draft for “that.” You can do without about every second one."],
[UNC("conciseness-handout", "Writing Concisely", "Where extra words hide, with many before-and-after sentences."), VERBS], ("concision",), "words cut weight unnecessary concise pronouns modifiers"),

L("transitions", "Transitions", "The best bridge is a thing, a word or a reason that’s already there.",
"""
*Furthermore. Moreover. In addition. Additionally.* These words don’t connect anything. They only claim that there’s a connection. If one paragraph really leads to the next, you don’t need them. If it doesn’t, they won’t help.

So look first at what comes after what. Then at the seam.

## Five seams that hold

1. **Hand over a word.** The last line has a key in it. The next begins: *The key was for…* The reader steps across without noticing.
2. **But and so.** The two strongest words in the language for this job. They say at once whether something’s going against what came before or follows from it.
3. **A signpost of three words.** *Two winters later. At the clinic. That same evening.* It’s enough for any jump in time or space.
4. **A question that the next paragraph answers.** *Nobody asked where the money had gone.* New paragraph: *It was in my sock.*
5. **A hard cut.** No bridge at all. One scene stops and another begins, and the reader makes the connection. It works if the two have something to say to each other: *My mother signs the form without reading it.* New paragraph: *I read everything. The back of the cereal, the small print on the bus.*

## Known first, new afterwards

Inside a paragraph there’s a simple rule. Begin a sentence with something the reader already has, and put what’s new at the end. *We bought a boat. **The boat** had belonged to a dentist. **The dentist** had never been out in it.* Every sentence picks up the hand of the one before.

## Too much glue

Not every seam needs to be closed. When you write *because of this, as a result, and this is why* everywhere, you’re treating the reader like somebody who can’t count to three. Leave out half of them and read it aloud. What still holds didn’t need any glue.
""",
[("Furthermore, another activity that I am passionate about is cooking.", "The choir ends at eight. At half past I’m standing in my aunt’s kitchen, still humming, and she hands me the onions.", "Time and the humming carry us from one world into the other. The connection is in the person."),
 ("In addition to that, I also learned about responsibility when my brother was born.", "Then my brother was born, and I was the one who knew where everything was.", "“Then” is enough. Responsibility is shown, and nobody has to announce it."),
 ("I love chemistry. Similarly, I also love baking.", "In the lab I’m not allowed to taste anything. That may be why I bake.", "Now the two have something to do with each other, and it’s funny.")],
[("You glue with “furthermore” and “moreover.”", "Delete the word. If something’s missing now, what’s missing is a thought."),
 ("You announce what’s coming next.", "Go there. The reader is already on the way."),
 ("You jump without a signpost.", "Three words: when, or where."),
 ("Every paragraph starts with a date.", "Use the hand-over. A thing or a word from the last line.")],
Try("Hand it over", 10, "Take two passages of yours that have nothing to do with each other, and find a thing, a word or a reason that leads from one to the other.",
    ["Write the last sentence of one passage and the first sentence of the other.", "List what’s in the first passage: things, sounds, words, people. Does one of them fit into the second?", "Write three versions of the seam: a word handed over, “but” or “so,” a hard cut.", "Choose, and write the last two sentences before it and the first two after it."],
    "", "lead from one passage to another through something that is already there: a thing, a word, a cause or a clean cut",
    ["No “furthermore,” no “in addition.”", "The connection’s true, not just put on.", "I read it aloud and didn’t stumble at the seam."]),
[("What connects two paragraphs best?", ["“Moreover”", "Something from the first that turns up in the second", "A summary of the first"], 1, "Then it’s one text and not two pieces with tape in between."),
 ("Can you go without any transition?", ["No, that’s a mistake", "Yes, if the two scenes have something to say to each other", "Only in poems"], 1, "A hard cut makes the reader think. There has to be something to find.")],
["Read only the first and last sentences of your paragraphs, one after the other. Where’s a step missing?", "Delete all linking words in one paragraph. Put back only those that you really miss."],
[UNC("transitions", "Transitions", "How connections between ideas work, with a table of words for each kind."), FLOW], ("structure", "technical"), "transitions connect associative sections connective linking"),

L("strong-verbs", "Strong verbs", "The verb is the engine. If it’s idling, the prettiest adjectives won’t move the sentence.",
"""
*There was a feeling of tension in the room.* Who’s doing what? Nobody’s doing anything. *My uncle turned the volume down.* Now something’s happening, and the tension is there as well.

## Find the ones that are idling

Go through a paragraph and circle every *was, were, had, made, got, did, went, there was.* They aren’t forbidden. But if more than half of your verbs are circled, the paragraph is standing still. For each circle ask: **who’s doing what here?**

- *My grandmother was in the garden* → *My grandmother argued with the beans.*
- *There was a long line* → *The line reached the bakery.*
- *I had a lot of respect for him* → *I stopped chewing gum when he came in.*

## Set the hidden ones free

Often the real verb has crept into a noun: *made a decision, gave an explanation, had an argument, did an analysis.* Fetch it out: *decided, explained, argued, analyzed.* The sentence gets shorter, and somebody’s doing something again.

## Exact, not loud

A strong verb isn’t an unusual one. *Said* is better than *exclaimed*, *opined* or *articulated*, because nobody notices it, and what’s been said stands out. *Walk* is fine, too, as long as they just walk. Change it only if it was different: she limped, he trailed behind us, they marched.

A sign that you need a more exact one is an adverb next to it. *Walked slowly* → *shuffled*, or *dawdled*, or *crept.* Three quite different people. Which one was it?

## Who did it?

*Mistakes were made. The vase got broken. It was decided that I would stay.* These sentences are hiding somebody. In an essay about yourself you may be the one. *I broke the vase* is a stronger sentence, because it costs something.

There’s one good reason to leave somebody out: when you truly don’t know who it was, or when that’s the point. *Every spring, the bench had been painted.*
""",
[("There was a lot of excitement among my family members when the letter arrived.", "My sister read the envelope aloud, including the zip code.", "One verb, one person, and we’ve got the excitement of a whole family."),
 ("I was responsible for the organization of the event.", "I booked the hall, borrowed forty chairs and lied to my mother about the price.", "Three verbs, three pictures. “Was responsible” had room for none of them."),
 ("He walked angrily out of the room.", "He closed the door so quietly that we all looked up.", "The exact verb isn’t always the loud one.")],
[("You take the thesaurus instead of the memory.", "Not: what’s another word for “walk”? But: how did she walk?"),
 ("Everybody exclaims, whispers and sighs.", "“Said.” Or nothing at all, if it’s clear who’s talking."),
 ("You try to, begin to, manage to.", "Do it."),
 ("You disappear into “we” or “it was decided.”", "Who? If it was you, say so.")],
Try("Who’s doing what?", 8, "Describe the busiest five minutes of your week, without “was,” “were,” “had” or “there.”",
    ["Choose the five minutes: the door in the morning, the kitchen at seven, the end of a game.", "Write them quickly, just as they come.", "Circle every was, were, had, there. Ask: who’s doing what?", "Write it again, about 90 words, with a person or a thing that acts in each sentence."],
    "At ten to eight, my brother…", "make somebody or something act in every sentence, with exact and simple verbs",
    ["Not a single “was” or “there were.”", "The verbs are exact, not showy.", "You’d know the people by what they do."]),
[("What’s wrong with “A decision was made to close the club”?", ["Nothing", "It hides who decided", "“Closed” is too weak"], 1, "Who was it? That’s where the story is."),
 ("Which verb fits best for a quiet sentence that somebody says?", ["articulated", "said", "vocalized"], 1, "Nobody hears “said.” That’s its strength: you hear the sentence.")],
["Take a sentence with an adverb and look for the verb that makes it unnecessary.", "Describe a machine by what it does, and don’t say what it’s called."],
[VERBS, UNC("word-choice", "Word Choice", "How to find the word that you really mean.")], ("technical", "concision"), "verb nouns adjectives plain modifiers action exact"),

L("pacing", "Pacing", "You decide how long a second lasts.",
"""
In life, three years take longer than three seconds. On the page you can turn that around. *We lived there for three years.* Done. *I had the receiver in my hand. It was still warm from my mother’s ear.* And we’re standing in one single second, with nobody breathing.

**Where you slow down, there’s something important.** Readers know that without ever having learned it. That’s why it’s confusing if you spend half a page on the journey and one sentence on the moment for which you made it.

## Measure it

Write two numbers next to every paragraph: how long it took in life, and how many words you’ve given it. Then you’ll see it at once.

> *The drive there: 4 hours, 130 words. The conversation: 5 minutes, 25 words.*

That’s how most first drafts look, because arriving is easy to write and the conversation isn’t. Turn the numbers around.

## How to slow down

- Take small steps: not *I called him*, but the receiver, the dialing, the ringing, the third ring.
- Let somebody speak.
- Look at something that doesn’t matter. People in important moments always look at the wrong thing: the pattern on the carpet, a crumb on his collar.
- Put the thought in that went through your head, just there.

## How to speed up

- Sum up: *By spring we’d stopped asking.*
- Make a list: *Three schools, two dogs, one winter without heating.*
- Leave it out. *The next time I saw him he had a beard.* Nobody asks what was in between.

## In late, out early

Go into a scene as late as you can. Not when you get up, not when you ring the bell. When she says: “Sit down.” And go out before it’s over. You don’t have to say goodbye to anybody. The last thing that’s said or done in a scene stays in the room, so stop on something that deserves it.

## Stop before it turns

The best place for a pause is just before the decision. Two sentences are enough, in which nothing happens but the clock, a dog, a hand on a door. That’s where the reader leans forward.
""",
[("After a four-hour drive with several stops, we arrived, unpacked our bags and had dinner. Then my grandfather told me he was selling the house.", "My grandfather waited until I had my mouth full. “I’ve sold it,” he said. I went on chewing. It took a very long time.", "The journey is gone. We’re in the middle of it, and the chewing stretches the moment."),
 ("I thought about it for a while and finally pressed send.", "I read it once more. I took out an exclamation mark. I put it back in. Then I went and made a sandwich, and on the way I pressed send.", "Four small steps, and we wait with them. That’s what deciding feels like.")],
[("The way there is longer than the thing itself.", "Cut the way there. Begin when somebody says something that matters."),
 ("The turn stands in half a sentence.", "Give it the most words in the essay."),
 ("Everything runs at the same speed.", "Sum up one part in a single line. Slow another one down to seconds."),
 ("The scene fades out: goodbye, going home, sleep.", "Stop at the last thing that counts.")],
Try("One minute, one hundred and fifty words", 12, "Choose the most important minute of your story and make it last 150 words. Everything that came before gets one sentence.",
    ["One sentence for everything that came before.", "Write down what your hands did in that minute, what you looked at, what was said, what you thought.", "Put them in order and write 150 words.", "Just before the turn, put two sentences in which nothing happens."],
    "By then we’d already…", "stretch the most important minute of a story in small steps, after summing up everything before it in one sentence",
    ["What came before takes one line.", "I notice something unimportant in it.", "There’s a pause before the turn."]),
[("Your essay has 200 words about the journey and 30 about the conversation. What does the reader think?", ["That the journey’s important", "That you like being thorough", "Nothing in particular"], 0, "Length means importance. Turn it around."),
 ("When do you go into a scene?", ["When you’re getting ready for it", "As late as you can", "On the evening before"], 1, "The reader catches up in a second. They like doing it.")],
["Write the two numbers next to each of your paragraphs.", "Tell five years of your life in one sentence with three things in it."],
[WORKED], ("narrative", "structure", "opening"), "moment scene limit turning description space withholding"),

L("avoiding-cliches", "Beyond clichés", "A cliché was once so good that everybody took it. That’s exactly why nobody sees anything in it now.",
"""
*I stepped out of my comfort zone.* What did you see when you read that? Probably nothing. Your eye went across it as it goes across a “No smoking” sign. It may even be true. It just doesn’t stop anybody.

There are three kinds, and the third is the most dangerous.

## 1. Phrases

*Blood, sweat and tears. Think outside the box. A blessing in disguise. Opened my eyes. Made me who I am today. The rest is history.* They come by themselves, especially when you’re tired. Get yourself used to being suspicious of anything that comes by itself.

## 2. Ready-made feelings

*My heart sank. Butterflies in my stomach. Time stood still. A single tear.* You did feel something. But it was more particular than this.

## 3. Ready-made stories

- The injured athlete who fights their way back.
- The trip to a poor country where the people have so little and are so happy.
- The grandparent whose death teaches us to live every day to the full.
- *I wanted to help them, but in the end they helped me.*

They’ve happened to many people, and they may have happened to you. **You don’t have to give up the topic.** You have to leave the path that everybody takes through it.

## The way out

Ask **“What was it really like?”** Three times.

*My heart sank when I saw the list.* What was it really like? *I looked for my name, and it wasn’t there.* What was it really like? *I looked under a different letter, as if they’d got the alphabet wrong.* There you are.

Two more ways:

- **Say where it wasn’t true.** *Everybody says that you grow through an injury. I got mean.*
- **Look at the edge of the story.** Not the game, but the drive home. Not the funeral, but who did the dishes.

## Don’t go to the other extreme

You don’t have to be original in every line. “It was raining” isn’t a cliché, it’s weather. Plain is always allowed. Only the ready-made isn’t.
""",
[("Stepping out of my comfort zone taught me that anything is possible if you put your mind to it.", "I stood outside the door for so long that the light in the corridor went off. I had to wave to get it back.", "Three phrases have turned into one embarrassing, funny, true moment."),
 ("The people there had so little, yet they were so happy.", "The boy I was supposed to be teaching corrected my spelling. He charged me a pencil.", "He’s no longer “the people there.” He’s somebody, and he’s in charge."),
 ("My heart sank when I saw that I hadn’t made the team.", "I looked for my name under a different letter, as if they’d got the alphabet wrong.", "Nobody else has done that in an essay. But everybody knows the feeling.")],
[("You’re avoiding a topic because it’s common.", "Keep it. Look for the part that’s only yours."),
 ("You replace a cliché with something artificial.", "Replace it with what happened."),
 ("You put it in quotation marks, as a joke.", "It’s still there. Take it out."),
 ("The last paragraph is full of them.", "That’s where they gather. Go through it word by word.")],
Try("What was it really like?", 10, "Take a sentence that you’ve read a hundred times, and that’s true for you all the same. Ask it three times what it was really like.",
    ["Choose one: “I stepped out of my comfort zone,” “It opened my eyes,” “They helped me more than I helped them,” or one from your draft.", "Ask: what was it really like? Write one sentence. Ask again. And again.", "Take the third answer and write the moment around it, in about 80 words.", "If the opposite of the phrase was a bit true as well, put that in."],
    "Actually, …", "replace a worn-out phrase with what really happened, as exactly as the writer remembers it",
    ["The phrase isn’t in it any more.", "Something in it is a bit embarrassing or funny.", "I’ve never read it like this before."]),
[("What do you do with a topic that many people choose?", ["Drop it", "Keep it and leave the usual path through it", "Make it more extreme"], 1, "Topics don’t wear out. Ways through them do."),
 ("Which of these is a cliché?", ["It was raining.", "It was raining cats and dogs.", "It was raining into my left shoe."], 1, "“It was raining” is plain, and the left shoe is exact. Only the cats and dogs come ready-made.")],
["Go through your draft and mark everything that you’ve read somewhere else before.", "Write the cliché version of your essay in five sentences, on purpose. Then you’ll know where not to go."],
[UNC("cliches", "Clichés", "Why they weaken a text, and questions that help you replace them.")], ("authenticity", "voice"), "clichés cliché generic unoriginal overused predictable expected"),

L("dialogue", "Dialogue", "One sentence that somebody really said can do the work of a whole paragraph.",
"""
*My coach was a strict but caring person.* Or:

> *“You’re late,” she said, and handed me her gloves.*

Nine words, and we’ve got the strictness, the care and the cold.

## Which line?

Not the one with the information in it. The one **that only this person would have said**. Everybody says “I’m proud of you.” Only my uncle says: “Well. Nobody died.” To find it, think of somebody and listen: what do they say again and again? What did they say when you’d expected something quite different?

## Six rules

1. **Few lines.** One to three in a whole essay are usually enough. It’s an essay, and not a play.
2. **No hello.** Go in when it gets interesting.
3. **“Said” is enough.** Or an action in its place: *“It’s nothing.” He put his hand in his pocket.*
4. **Let them miss each other.** People rarely answer the question. *“Are you coming back?”* *“There’s soup in the freezer.”* What she doesn’t say is the loudest thing in the room.
5. **Leave out your own clever reply.** It’s stronger if you had none.
6. **New speaker, new line.** The comma goes inside the quotation marks: *“Sit down,” she said.*

## Only what was said

It’s an application, so stay honest. Nobody expects you to remember every word. But the sentence has to have been said, or something very close to it. If you aren’t sure, write what you do remember: *He said something about the weather, and I knew that it was bad.* Don’t put a speech into anybody’s mouth so that it suits your essay. You can hear it, too: people don’t talk in lessons.

## Another language

Leave the word as it was if it carries something, and let the sentence explain it: *“Yavaş,” my grandmother says whenever I run: slowly.* One or two words like that open a door. Ten close it.

## Where it works best

At the beginning, if it’s odd. At the turn, because it slows everything down. And at the end, if it leaves something open. In the middle of an explanation it’s often in the way.
""",
[("My mom told me that I should always believe in myself and never give up on my dreams.", "“If you’re going to cry,” my mother said, “do it over the onions. Then it’s useful.”", "The first could be on a poster. The second could only be her."),
 ("“Hello, how are you?” he asked. “I’m fine, thank you,” I answered. “I have some bad news,” he said.", "“Do you like the car?” my father asked. He’s never asked me that before.", "No hello, no announcement. That something’s wrong we notice from the question."),
 ("He apologized sincerely for everything he had done.", "“I’ve fixed your bike,” he said.", "Some people apologize like that. Everybody has understood it.")],
[("Your characters explain the plot to each other.", "Nobody says: “As you know, we’ve been neighbors for ten years.” Tell it, or leave it out."),
 ("Somebody says your lesson out loud.", "Let them say something else, and let the reader hear it."),
 ("Every line has a verb of its own: exclaimed, chuckled, retorted.", "Said. Or an action."),
 ("Half the essay is conversation.", "Keep the one line that you’d still know in a year.")],
Try("Only they would say that", 10, "Write down a sentence that somebody said to you and that you’ve never forgotten. Then the ten seconds around it.",
    ["List three people and one sentence each that only they would say.", "Choose the one that surprised you.", "Write the ten seconds: what were they doing, what did you do, what did nobody say? About 80 words, with that single line of speech.", "Read it aloud. Would they recognize themselves?"],
    "“", "let one real sentence that somebody said show who they are, with only what is needed around it",
    ["It was really said, or something very close to it.", "Only this person would put it like that.", "I haven’t explained what it means."]),
[("Which line belongs in an essay?", ["“Hello, how was your day?”", "“You sing like somebody who’s apologizing.”", "“Always follow your dreams.”"], 1, "It’s about you, only one person would say it, and it hurts a little."),
 ("You don’t remember the exact words any more. What do you do?", ["Invent something fitting", "Write what you do remember, and say so", "Leave out the person"], 1, "It stays true, and “something about the weather” can be stronger than a quotation.")],
["Listen for a day. Write down three sentences that somebody really said.", "Take a conversation from your draft and delete everything but one line."],
[WORKED], ("character", "voice", "opening"), "quotations dialogue anecdotes quotes characters line"),

L("reflection-technique", "Writing a thought", "How to get thinking onto the page without the words “I realized.”",
"""
Scenes are easy to picture. Thoughts aren’t. So people announce them: *This made me realize that… I learned that… It taught me the importance of…* That’s like saying “Now I’m going to tell a joke.”

**Take the announcement away and leave the thought.** Not: *I realized that I had been unfair to him.* But: *I’d been unfair to him.* Four words shorter, and the reader is there when it happens.

## Five ways to let us watch

1. **Beside the hand.** You’re doing something, and the thought comes along. *I counted the chairs again. If nobody came, at least there’d be the right number of nobody.*
2. **Two times at once.** What you thought then, and what you think of it now. *I called it helping. I’d call it something else today.*
3. **The question, word for word.** *Who was I being so careful for?* One per essay, at the point where you really asked yourself. Never one that you answer in the next line.
4. **The correction.** *It was his fault. No. It was his fault for the first ten minutes.* There’s nothing in which you can watch somebody think as well as in this.
5. **Perhaps.** *Perhaps she’d known the whole time.* It’s honest, and it opens a window.

## How much?

After a scene of five or six sentences, one or two of thought are about right. All scene is a film without anybody in it. All thought is a lecture. And the thoughts should get bigger toward the end: at first about this moment, later about you, at the very end perhaps about something that’s true for others too.

## Don’t say what we’ve seen

If the scene has shown that you were ashamed, don’t write that you were ashamed. A thought has to **add** something that couldn’t be seen: a comparison, a doubt, a memory, what you were hoping for in secret.

## A paragraph, taken apart

> *My mother asked what the doctor had said. “He’s not worried,” I said.* (scene) *It was nearly true. He’d said that he wasn’t worried yet.* (correction) *I’d thought that translating meant finding the right word.* (then) *I’d found it. I just didn’t hand it over.* (now)

No “I realized” anywhere, and we’ve understood everything.
""",
[("This experience made me realize that I had been selfish.", "I’d told everybody that I was doing it for her. She was the only one who’d never asked me to.", "The realization takes place in front of us. The word for it isn’t needed."),
 ("I learned that it is important to listen to others.", "He told me the same story again, and for the first time I noticed what he always leaves out.", "There’s listening in it, and what came of it."),
 ("I wondered: What is the meaning of community?", "Who was I being so polite for? The room had been empty for ten minutes.", "A real question, at a real moment, and a bit funny.")],
[("“I realized,” “I learned,” “It taught me.”", "Delete it, and what’s left is the thought. If nothing’s left, there wasn’t one."),
 ("All the thinking is at the end.", "Take two sentences from there and put them where they first occurred to you."),
 ("You repeat what we’ve just seen.", "Say something that the camera couldn’t have filmed."),
 ("You ask big questions that nobody asks themselves.", "Take the one that really went through your head, even if it was silly.")],
Try("Without “I realized”", 10, "Take a moment in which you understood something. Tell it so that we understand it with you, without the words realize, learn, teach, understand.",
    ["Three sentences of scene. What are you doing with your hands?", "Then try all five ways, one sentence each: beside the hand, two times at once, the question, the correction, perhaps.", "Keep the two that say the most, and put them next to the action that belongs to them.", "Read it. Does any sentence say what we’ve already seen? Out."],
    "I kept on…", "let the reader watch a thought arise next to an action, without announcing it",
    ["None of the four words is in it.", "One sentence corrects or doubts something.", "The thought says something that you couldn’t have filmed."]),
[("Which sentence lets us watch a thought?", ["I learned the value of honesty.", "It was nearly true. That’s what I liked about it.", "Honesty is the best policy."], 1, "Somebody has caught themselves, and we were there."),
 ("The scene has shown that you were ashamed. What comes next?", ["“I felt very ashamed.”", "Something that nobody could see from outside", "The moral"], 1, "Otherwise you’re saying it twice, and the second time’s weaker.")],
["Search your draft for “realize” and “learn.” Delete, and see what stands there now.", "Write a paragraph about something that you still don’t understand. Use “perhaps” twice."],
[WORKED], ("reflection", "technical"), "insight interpretations reflection thought moment telling lesson"),
]
