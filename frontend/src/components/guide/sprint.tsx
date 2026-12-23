"use client";
/** Some minutes in which nothing is corrected. The strip along the top of the sheet burns down. */
import { motion } from "framer-motion";
import { Timer, X } from "lucide-react";
import * as React from "react";
import { drop } from "@/lib/water";
import { Button } from "../ui";

export function useSprint(words: number, minutes: number) {
  const whole = minutes * 60, [left, setLeft] = React.useState<number | null>(null), [won, setWon] = React.useState<number | null>(null), from = React.useRef(0), now = React.useRef(words); now.current = words;
  React.useEffect(() => {
    if (left === null) return;
    if (left <= 0) { setLeft(null); setWon(Math.max(0, now.current - from.current)); drop(window.innerWidth / 2, window.innerHeight / 2, 2.4); return; }
    const t = setTimeout(() => setLeft(left - 1), 1000); return () => clearTimeout(t);
  }, [left]);
  return { left, won, whole, minutes, start: () => { from.current = now.current; setWon(null); setLeft(whole); }, stop: () => { setLeft(null); setWon(Math.max(0, now.current - from.current)); } };
}
type Sprint = ReturnType<typeof useSprint>;

/** Inside the sheet, at its upper edge. */
export const Burning = ({ s }: { s: Sprint }) => <span aria-hidden className="absolute inset-x-0 top-0 z-10 h-1.5 origin-left bg-margin transition-transform duration-1000 ease-linear" style={{ transform: `scaleX(${s.left === null ? 0 : s.left / s.whole})` }} />;

/** The time that is left, and afterwards what came of it. */
export function Clock({ s }: { s: Sprint }) {
  if (s.left !== null) return (
    <p className="flex items-center gap-3 text-base text-ink-2" aria-live="off"><span className="font-display text-xl font-bold tabular-nums text-margin">{Math.floor(s.left / 60)}:{String(s.left % 60).padStart(2, "0")}</span> Don’t delete, don’t correct.
      <button type="button" onClick={s.stop} aria-label="Stop" className="focus-ring rounded-full p-1.5 hover:bg-paper-2"><X size={20} /></button></p>);
  return s.won === null ? null : <motion.p initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} role="status" className="text-lg font-semibold text-sage">{s.won} new words. Now read them.</motion.p>;
}

const SAID: Record<number, string> = { 5: "Five", 8: "Eight", 10: "Ten", 12: "Twelve", 15: "Fifteen" };
export const Begin = ({ s, onStart }: { s: Sprint; onStart: () => void }) => s.left !== null ? null : <Button type="button" variant="ghost" onClick={() => { s.start(); onStart(); }}><Timer size={22} /> {SAID[s.minutes] ?? s.minutes} minutes without stopping</Button>;
