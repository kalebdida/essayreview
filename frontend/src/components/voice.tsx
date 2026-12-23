"use client";
/** How MARGIN talks to a student and how much it marks, with an example that changes as they choose. These choices go into the instructions
 *  of every review (backend/app/analysis/wishes.py). */
import { motion } from "framer-motion";
import * as React from "react";
import { cn } from "@/lib/api";
import { type Choice, Choices } from "./pick";

export type Prefs = Record<string, string>;
const ORDER = ["light", "moderate", "thorough"];
// Written for this page, not by the model.
const DRAFT: [string, number?][] = [["We started at four, when the ovens were already hot. That summer at the bakery "], ["taught me the value of hard work", 0], [". I was "], ["really very tired all of the time", 1], [", but I "], ["learned many things", 2], [" there."]];
const SAYS: Record<string, string> = {
  gentle: "The bakery is a good place for this story. Try one morning there: then a reader sees the hard work and nobody has to name it.",
  balanced: "“The value of hard work” is a lesson without its moment. Which morning at the bakery taught it to you?",
  direct: "“The value of hard work” could be in anyone’s essay. Cut it. Write one morning at the bakery.",
};
const TONES: Choice<string>[] = [{ value: "gentle", label: "Gentle" }, { value: "balanced", label: "Balanced" }, { value: "direct", label: "Direct" }];
const MUCH: Choice<string>[] = [{ value: "light", label: "Light" }, { value: "moderate", label: "Moderate" }, { value: "thorough", label: "Thorough" }];
const MEANS: Record<string, string> = { gentle: "Kind words, the same problems", balanced: "Plain and friendly", direct: "Blunt, no cushioning",
  light: "Only what matters most", moderate: "What holds the essay back", thorough: "Smaller things as well" };

export function Voice({ prefs, onChange }: { prefs: Prefs; onChange: (p: Prefs) => void }) {
  const tone = prefs.tone || "balanced", much = prefs.editing_intensity || "moderate";
  const one = (name: string, value: string, items: Choice<string>[], choose: (v: string) => void) => (
    <div>
      <div className="mb-2 flex items-baseline justify-between gap-3 px-1"><h2 className="shrink-0 font-semibold">{name}</h2>
        <motion.p key={value} initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.25 }} className="truncate text-[14px] text-ink-2">{MEANS[value]}</motion.p></div>
      <Choices strip label={name} value={value} onChange={choose} items={items} />
    </div>);
  return (
    <div className="space-y-5">
      {one("Tone", tone, TONES, (v) => onChange({ ...prefs, tone: v }))}
      {one("How much it marks", much, MUCH, (v) => onChange({ ...prefs, editing_intensity: v }))}
      <figure className="rounded-2xl bg-card p-5 pb-4">
        <p className="font-serif text-[1.03rem] leading-[1.85rem] text-ink-2">{DRAFT.map(([text, from], i) => from === undefined ? text
          : <span key={i} className={cn("pick in-text", from ? "[--pen:var(--color-ochre)]" : "[--pen:var(--color-margin)]", ORDER.indexOf(much) >= from && "on")}>{text}</span>)}</p>
        <div className="mt-3.5 grid border-l-[3px] border-margin pl-4">{TONES.map(({ value }) => (
          <p key={value} aria-hidden={value !== tone} className={cn("text-[15.5px] leading-relaxed [grid-area:1/1]", value !== tone && "invisible")}>
            {value !== tone ? SAYS[value] : <motion.span key={tone} initial="from" animate="to" transition={{ staggerChildren: 0.02 }}>{SAYS[value].split(" ").map((w, i) => (
              <motion.span key={i} className="inline-block whitespace-pre" variants={{ from: { opacity: 0, y: 7 }, to: { opacity: 1, y: 0 } }} transition={{ duration: 0.22 }}>{w} </motion.span>))}</motion.span>}</p>))}</div>
        <figcaption className="mt-3 text-[13px] text-ink-3">An invented example, to show the difference.</figcaption>
      </figure>
    </div>);
}

const APPLYING: Choice<string>[] = [{ value: "domestic", label: "To a college in my own country" }, { value: "international", label: "From another country" }, { value: "transfer", label: "As a transfer student" }, { value: "scholarship", label: "For a scholarship" }];
const SPELLING: Choice<string>[] = [{ value: "american", label: "American" }, { value: "british", label: "British" }, { value: "other", label: "Either" }];
const RIGHT: Record<string, string> = { american: "color, organize, traveled", british: "colour, organise, travelled", other: "Both are fine, as long as you keep to one." };

/** What a review has to know about the writer. */
export function Writer({ prefs, onChange }: { prefs: Prefs; onChange: (p: Prefs) => void }) {
  const spelling = prefs.english_variant || "american";
  return (
    <div className="space-y-8">
      <div><h2 className="px-1 font-semibold">How are you applying?</h2><Choices label="How are you applying?" value={prefs.applicant_type || "domestic"} onChange={(v) => onChange({ ...prefs, applicant_type: v })} items={APPLYING} className="mt-1 px-1" /></div>
      <div><h2 className="mb-2 px-1 font-semibold">Which spelling do you use?</h2><Choices strip label="Which spelling do you use?" value={spelling} onChange={(v) => onChange({ ...prefs, english_variant: v })} items={SPELLING} />
        <motion.p key={spelling} initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.25 }} className="mt-2 px-1 text-[15px] text-ink-2">{RIGHT[spelling]}</motion.p></div>
    </div>);
}
