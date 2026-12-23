"use client";
import { motion } from "framer-motion";
import * as React from "react";
import { AnimatedNumber } from "@/components/motion";
import { useFetch } from "@/components/auth";
import { Button, Spinner } from "@/components/ui";
import { cn } from "@/lib/api";

type Locate = (text: string, turn?: number) => boolean;
type Sentence = { words: number; text: string };
const many = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;

/** What the lengths say, in one or two sentences. */
function said(all: Sentence[]): string {
  const n = all.map((s) => s.words), mean = n.reduce((a, b) => a + b, 0) / n.length, spread = Math.sqrt(n.reduce((a, b) => a + (b - mean) ** 2, 0) / n.length), long = Math.max(...n);
  const range = `They have ${Math.round(mean)} words on average, from ${Math.min(...n)} to ${long}.`;
  if (n.length < 5) return range;
  if (long > 40) return `${range} Read the longest one aloud. If you run out of breath, make it two.`;
  if (spread / mean < 0.36) return `${range} Most are about the same length. One very short sentence after two long ones makes a reader look up.`;
  return `${range} Long and short ones take turns, and that is good to listen to.`;
}

/** A bar for every sentence, in the order of the essay. A finger, the mouse or the arrow keys pick one, and it can be read below. */
function Rhythm({ all, locate }: { all: Sentence[]; locate: Locate }) {
  const long = Math.max(...all.map((s) => s.words)), top = Math.max(24, long);
  const [at, setAt] = React.useState(() => all.findIndex((s) => s.words === long)), now = all[at];
  const pick = (e: React.PointerEvent<HTMLDivElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    setAt(Math.max(0, Math.min(all.length - 1, Math.floor(((e.clientX - box.left) / box.width) * all.length))));
  };
  const key = (e: React.KeyboardEvent) => {
    const to = { ArrowLeft: at - 1, ArrowDown: at - 1, ArrowRight: at + 1, ArrowUp: at + 1, Home: 0, End: all.length - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault(); setAt(Math.max(0, Math.min(all.length - 1, to)));
  };
  return (
    <section>
      <h3 className="font-display text-xl font-bold">How long your sentences are</h3>
      <p className="mt-1 text-base leading-relaxed text-ink-2">{said(all)}</p>
      <div role="slider" tabIndex={0} aria-label="Sentences of your essay" aria-valuemin={1} aria-valuemax={all.length} aria-valuenow={at + 1} aria-valuetext={`Sentence ${at + 1}, ${many(now.words, "word")}: ${now.text}`}
        onPointerDown={pick} onPointerMove={pick} onKeyDown={key} className="focus-ring mt-5 flex h-32 cursor-pointer touch-pan-y select-none items-end rounded-lg border-b border-rule">
        {all.map((s, i) => (
          <span key={i} className="flex h-full min-w-0 max-w-7 flex-1 items-end px-px">
            <motion.span className={cn("block w-full origin-bottom rounded-t-[4px] transition-colors duration-150", i === at ? "bg-hi" : "bg-sky/60")} style={{ height: `${Math.max(3, (s.words / top) * 100)}%` }}
              initial={{ scaleY: 0 }} whileInView={{ scaleY: 1 }} viewport={{ once: true }} transition={{ delay: Math.min(0.6, i * 0.018), type: "spring", stiffness: 260, damping: 22 }} />
          </span>))}
      </div>
      <div className="mt-4 min-h-[8.5rem]">
        <p className="text-base font-semibold"><span className="hl">{many(now.words, "word")}</span></p>
        <p className="mt-1.5 line-clamp-3 font-serif text-lg leading-relaxed">{now.text}</p>
        <Button variant="outline" className="mt-3" onClick={() => locate(now.text)}>Show it in the essay</Button>
      </div>
    </section>);
}

type Word = { word: string; count?: number; whole?: boolean; places?: string[] };
/** Words of the essay to press. Each press goes on to the next place where the word stands, or to the next of its `places`. */
function Words({ title, text, items, locate }: { title: string; text: string; items: Word[]; locate: Locate }) {
  const turns = React.useRef<Record<string, number>>({}), [last, setLast] = React.useState<{ word: string; turn: number } | null>(null);
  if (!items.length) return null;
  const press = (w: Word) => { const turn = turns.current[w.word] ?? 0; turns.current[w.word] = turn + 1; setLast({ word: w.word, turn }); if (w.places) locate(w.places[turn % w.places.length]); else locate(w.word, w.whole ? undefined : turn); };
  return (
    <section>
      <h3 className="font-display text-xl font-bold">{title}</h3>
      <p className="mt-1 text-base leading-relaxed text-ink-2">{text}</p>
      <div className="mt-3 flex flex-wrap gap-2">{items.map((w) => (
        <button key={w.word} onClick={() => press(w)} className="lift focus-ring min-h-11 rounded-xl border border-rule bg-card/75 px-3.5 py-1.5 text-left text-base">
          <span className={cn("pick", last?.word === w.word && "on")}>{w.word}</span>{!!w.count && w.count > 1 && <span className="ml-3 tabular-nums text-ink-3">{last?.word === w.word ? `${(last.turn % w.count) + 1} of ${w.count}` : `${w.count} times`}</span>}
        </button>))}</div>
    </section>);
}

/** What can be counted in a draft without asking the AI. */
export function Counts({ essayId, locate }: { essayId: string; locate: Locate }) {
  const { data: d, error } = useFetch<any>(`/essays/${essayId}/stats`);
  if (!d) return <Spinner error={error} />;
  if (!d.word_count) return <p className="text-lg leading-relaxed text-ink-2">Write a few sentences, and MARGIN counts here what an eye doesn’t see: how long they are, and which words come back.</p>;
  const ease = d.flesch_reading_ease, slips = d.mechanics.filter((m: any) => m.text.trim()), first = (s: string) => s.match(/[\p{L}\p{N}'’]+/u)?.[0] ?? "";
  const starts: Word[] = d.repeated_sentence_openers.map((o: any) => d.rhythm.map((s: Sentence) => s.text).filter((t: string) => first(t).toLowerCase() === o.word)).filter((t: string[]) => t.length > 1).map((t: string[]) => ({ word: first(t[0]), count: t.length, places: t }));
  return (
    <div className="space-y-10">
      <div className="flex flex-wrap gap-x-9 gap-y-3">{[[d.word_count, "word"], [d.sentence_count, "sentence"], [d.paragraph_count, "paragraph"]].map(([n, what]) => (
        <p key={what}><AnimatedNumber value={n} className="block font-display text-4xl font-bold tabular-nums leading-tight" /><span className="text-base text-ink-3">{what}{n === 1 ? "" : "s"}</span></p>))}</div>
      {d.rhythm.length > 1 && <Rhythm all={d.rhythm} locate={locate} />}
      <Words title="Worn phrases" text="Thousands of essays have them. Could anybody else have written yours like this?" items={d.cliches.map((c: any) => ({ word: c.phrase, whole: true })).filter((c: any, i: number, a: any[]) => a.findIndex((x) => x.word === c.word) === i)} locate={locate} />
      <Words title="Words that come back" text="Some should: they are what your essay is about. Press one to walk through its places." items={d.repeated_words} locate={locate} />
      <Words title="Often better without" text="Read the sentence with the word and without it. Keep the stronger one." items={d.intensifiers} locate={locate} />
      <Words title="The same beginning" text="Several of your sentences start like this. Turn one of them around." items={starts} locate={locate} />
      {slips.length > 0 && <section>
        <h3 className="font-display text-xl font-bold">Small slips</h3>
        <ul className="mt-2 divide-y divide-rule/70">{slips.map((m: any, i: number) => (
          <li key={i}><button className="focus-ring group block min-h-12 w-full rounded-lg py-2.5 text-left text-base leading-relaxed" onClick={() => locate(m.text.trim())}>
            <span className="hl-pick font-serif text-lg">{m.text.trim()}</span><span className="mt-0.5 block text-ink-3">{m.issue}{m.fix ? `. Better: ${m.fix}` : ""}</span></button></li>))}</ul>
      </section>}
      <p className="text-base leading-relaxed text-ink-3">{typeof ease === "number" && <>Reading ease: {Math.round(ease)} of 100, which is {ease >= 75 ? "very easy to read" : ease >= 58 ? "easy to read" : ease >= 42 ? "some work for the reader" : "hard to read in one go"}. </>}All of this is counted, without the AI. It describes the draft and gives no grade.</p>
    </div>);
}
