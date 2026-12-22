"use client";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import * as React from "react";
import { ApiError, cn } from "@/lib/api";

type Notice = { text: string; good?: boolean; link?: [string, string]; again?: () => void; stay?: boolean; busy?: boolean };
const shown = new Map<string, Notice>();
const ears = new Set<() => void>();
const changed = () => ears.forEach((f) => f());

/** Say something on whatever page is open; null takes it away again. One notice per name. */
export function notice(name: string, n: Notice | null) {
  if (n) shown.set(name, n); else if (!shown.delete(name)) return;
  changed();
}

// What a page couldn't load: asked for again when the connection is back or someone presses the button.
const missing = new Set<() => void>();
const askAgain = () => { const all = [...missing]; missing.clear(); notice("load", null); all.forEach((f) => f()); };
export function couldNotLoad(load: () => void, why: string | null) {
  if (why) { missing.add(load); notice("load", { text: why, again: askAgain, stay: true }); }
  else if (missing.delete(load) && !missing.size) notice("load", null);
}

function One({ name, n }: { name: string; n: Notice }) {
  React.useEffect(() => { if (n.stay) return; const t = setTimeout(() => notice(name, null), 7000); return () => clearTimeout(t); }, [name, n]);
  return (
    <motion.div layout role={n.good ? "status" : "alert"} initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} exit={{ scale: 0.9, opacity: 0 }}
      className={cn("pointer-events-auto relative flex items-center gap-3 overflow-hidden rounded-2xl border bg-paper/95 py-2.5 pl-4 pr-2.5 text-sm font-medium shadow-2xl backdrop-blur", n.good ? "border-sage/50 text-sage" : "border-margin/50 text-margin")}>
      {n.busy && <span aria-hidden className="absolute inset-x-0 bottom-0 h-[3px] animate-shimmer bg-[linear-gradient(90deg,transparent_25%,var(--color-sage)_50%,transparent_75%)] bg-[length:200%_100%]" />}
      <span>{n.text}</span>
      {n.link && <a href={n.link[1]} target="_blank" className="focus-ring shrink-0 rounded-lg underline underline-offset-4">{n.link[0]}</a>}
      {n.again && <button onClick={n.again} className="focus-ring shrink-0 rounded-full border border-current px-3 py-1 font-semibold transition hover:bg-margin-soft">Try again</button>}
      {!n.again && <button aria-label="Close" onClick={() => notice(name, null)} className="focus-ring shrink-0 rounded-full p-1.5 opacity-70 transition hover:opacity-100"><X size={15} /></button>}
    </motion.div>
  );
}

/** Nothing fails silently: a button whose page doesn't say what went wrong is explained here. */
export function Notices() {
  const [, look] = React.useReducer((n: number) => n + 1, 0);
  React.useEffect(() => {
    const failed = (e: PromiseRejectionEvent) => {
      if (!(e.reason instanceof ApiError)) return;
      e.preventDefault();
      if (e.reason.status !== 401) notice("action", { text: e.reason.message }); // 401 leads to the sign-in page
    };
    ears.add(look); window.addEventListener("unhandledrejection", failed); window.addEventListener("online", askAgain);
    return () => { ears.delete(look); window.removeEventListener("unhandledrejection", failed); window.removeEventListener("online", askAgain); };
  }, []);
  return (
    // At the top on a phone, whose keyboard covers the bottom; at the bottom on a computer, where the tabs are at the top.
    <div className="pointer-events-none fixed inset-x-3 top-[84px] z-[70] flex flex-col items-center gap-2 md:bottom-6 md:top-auto print:hidden">
      <AnimatePresence>{[...shown].map(([name, n]) => <One key={name} name={name} n={n} />)}</AnimatePresence>
    </div>
  );
}
