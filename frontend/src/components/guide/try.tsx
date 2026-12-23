"use client";
/** The guide, to try on the front page: three of its questions. What somebody answers stays in this tab, and goes along if they make an account here. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, CornerDownLeft } from "lucide-react";
import * as React from "react";
import Link from "@/components/link";
import { api } from "@/lib/api";
import { useAuth } from "../auth";
import { Button } from "../ui";
import { Paper, Said, Slip } from "./paper";

const KEY = "margin-tried"; // the ids are those of the guide itself (backend/app/guide/plan.py)
const ASKS = [["hands", "What can your hands do without you?", "Fold, fix, braid, cook, type, tune. Something you no longer look at while you do it."],
  ["sentence", "Which sentence did somebody say to you that you can still hear?", "Their exact words, and where you stood when they said them."],
  ["wrong", "What were you completely sure of, and wrong about?", "Small is good. Who or what showed you?"]] as const;
const THEN = ["", "One. It doesn’t have to be impressive, only true.", "Two. Notice that neither of them is about your grades.", "Three things no other applicant can write."];

/** The answers from the front page go into the guide that somebody has just begun. */
export async function bringAlong(guide: number) {
  try {
    const all = JSON.parse(sessionStorage.getItem(KEY) || "null");
    if (!all) return;
    await api(`/guides/${guide}`, { method: "PATCH", json: { put: Object.entries(all).map(([id, value]) => ({ key: "answers", id, value })) } });
    sessionStorage.removeItem(KEY);
  } catch {} // then they are simply asked again
}

export function TryGuide({ open }: { /** Whether an account can be made here */ open: boolean }) {
  const { user } = useAuth(), [got, setGot] = React.useState<{ id: string; q: string; text: string }[]>([]), [text, setText] = React.useState(""), next = ASKS[got.length];
  const keep = () => {
    if (!text.trim() || !next) return;
    const all = [...got, { id: next[0], q: next[1], text: text.trim() }]; setGot(all); setText("");
    try { sessionStorage.setItem(KEY, JSON.stringify(Object.fromEntries(all.map((x) => [x.id, x.text])))); } catch {}
  };
  return (
    <div className="grid items-start gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
      <AnimatePresence mode="popLayout" initial={false}>
        {next ? (
          <motion.div key={next[0]} initial={{ opacity: 0, x: 60 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, transition: { duration: 0.12 } }} transition={{ duration: 0.42, ease: [0.16, 1, 0.3, 1] }}>
            <Said as="p" className="max-w-[22ch] font-display text-[2rem] font-bold leading-[1.1] tracking-[-.02em] md:text-[2.9rem]">{next[1]}</Said>
            <p className="mt-3 text-lg leading-relaxed text-ink-2">{next[2]}</p>
            <motion.div layoutId={`slip-try-${next[0]}`} className="mt-6"><Paper label={next[1]} lines={3} focus={got.length > 0 || undefined} value={text} onChange={setText} onEnter={keep} /></motion.div>
            <Button size="lg" className="mt-6" onClick={keep} disabled={!text.trim()}>Keep it <CornerDownLeft size={22} /></Button>
          </motion.div>
        ) : (
          <motion.div key="over" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}>
            <Said as="p" className="max-w-[20ch] font-display text-[2rem] font-bold leading-[1.1] tracking-[-.02em] md:text-[2.9rem]">That’s how an essay begins.</Said>
            <p className="mt-4 max-w-[52ch] text-lg leading-relaxed text-ink-2">Fifteen more questions are waiting. Then you choose the one that carries an essay, find out more about it, give it a shape and write it, part by part.</p>
            {open && <Button asChild size="lg" className="mt-7"><Link href={user ? "/write" : "/register"}>Go on with my answers <ArrowRight size={23} /></Link></Button>}
          </motion.div>)}
      </AnimatePresence>
      <div className="min-h-40 lg:pt-3">
        <p aria-live="polite" className="min-h-8 text-lg font-semibold leading-snug">{THEN[got.length] || <span className="font-normal text-ink-2">Your answers land here, on slips of paper. Try it: nothing you write here is sent anywhere.</span>}</p>
        <div className="mt-5 space-y-4">{[...got].reverse().map((x, i) => <Slip key={x.id} id={`try-${x.id}`} q={x.q} lands={i === 0} float className={i % 2 ? "lg:ml-12" : "lg:mr-12"}>{x.text}</Slip>)}</div>
      </div>
    </div>);
}
