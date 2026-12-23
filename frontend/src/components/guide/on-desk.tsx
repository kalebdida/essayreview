"use client";
/** The guide on the desk: go on where one stopped, or begin. */
import { ArrowRight } from "lucide-react";
import * as React from "react";
import Link from "@/components/link";
import { Button } from "../ui";
import type { Step } from "./keep";
import { lie } from "./paper";

export type Row = { id: number; kind: string; institution: string; step: Step; essay_id: number | null; updated_at: string; word_limit: number | null; name: string; subject: string; answers: number; words: number };
/** How far it is. */
export const far = (r: Row) => r.words ? `${r.words} of ${r.word_limit} words written` : r.answers ? `${r.answers} ${r.answers === 1 ? "answer" : "answers"} so far` : "Just begun";
const NEXT: Record<Step, (r: Row) => string> = {
  task: () => "Say what they ask for, and the questions begin.", collect: (r) => r.answers ? `You’ve answered ${r.answers} ${r.answers === 1 ? "question" : "questions"}. The next one is waiting.` : "The first question is waiting.",
  choose: () => "Your slips are there. Now choose the one that carries an essay.", dig: () => "You know what it’s about. A few more questions, and you can write.", shape: () => "Your slips are waiting for a shape.",
  write: (r) => `${r.words} of ${r.word_limit} words are written.`, read: () => "It’s all there. Read it once more, and make it a draft.",
};

export function Slipped({ r, className }: { r: Row; className?: string }) {
  return (
    <span style={{ "--lie": `${lie(String(r.id))}deg` } as React.CSSProperties} className={`slip bob block px-6 pb-7 pt-5 ${className ?? ""}`}>
      <span className="q block text-base font-semibold">{r.institution ? `${r.institution}: ${r.name}` : r.name}</span>
      <span className="mt-2 line-clamp-3 block min-h-[2lh] text-xl leading-snug">{r.subject || "No subject yet"}</span>
      <span className="q mt-4 block text-sm">{far(r)}</span></span>);
}

export function OnDesk({ rows, before }: { rows: Row[]; /** Whether there are essays already */ before: boolean }) {
  const r = rows[0];
  return (
    <section className="grid items-center gap-x-14 gap-y-8 pb-3 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
      <div>
        <h2 className="font-display text-3xl font-bold leading-tight tracking-[-.015em] md:text-[2.6rem]">{r ? "Go on with your essay" : before ? "Start the next essay" : "Nothing written yet? Start here."}</h2>
        <p className="mt-3 max-w-[46ch] text-lg leading-relaxed text-ink-2">{r ? NEXT[r.step](r) : "MARGIN asks you one question at a time. Your answers become slips of paper, and the slips become an essay in your own words."}</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button asChild size="lg"><Link href={r ? `/write/${r.id}` : "/write"}>{r ? "Go on" : "Start from a blank page"} <ArrowRight size={23} /></Link></Button>
          <Button asChild size="lg" variant="outline"><Link href={r ? "/write" : "/essays/new"}>{r ? "Start another one" : "I already have a draft"}</Link></Button></div>
      </div>
      {r ? <div className="grid gap-5">{rows.slice(0, 2).map((x, i) => <Link key={x.id} href={`/write/${x.id}`} className={i ? "block max-sm:hidden sm:ml-16 sm:mr-4" : "block sm:mr-16"}><Slipped r={x} /></Link>)}</div> : (
        <Link href="/write" aria-hidden tabIndex={-1} className="block max-sm:hidden">
          <span className="slip bob block px-7 pb-8 pt-5 [--lie:1.6deg]"><span className="q block text-base font-medium">What can your hands do without you?</span><span className="mt-2 block text-2xl leading-snug text-[#8a8fb0]">Your answer</span></span></Link>)}
    </section>);
}
