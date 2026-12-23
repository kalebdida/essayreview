"use client";
/** A weak line on paper. The reader thinks first, and then a pen goes through it and writes a better one below. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Pen } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";
import { dropFrom } from "@/lib/water";
import { Button } from "../ui";
import type { Pair } from "./types";

export function Pairs({ pairs }: { pairs: Pair[] }) {
  const [i, setI] = React.useState(0), [shown, setShown] = React.useState(false), sheet = React.useRef<HTMLDivElement>(null), p = pairs[i], last = i === pairs.length - 1;
  const show = () => { setShown(true); setTimeout(() => dropFrom(sheet.current, 1.4), 500); };
  return (
    <div className="grid items-start gap-x-12 gap-y-7 lg:grid-cols-[minmax(0,1fr)_21rem]">
      <div ref={sheet} className={cn("min-w-0", !shown && "cursor-pointer")} aria-live="polite" onClick={() => !shown && show()}>
        <AnimatePresence mode="wait" initial={false}>
          <motion.div key={i} initial={{ opacity: 0, x: 60, rotate: 1.4 }} animate={{ opacity: 1, x: 0, rotate: 0 }} exit={{ opacity: 0, x: -40, rotate: -1 }} transition={{ duration: 0.32, ease: [0.2, 0.8, 0.2, 1] }}
            className="sheet min-h-56 py-8 pl-[2.3rem] pr-6 text-[1.4rem] leading-[1.6] md:min-h-64 md:py-11 md:pl-[5rem] md:pr-12 md:text-[1.75rem]">
            <p><span className="sr-only">Weaker: </span><span className={shown ? "pen-out [--pen:#e0368a] !text-[#6a7099]" : ""}>{p.weak}</span></p>
            {shown && <p className="mt-6"><span className="sr-only">Stronger: </span>{p.strong.split(" ").map((w, n) => <React.Fragment key={n}><motion.span className="inline-block" initial={{ opacity: 0, y: "0.4em" }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.55 + Math.min(n, 40) * 0.035, duration: 0.3 }}>{w}</motion.span>{" "}</React.Fragment>)}</p>}
          </motion.div></AnimatePresence>
      </div>
      <div className="lg:sticky lg:top-40">
        {pairs.length > 1 && <p className="text-base tabular-nums text-ink-3">{i + 1} of {pairs.length}</p>}
        <AnimatePresence mode="wait" initial={false}>{shown ? (
          <motion.div key="why" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5, duration: 0.4 }}>
            {p.note && <p className="mt-1 text-xl leading-relaxed text-ink">{p.note}</p>}
            {!last && <Button className="mt-5" onClick={() => { setI(i + 1); setShown(false); }}>The next line <ArrowRight size={21} /></Button>}
            {last && pairs.length > 1 && <Button variant="ghost" className="-ml-4 mt-3" onClick={() => { setI(0); setShown(false); }}>From the beginning</Button>}
          </motion.div>) : (
          <motion.div key="think" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}>
            <p className="mt-1 text-xl leading-relaxed text-ink">What would you change?</p>
            <Button className="mt-5" onClick={show}><Pen size={21} /> Show a better one</Button>
          </motion.div>)}</AnimatePresence>
      </div>
    </div>);
}
