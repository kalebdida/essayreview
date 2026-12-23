"use client";
/** One question at a time. The answer comes at once, and says why. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Check, RotateCcw, X } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";
import { dropFrom } from "@/lib/water";
import { Button } from "../ui";
import type { Question } from "./types";

export function Quiz({ quiz, onEnd }: { quiz: Question[]; onEnd: (answers: number[]) => void }) {
  const [given, setGiven] = React.useState<number[]>([]), [i, setI] = React.useState(0), box = React.useRef<HTMLDivElement>(null), q = quiz[i], mine = given[i], done = i >= quiz.length;
  const right = given.filter((a, n) => a === quiz[n].answer).length;
  const answer = (o: number, at: Element) => { if (mine !== undefined) return; setGiven([...given, o]); if (o === q.answer) dropFrom(at, 1.6); };
  const next = () => { if (i === quiz.length - 1) onEnd(given); setI(i + 1); box.current?.focus({ preventScroll: true }); };
  return (
    <div ref={box} tabIndex={-1} className="max-w-3xl outline-none">
      <AnimatePresence mode="wait" initial={false}>
        {done ? (
          <motion.div key="end" initial={{ opacity: 0, scale: 0.94 }} animate={{ opacity: 1, scale: 1 }} transition={{ type: "spring", stiffness: 260, damping: 18 }}>
            <p className="font-display text-4xl font-bold leading-tight md:text-5xl"><span className="hl-under">{right === quiz.length ? (right > 1 ? `All ${right} right.` : "Right.") : `${right} of ${quiz.length} right.`}</span></p>
            <p className="mt-3 text-lg leading-relaxed text-ink-2">{right === quiz.length ? "You’ve got it. Now it belongs in your own text." : "Read the part about it once more, and try again tomorrow. That’s how it stays."}</p>
            <Button variant="ghost" className="-ml-4 mt-3" onClick={() => { setGiven([]); setI(0); }}><RotateCcw size={20} /> Once more</Button>
          </motion.div>) : (
          <motion.div key={i} initial={{ opacity: 0, x: 50 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }} transition={{ duration: 0.28, ease: [0.2, 0.8, 0.2, 1] }}>
            <p className="text-base tabular-nums text-ink-3">{i + 1} of {quiz.length}</p>
            <h3 className="mt-1 font-display text-2xl font-bold leading-snug md:text-3xl">{q.q}</h3>
            <div className="mt-5 grid gap-3">{q.options.map((o, n) => {
              const over = mine !== undefined, ok = over && n === q.answer, wrong = over && n === mine && !ok;
              return (
                <button key={n} type="button" aria-disabled={over || undefined} aria-pressed={n === mine} onClick={(e) => answer(n, e.currentTarget)}
                  className={cn("focus-ring pane flex min-h-15 w-full items-center gap-4 rounded-2xl border border-rule/60 px-5 py-3.5 text-left text-lg leading-snug transition-colors", !over && "lift", ok && "border-sage", wrong && "border-margin", over && !ok && !wrong && "opacity-50")}>
                  <span className="flex-1"><span className={cn("pick", ok && "on [--pen:var(--color-sage)]", wrong && "on [--pen:var(--color-margin)]")}>{o}</span></span>
                  {ok && <Check size={25} className="shrink-0 text-sage" aria-label="Right" />}{wrong && <X size={25} className="shrink-0 text-margin" aria-label="Not this one" />}</button>); })}</div>
            <div aria-live="polite">{mine !== undefined && (
              <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15, duration: 0.35 }} className="mt-6">
                <p className="text-xl leading-relaxed"><b className={mine === q.answer ? "text-sage" : "text-margin"}>{mine === q.answer ? "Yes." : "Not quite."}</b> {q.explanation}</p>
                <Button className="mt-5" onClick={next}>{i === quiz.length - 1 ? "Finish" : "The next one"} <ArrowRight size={21} /></Button></motion.div>)}</div>
          </motion.div>)}
      </AnimatePresence>
    </div>);
}
