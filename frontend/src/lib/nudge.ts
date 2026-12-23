/** What an answer still hides, said about its own words. No AI: a few kinds of words that tell a reader nothing. */
const LABEL = /\b(passionate|passion|hard-?working|dedicated|dedication|resilien(?:t|ce)|leadership|leader|determined|determination|compassion(?:ate)?|empath(?:y|etic)|perseverance|motivated|creative|creativity|curious|curiosity|responsib(?:le|ility)|diligent|open-minded|driven|confident|confidence|ambitious)\b/i;
const FEELS = /\b(?:I|we) (?:was|were|felt|feel|am|got) (?:so |very |really |extremely )?(happy|sad|angry|nervous|excited|scared|proud|lonely|grateful|devastated|overwhelmed|anxious|afraid|amazed|inspired|humbled)\b/i;
const MANY = /\b(a lot of|a lot|lots of|many|several|various|countless|numerous|tons of)\b/i;
const VAGUE = /\b(things|thing|stuff|something|somehow|some kind of|sort of)\b/i;
const EVER = /\b(always|never|every day|every time|all the time|constantly)\b/i;
const EVERYONE = /\b(everyone|everybody|everything|people|others|nobody ever)\b/i;
const STRONG = /\b(very|really|extremely|truly|incredibly|absolutely|totally)\b/i;
const LESSON = /\b(taught me (?:that|the|how|to)|I learned (?:that|the|how|to)|made me who I am|changed my life|shaped me)\b/i;

export type Nudge = { word: string; say: string };

const ASKS: [RegExp, (w: string) => string][] = [
  [LABEL, () => "is a name for it. What did you do?"],
  [LESSON, () => "says that there was a lesson. What do you do differently since?"],
  [FEELS, () => "names the feeling. How could somebody have seen it?"],
  [MANY, () => "How many, or which ones?"],
  [VAGUE, () => "What was it, exactly?"],
  [EVER, () => "Take one time."],
  [EVERYONE, () => "Who, for example?"],
  [STRONG, () => "Leave it out, or say how somebody could tell."],
];

/** The first word worth another look, and what to ask about it. `passed`: words the student has decided to keep. */
export function nudge(text: string, passed: string[] = []): Nudge | null {
  for (const [r, say] of ASKS) {
    const m = r.exec(text), word = m?.[1] ?? m?.[0];
    if (word && !passed.includes(word.toLowerCase())) return { word, say: say(word) };
  }
  return null;
}
