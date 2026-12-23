"use client";
/** What a reader sees in a piece, and what they still ask. The AI reads it only after the button is pressed. */
import { AnimatePresence, motion } from "framer-motion";
import { Eye, Loader2 } from "lucide-react";
import * as React from "react";
import { countWords } from "@/lib/api";
import { Button } from "../ui";
import type { Looked } from "./keep";

export function Reader({ text, got, paused, ask, onPlace }: { text: string; got?: Looked | null; /** Why the AI can't answer now */ paused: string | null; /** Saves the text, and then asks about it */ ask: () => Promise<void>; onPlace: (words: string) => void }) {
  const [busy, setBusy] = React.useState(false), [why, setWhy] = React.useState(""), here = (w: string) => w && text.includes(w);
  const go = async () => {
    if (paused) return setWhy(paused);
    setBusy(true); setWhy("");
    try { await ask(); } catch (e: any) { setWhy(e.message); } finally { setBusy(false); }
  };
  return (
    <div>
      <Button type="button" variant="outline" onClick={go} disabled={busy || countWords(text) < 15}>{busy ? <><Loader2 size={21} className="animate-spin" /> Reading it</> : <><Eye size={22} /> {got ? "Read it again" : "What does a reader see?"}</>}</Button>
      {why && <p role="alert" className="mt-3 text-base text-ink-2">{why}</p>}
      <AnimatePresence>{got && !busy && (
        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.4 }} className="mt-5 space-y-4 border-l-4 border-l-hi pl-5">
          {got.why && <p className="text-lg leading-relaxed text-ink-2">{here(got.words) ? <button type="button" onClick={() => onPlace(got.words)} className="focus-ring rounded text-left font-serif"><span className="hl [--hl:var(--color-sage)]">{got.words}</span></button> : <span className="font-serif">{got.words}</span>}<span className="mt-1 block">{got.why}</span></p>}
          <div>{here(got.at) && <button type="button" onClick={() => onPlace(got.at)} className="focus-ring rounded text-left font-serif text-lg"><span className="hl">{got.at}</span></button>}
            <p className="mt-1 font-display text-2xl font-bold leading-snug">{got.question}</p></div>
        </motion.div>)}</AnimatePresence>
    </div>);
}
