/** What can be said about a whole draft without the AI: about its own words, with the place. */
import { countWords } from "./api";

export type Check = { title: string; text: string; words?: string; part?: number };

const RUN_UP = /^(?:["“]|(?:ever )?since i (?:was|can)|ever since|as long as i can remember|from a (?:very )?young age|as a (?:young )?(?:child|kid)|growing up|throughout (?:history|my life)|in today['’]s|(?:the )?(?:oxford |merriam)?[\w-]*\s?(?:dictionary|webster)|i (?:am|have always been) (?:a )?passionate|have you ever)/i;
const MORAL = /[^.!?\n]*\b(?:taught me|i (?:have )?learned (?:that|how|to|the)|i realized that|i realised that|in conclusion|to conclude|all in all|made me who i am|shaped (?:me|who i am)|changed my life)\b[^.!?\n]*[.!?]?/i;
const LABELS = /\b(passionate|hard-?working|dedicated|resilien(?:t|ce)|leadership|determination|compassionate|perseverance|open-minded|well-rounded|unique|diverse)\b/gi;
const PADDING = /\b(very|really|truly|extremely|incredibly|actually|basically|definitely|literally|just)\b/gi;
const sentences = (t: string) => t.match(/[^.!?\n]+[.!?]*["”’]?/g)?.map((x) => x.trim()).filter(Boolean) ?? [];
const most = (all: string[]) => Object.entries(all.reduce<Record<string, number>>((n, w) => ({ ...n, [w.toLowerCase()]: (n[w.toLowerCase()] ?? 0) + 1 }), {})).sort((a, b) => b[1] - a[1]);

export function checks(parts: { name: string; text: string; most: number }[], limit: number, college?: string): Check[] {
  const full = parts.map((p) => p.text.trim()).filter(Boolean), text = full.join("\n"), n = countWords(text), out: Check[] = [], at = (w: string) => parts.findIndex((p) => p.text.includes(w));
  if (!full.length) return out;
  if (n > limit) {
    const big = parts.map((p, i) => ({ i, over: countWords(p.text) - p.most })).sort((a, b) => b.over - a.over)[0];
    out.push({ title: `${n - limit} words over the limit`, text: big.over > 5 ? `“${parts[big.i].name}” took the most room: ${big.over} words more than planned. Begin cutting there.` : "Cut a whole thought rather than single words.", part: big.i });
  } else if (n < limit * 0.55) out.push({ title: `${n} of ${limit} words`, text: "There is room. Go back to the moment and stay in it longer; don’t add another topic." });
  const empty = parts.findIndex((p) => !p.text.trim());
  if (empty >= 0) out.push({ title: `“${parts[empty].name}” is still empty`, text: "Write it, or leave it out on purpose. Then read the parts before and after it together.", part: empty });
  const first = sentences(full[0])[0] ?? "", run = RUN_UP.exec(first);
  if (run) out.push({ title: "The first sentence takes a run-up", text: "Many essays begin like this. Try beginning with your second or third sentence.", words: first, part: at(first) });
  const end = full[full.length - 1], moral = MORAL.exec(end)?.[0]?.trim();
  if (moral) out.push({ title: "The ending explains itself", text: "Cover this sentence with your hand and read the rest. If nothing is missing, leave it out.", words: moral, part: at(moral) });
  const labels = most(text.match(LABELS) ?? []);
  if (labels.length) { const w = labels[0][0], here = sentences(text).find((x) => x.toLowerCase().includes(w)) ?? w; out.push({ title: `“${w}” is a name for it`, text: "What did you do that shows it? If the essay shows it already, the word can go.", words: here, part: at(here) }); }
  const all = sentences(text), mine = all.filter((x) => /^["“]?I\b/.test(x));
  if (all.length >= 8 && mine.length / all.length > 0.45) out.push({ title: `${mine.length} of ${all.length} sentences begin with “I”`, text: "Turn a few around: begin with the place, the thing or the other person." });
  const pads = text.match(PADDING) ?? [];
  if (pads.length >= 4) out.push({ title: `${pads.length} small words that carry nothing`, text: `${most(pads).slice(0, 3).map(([w, c]) => `${w} (${c})`).join(", ")}. Most sentences are stronger without them.` });
  const long = [...all].sort((a, b) => countWords(b) - countWords(a))[0];
  if (countWords(long) > 45) out.push({ title: `A sentence of ${countWords(long)} words`, text: "Read it in one breath. Where you run out of air, make two of it.", words: long, part: at(long) });
  if (college && !text.toLowerCase().includes(college.toLowerCase()) && !text.includes(college.split(" ")[0])) out.push({ title: "The college isn’t named", text: `Nothing in it says that this is about ${college}. Which sentence could only be about this one?` });
  return out;
}
