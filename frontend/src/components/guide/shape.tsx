"use client";
/** The shapes an essay can have, drawn with a pen, and the slips laid into their parts. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";
import { useCalm } from "@/lib/calm";
import { Sheet } from "../sheet";
import { Button } from "../ui";
import { type Guide, type Kept, noteOf, type Part, room, type Shape } from "./keep";
import { Said, Slip } from "./paper";

/** The pictures. Each stroke is [path, colour, delay]. */
const PENS: Record<string, [string, string, number][]> = {
  open: [["M44 18 H30 V62 H44", "#ffe14d", 0], ["M96 18 H110 V62 H96", "#ffe14d", 0], ["M52 30 H88", "#f4f0e6", 0.5], ["M52 40 H80", "#f4f0e6", 0.7], ["M52 50 H85", "#f4f0e6", 0.9]],
  turn: [["M10 56 H60 C74 56 74 24 88 24", "#7cc4ff", 0], ["M88 24 H130", "#ffe14d", 0.8], ["M62 30 L80 50", "#ff6fae", 0.55]],
  thread: [["M8 44 C30 20 44 62 66 40 S104 22 132 42", "#ffe14d", 0.3], ["M22 26 h16 v22 h-16 z", "#f4f0e6", 0], ["M62 30 h16 v22 h-16 z", "#f4f0e6", 0.15], ["M102 22 h16 v22 h-16 z", "#f4f0e6", 0.3]],
  chase: [["M12 60 C34 60 40 20 58 24 S62 56 80 52 S100 18 112 22", "#5fe8b5", 0], ["M112 22 C126 27 122 40 114 44", "#ffe14d", 0.9], ["M113 54 V60", "#ffe14d", 1.2]],
  cross: [["M8 20 C50 20 90 60 132 60", "#7cc4ff", 0], ["M8 60 C50 60 90 20 132 20", "#ffa34d", 0.25], ["M52 40 H88", "#f4f0e6", 0.8]],
  bridge: [["M8 58 H42 V40", "#7cc4ff", 0], ["M132 58 H98 V40", "#ffa34d", 0.15], ["M42 40 C56 16 84 16 98 40", "#ffe14d", 0.6], ["M56 30 V58 M70 23 V58 M84 30 V58", "#f4f0e6", 0.9]],
};
export function Drawing({ of, on, className }: { of: string; on?: boolean; className?: string }) {
  const calm = useCalm();
  return (
    <svg viewBox="0 0 140 80" fill="none" strokeLinejoin="round" aria-hidden className={cn("shrink-0", className)}>
      {(PENS[of] ?? PENS.open).map(([d, c, late], i) => (
        <motion.path key={`${of}-${i}`} d={d} stroke={c} strokeWidth={5} initial={calm ? false : { pathLength: 0, opacity: 0 }} animate={on && !calm ? { pathLength: [0, 1, 1, 1], opacity: [0, 1, 1, 1] } : { pathLength: 1, opacity: 1 }}
          transition={on && !calm ? { duration: 4.5, times: [0, 0.2, 0.9, 1], delay: late, repeat: Infinity, repeatDelay: 1.4, ease: "easeInOut" } : { duration: 0.7, delay: late * 0.6, ease: "easeInOut" }} />))}
    </svg>);
}

/** What speaks for a shape, and in which words. */
function fit(g: Guide, s: Shape): [number, string] {
  let n = 0, why = "";
  if (s.fits.some((f) => g.data.topic?.from?.includes(f))) { n += 2; why = "It goes well with what you chose."; }
  for (const f of s.fits) if (f.startsWith("test:") && g.data.tests?.[f.slice(5)] === "yes") { n += 1; why = f === "test:moment" ? "You said there is one moment in it that could be filmed." : "You said that something shifted in it."; }
  return [n, why];
}
/** Which slips lie in which part: where the student has put them, and otherwise where the plan suggests. Every slip lies in one place only. */
export function laidOut(g: Guide, s: Shape) {
  const own = (p: Part) => g.data.slips?.[`${s.id}.${p.id}`], rank = g.data.topic?.rank ?? [], there = new Set<string>(), out = new Map<string, string[]>();
  const take = (ids: string[]) => ids.filter((id) => noteOf(g, id) && !there.has(id) && there.add(id));
  for (const p of s.parts) { const ids = own(p); if (ids) out.set(p.id, take(ids)); }
  s.parts.forEach((p, i) => { if (!own(p)) out.set(p.id, take([...p.notes, ...(s.id === "pieces" && i > 0 && i < 4 && rank[i] ? [rank[i]] : [])])); });
  return out;
}

