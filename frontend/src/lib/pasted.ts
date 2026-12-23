/** A draft as it comes from elsewhere: copied out of Google Docs, Word or a PDF, or read from a file. */

const JOINED = ["ff", "fi", "fl", "ffi", "ffl", "st", "st"]; // U+FB00 to U+FB06

/** The same words without what only matters for printing: joined letters and invisible hyphens. With them "first" isn't found, and words are counted wrong. */
export const tidy = (s: string) => s.replace(/[\uFB00-\uFB06]/g, (c) => JOINED[c.charCodeAt(0) - 0xfb00]).replace(/[\u00AD\u200B\u2060\uFEFF]/g, "");

/** Its paragraphs. Google Docs and Word put one line break between two of them. A PDF puts one at the end of every printed line: those lines are joined again. */
export function paragraphsOf(text: string): string[] {
  const lines = tidy(text.replace(/\u00AD[ \t]*\r?\n[ \t]*/g, "")).split(/\r\n?|[\n\v\f\u2028\u2029]/).map((l) => l.replace(/\s+/g, " ").trim());
  const next = (i: number) => (lines[i] && lines[i + 1]) || "";
  const goesOn = (i: number) => /^\p{Ll}/u.test(next(i));
  const needed = (i: number) => lines[i].length + 1 + next(i).split(" ", 1)[0].length; // the width with one more word: what didn't fit on a printed line
  const breaks = lines.map((_, i) => i).filter((i) => next(i)), cut = breaks.filter(goesOn).map(needed).sort((a, b) => a - b);
  const full = 0.96 * (cut[Math.floor(cut.length / 10)] || 0);
  const printed = full > 35 && cut.length * 4 >= breaks.length && lines.every((l) => l.length <= 160); // not a poem, and not one line per paragraph
  // A line with room for one more word ended because the paragraph did, if a sentence ends there too, or because it is a title.
  const over = (i: number) => needed(i) < (/[.!?…:]["”’')\]]*$/.test(lines[i]) ? full : full * 0.6);
  const out: string[] = [];
  lines.forEach((l, i) => {
    if (!l) return;
    if (printed && i && next(i - 1) && (goesOn(i - 1) || !over(i - 1))) out[out.length - 1] += (/\w-$/.test(lines[i - 1]) ? "" : " ") + l;
    else out.push(l);
  });
  return out;
}
