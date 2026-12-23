"use client";
/** Many things on a short page: groups to choose from, a search, a few rows at a time, and what is opened beside them (on a phone in a sheet). */
import { AnimatePresence, motion } from "framer-motion";
import { Search } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";
import { Sheet, useWide } from "./sheet";
import { Button, field } from "./ui";

export type Group = { key: string; label: string; count: number | string };

/** Words with a number behind them. The highlighter runs over the one that is chosen. */
export function Groups({ label, groups, value, onChange, className, line }: { label: string; groups: Group[]; value: string; onChange: (key: string) => void; className?: string; /** Many groups: on a phone they stand in one line, to be pushed along */ line?: boolean }) {
  return (
    <div role="group" aria-label={label} className={cn("flex gap-x-5 gap-y-1", line ? "max-md:-mx-4 max-md:overflow-x-auto max-md:px-5 max-md:[scrollbar-width:none] md:flex-wrap" : "flex-wrap", className)}>
      {groups.map((g) => (
        <button key={g.key} type="button" aria-pressed={g.key === value} onClick={() => onChange(g.key)} className={cn("focus-ring group min-h-11 rounded-lg text-left text-base font-semibold text-ink-2 transition-colors hover:text-ink md:text-lg", line && "max-md:shrink-0 max-md:whitespace-nowrap")}>
          <span className="pick">{g.label} <span className="font-normal tabular-nums opacity-70">{g.count}</span></span></button>))}
    </div>);
}

export function Find({ value, onChange, placeholder, className }: { value: string; onChange: (v: string) => void; placeholder: string; className?: string }) {
  return (
    <label className={cn("relative block", className)}><Search size={22} className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-ink-3" />
      <input type="search" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} aria-label={placeholder} className={cn(field, "h-13 pl-13 pr-4")} /></label>);
}

/** The first of many, and a button for the next ones. `turn`: when it changes, it starts at the first again. */
export function useSome<T>(all: T[], many: number, turn?: string) {
  const [n, set] = React.useState(many);
  React.useEffect(() => set(many), [turn, many]);
  return { some: all.slice(0, n), more: all.length > n && <div className="mt-6 flex flex-wrap items-center gap-4"><Button variant="outline" onClick={() => set(n + many)}>Show {Math.min(many, all.length - n)} more</Button><span className="text-sm text-ink-3">{n} of {all.length}</span></div> };
}

export function Browse<T>({ rows, id, row, open, onOpen, name, panel, nothing, many = 8, turn }: {
  rows: T[]; id: (x: T) => number | string; row: (x: T) => React.ReactNode; open: number | string | null; onOpen: (x: T | null) => void;
  /** What the opened thing is called, for people who can't see it */ name: string; panel: React.ReactNode; nothing?: React.ReactNode; many?: number;
  /** Changes when other rows are shown, and the list starts at the top again */ turn?: string;
}) {
  const wide = useWide(1024), { some, more } = useSome(rows, many, turn);
  const close = React.useCallback(() => onOpen(null), [onOpen]);
  return (
    <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)] lg:gap-10">
      <div>
        {rows.length === 0 ? <p className="py-6 text-lg text-ink-2">{nothing ?? "Nothing here."}</p> : (
          <ul key={turn} className="stagger">{some.map((x) => (
            <li key={id(x)} className="border-t border-rule/50 first:border-t-0">
              <button type="button" aria-current={id(x) === open || undefined} onClick={() => onOpen(x)}
                className={cn("focus-ring group relative block w-full rounded-xl px-4 py-4 text-left transition-[background-color,padding] duration-300 hover:bg-paper-2/70 hover:pl-6", id(x) === open && "bg-paper-2 pl-6")}>
                <span aria-hidden className={cn("absolute inset-y-3 left-0 w-1.5 origin-top rounded-r bg-hi transition-transform duration-300", id(x) === open ? "scale-y-100" : "scale-y-0 group-hover:scale-y-100")} />
                {row(x)}</button></li>))}</ul>)}
        {more}
      </div>
      {wide ? (
        <div className="sticky top-24 max-h-[calc(100dvh-7rem)] overflow-y-auto overscroll-contain rounded-3xl">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={open ?? "none"} initial={{ opacity: 0, x: 36, rotate: 0.8 }} animate={{ opacity: 1, x: 0, rotate: 0 }} exit={{ opacity: 0, x: -18 }} transition={{ duration: 0.26, ease: [0.2, 0.8, 0.2, 1] }} className={open == null ? "" : "pane min-h-40 rounded-3xl border border-rule/60 p-7"}>
              {open == null ? <p className="px-2 py-6 text-lg text-ink-3">Choose one on the left to read it here.</p> : panel}</motion.div></AnimatePresence>
        </div>) : <Sheet open={open != null} close={close} label={name}><div className="overflow-y-auto overscroll-contain px-5 pb-8 pt-1">{panel}</div></Sheet>}
    </div>);
}