export function ShapeStep({ k, done }: { k: Kept; done: () => void }) {
  const g = k.guide!, order = [...g.plan.shapes].map((s) => [s, ...fit(g, s)] as const).sort((a, b) => b[1] - a[1]);
  const at = g.plan.shapes.find((s) => s.id === g.data.shape) ?? order[0][0], many = order.length > 1, [moving, setMoving] = React.useState<{ id: string; from: string } | null>(null), laid = laidOut(g, at);
  React.useEffect(() => { if (!g.data.shape) k.put("shape", undefined, order[0][0].id); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const rest = [...g.plan.dig, ...g.plan.collect].map((q) => q.id).filter((id) => noteOf(g, id) && ![...laid.values()].flat().includes(id));
  const lay = (id: string, to: string) => { // from now on this shape is laid out by hand
    for (const p of at.parts) { const others = (laid.get(p.id) ?? []).filter((x) => x !== id); k.put("slips", `${at.id}.${p.id}`, p.id === to ? [...others, id] : others); }
    setMoving(null);
  };
  const close = React.useCallback(() => setMoving(null), []);
  return (
    <section>
      <Said className="max-w-[24ch] font-display text-[2.1rem] font-bold leading-[1.1] tracking-[-.02em] md:text-5xl">{many ? "What shape does it take?" : "This is its shape."}</Said>
      <p className="mt-4 max-w-[56ch] text-lg leading-relaxed text-ink-2">{many ? `The same story can be told in ${["two", "three", "four", "five", "six"][order.length - 2]} ways. Your slips are laid out for each of them, so try them on.` : at.line}</p>
      {many && (
        <div role="radiogroup" aria-label="Shape" className={cn("-mx-4 mt-7 flex snap-x gap-3 overflow-x-auto px-4 pb-3 lg:mx-0 lg:grid lg:px-0", order.length > 3 ? "lg:grid-cols-5" : "lg:grid-cols-3 lg:gap-5")}>
          {order.map(([s, n, why], i) => (
            <button key={s.id} type="button" role="radio" aria-checked={s.id === at.id} onClick={() => k.put("shape", undefined, s.id)}
              className={cn("lift focus-ring flex w-64 shrink-0 snap-center flex-col rounded-2xl p-4 text-left lg:w-auto", s.id === at.id ? "bg-card" : "bg-paper-2/45")}>
              <Drawing of={s.draw} on={s.id === at.id} className="h-20 w-full" />
              <span className="mt-3 text-xl font-bold leading-snug"><span className="pick">{s.name}</span></span>
              <span className="mt-2 text-base leading-snug text-ink-2">{s.line}</span>
              {i === 0 && n > 0 && <span className="mt-auto pt-3 text-base font-semibold leading-snug text-sage">Fits best. {why}</span>}
            </button>))}
        </div>)}
      <AnimatePresence mode="wait" initial={false}>
        <motion.div key={at.id} initial={{ opacity: 0, y: 22 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.28 }} className="mt-9">
          <ol>{at.parts.map((p, i) => {
            const slips = laid.get(p.id) ?? [];
            return (
              <motion.li key={p.id} initial={{ opacity: 0, x: -30 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.07, duration: 0.45, ease: [0.16, 1, 0.3, 1] }} className="grid gap-x-10 gap-y-3 border-t border-rule/60 py-6 first:border-t-0 md:grid-cols-[minmax(0,17rem)_minmax(0,1fr)]">
                <div>
                  <h2 className="font-display text-2xl font-bold leading-tight">{p.name}</h2>
                  <p className="mt-1 text-base text-ink-3">About {room(g, p)} words</p>
                  <motion.span aria-hidden className="mt-2 block h-1.5 rounded-sm bg-hi" initial={{ width: 0 }} animate={{ width: `${p.share * 2.2}%` }} transition={{ delay: 0.2 + i * 0.07, duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }} />
                </div>
                <div className="min-w-0">
                  <p className="max-w-[60ch] text-lg leading-relaxed text-ink-2">{p.job}</p>
                  {slips.length > 0 && <div className="mt-4 grid items-start gap-x-6 gap-y-4 sm:grid-cols-2 xl:grid-cols-3">{slips.map((id) => { const n = noteOf(g, id)!; return <Slip key={id} id={id} q={n.ask} onClick={() => setMoving({ id, from: p.id })} name="Move this slip" lines={3}>{n.text}</Slip>; })}</div>}
                </div>
              </motion.li>);
          })}</ol>
          {rest.length > 0 && <div className="border-t border-rule/60 pt-6">
            <h2 className="font-display text-xl font-bold">Not in it yet</h2>
            <p className="mt-1 text-base text-ink-2">You don’t need all of them. Press a slip to put it into a part.</p>
            <div className="mt-5 grid items-start gap-x-6 gap-y-5 sm:grid-cols-2 lg:grid-cols-4">{rest.map((id) => { const n = noteOf(g, id)!; return <Slip key={id} id={id} q={n.ask} float onClick={() => setMoving({ id, from: "" })} name="Put this slip into a part" lines={2}>{n.text}</Slip>; })}</div></div>}
        </motion.div></AnimatePresence>
      <Button size="lg" className="mt-10" onClick={() => { if (!g.data.shape) k.put("shape", undefined, at.id); done(); }}>Start writing <ArrowRight size={23} /></Button>
      <Sheet open={!!moving} close={close} label="Where does this slip go?">
        {moving && <div className="overflow-y-auto px-6 pb-6 pt-3 md:pt-6">
          <p className="font-display text-2xl font-bold">Where does it go?</p>
          <p className="mt-2 line-clamp-2 font-serif text-lg text-ink-2">{noteOf(g, moving.id)?.text}</p>
          <div className="mt-4">{at.parts.map((p) => <button key={p.id} type="button" aria-pressed={p.id === moving.from} onClick={() => lay(moving.id, p.id)} className="focus-ring block min-h-12 w-full rounded-lg text-left text-lg font-semibold text-ink-2 hover:text-ink"><span className="pick">{p.name}</span></button>)}
            {moving.from && <button type="button" onClick={() => lay(moving.id, "")} className="focus-ring block min-h-12 w-full rounded-lg text-left text-lg text-ink-3 hover:text-ink">Leave it out</button>}</div></div>}
      </Sheet>
    </section>);
}
