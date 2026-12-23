// node --test frontend/e2e/pasted.test.mjs
// A draft comes from somewhere else: its paragraphs and words have to arrive as they were there.
import assert from "node:assert/strict";
import test from "node:test";
import { paragraphsOf, tidy } from "../src/lib/pasted.ts";

const ESSAY = ["I didn’t mean to count them. “Eleven,” my aunt said, and she was right about all of them, even the one who only comes when it rains and never says her name to anyone. I wrote the number down anyway.",
  "The pool opens at five. I unhook the ropes while the water is still flat and nobody has spoken yet, and the office light is the only light in the building.",
  "By six the retired mail carrier has done forty laps, and the twin sisters have argued about who touched the wall first. I don’t swim. I’m the one who holds the door."];
/** The same as a PDF viewer copies it: a break at the end of every printed line. */
const printed = (paragraphs, width) => paragraphs.map((p) => p.split(" ").reduce((lines, w) => { const l = lines.at(-1); if (l && l.length + 1 + w.length <= width) lines[lines.length - 1] = `${l} ${w}`; else lines.push(w); return lines; }, []).join("\n")).join("\n");

test("Google Docs and Word: one line break, or an empty line, between two paragraphs", () => {
  for (const between of ["\n", "\r\n", "\n\n", "\r\n \r\n"]) assert.deepEqual(paragraphsOf(ESSAY.join(between)), ESSAY);
});

test("a PDF: the printed lines are joined again, the paragraphs stay", () => {
  for (const width of [60, 75, 92]) assert.deepEqual(paragraphsOf(printed(ESSAY, width)), ESSAY, `lines of ${width}`);
  assert.deepEqual(paragraphsOf(printed(ESSAY, 80).replace("\nBy six", "\n\nBy six")), ESSAY); // without the empty line it can't be told there: the line before is full
  assert.deepEqual(paragraphsOf(printed(["The Rope Keeper", ...ESSAY], 75)), ["The Rope Keeper", ...ESSAY]);
});

test("a hyphen at the end of a printed line stays, an invisible one goes", () => {
  assert.deepEqual(paragraphsOf("The office was quiet and the coffee machine was a well-\nknown troublemaker, so my grand\u00ad\nfather and I sat down and we - both of us -\nwaited for it to stop its noises."),
    ["The office was quiet and the coffee machine was a well-known troublemaker, so my grandfather and I sat down and we - both of us - waited for it to stop its noises."]);
});

test("a poem and a conversation keep their lines", () => {
  for (const lines of [["The rope", "holds the lane", "holds the water", "holds me"], ["“Eleven,” my aunt said.", "“Twelve,” I said.", "She laughed."]]) assert.deepEqual(paragraphsOf(lines.join("\n")), lines);
});

test("joined letters become letters again, and nothing else changes", () => {
  assert.equal(tidy("The o\ufb03ce: \ufb01rst, \ufb02at, di\ufb00erent, ba\ufb04ed, grand\u00admother 🍚 ngữ"), "The office: first, flat, different, baffled, grandmother 🍚 ngữ");
  assert.deepEqual(paragraphsOf(" \n\n "), []);
});
