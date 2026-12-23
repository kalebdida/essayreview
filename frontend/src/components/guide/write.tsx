"use client";
/** Part by part: the sheet in the middle, everything that helps beside it. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, BookOpen, RefreshCw } from "lucide-react";
import * as React from "react";
import Link from "@/components/link";
import { api, cn, countWords } from "@/lib/api";
import { dropFrom } from "@/lib/water";
import { useFetch } from "../auth";
import { Button } from "../ui";
import { Hint } from "./asking";
import { type Guide, type Kept, noteOf, type Part, room, type Shape, shapeOf, textOf } from "./keep";
import { Paper, Said, Slip } from "./paper";
import { Reader } from "./reader";
import { laidOut } from "./shape";
import { Begin, Burning, Clock, useSprint } from "./sprint";

/** The whole essay as one bar: every part has its share of the words, and fills while it is written. */
function Bar({ g, s, at, go }: { g: Guide; s: Shape; at: number; go: (i: number) => void }) {
  return (
    <div role="tablist" aria-label="Parts of the essay" className="-mx-4 flex snap-x gap-2 overflow-x-auto px-4 pb-2 md:mx-0 md:px-0">
      {s.parts.map((p, i) => {
        const n = countWords(textOf(g, s, p)), most = room(g, p), on = i === at;
        return (
          <button key={p.id} type="button" role="tab" aria-selected={on} onClick={() => go(i)} style={{ flexGrow: p.share }} className="focus-ring group min-w-36 shrink-0 basis-0 snap-center rounded-lg px-1 pb-1 pt-2 text-left md:min-w-0 md:shrink">
            <span className="relative block h-3 overflow-hidden rounded-[.2rem] bg-paper-2">
              <motion.span className={cn("absolute inset-y-0 left-0 rounded-[.2rem]", n > most * 1.35 ? "bg-ochre" : n >= most * 0.6 ? "bg-sage" : "bg-hi")} initial={false} animate={{ width: `${Math.min(1, n / most) * 100}%` }} transition={{ type: "spring", stiffness: 160, damping: 24 }} /></span>
            <span className={cn("mt-2 block truncate text-base font-semibold", on ? "text-ink" : "text-ink-2 group-hover:text-ink")}><span className="pick">{p.name}</span></span>
            <span className="block text-sm tabular-nums text-ink-3">{n} of about {most}</span>
          </button>);
      })}
    </div>);
}

type Card = { id: number; name: string; guidance: string; description: string; weak_example: string; good_example: string; source_label: string; source_ref: string };
/** What the books in the library say about such a part, one principle at a time. */
function Books({ p }: { p: Part }) {
  const { data } = useFetch<Card[]>(`/guides/advice?kinds=${p.cards.join(",")}`), [i, setI] = React.useState(0), c = data?.length ? data[i % data.length] : null;
  if (!c) return null;
  return (
    <div>
      <div className="flex items-center justify-between gap-3"><h3 className="font-display text-xl font-bold">From the library</h3>
        {data!.length > 1 && <button type="button" onClick={() => setI(i + 1)} aria-label="Another one" className="focus-ring group rounded-full p-2.5 text-ink-2 hover:bg-paper-2 hover:text-hi"><RefreshCw size={20} className="transition-transform duration-500 group-active:rotate-180" /></button>}</div>
      <AnimatePresence mode="wait" initial={false}><motion.div key={c.id} initial={{ opacity: 0, x: 26 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -14 }} transition={{ duration: 0.22 }}>
        <Link href={`/library/principles/${c.id}`} className="focus-ring mt-1 block rounded-lg text-lg font-semibold leading-snug hover:text-hi">{c.name}</Link>
        <p className="mt-1.5 text-base leading-relaxed text-ink-2">{c.guidance || c.description}</p>
        {c.source_label && <p className="mt-2 text-sm leading-snug text-ink-3">{c.source_label}{c.source_ref ? `, ${c.source_ref}` : ""}</p>}</motion.div></AnimatePresence>
    </div>);
}

/** Shows words where they stand in a sheet. */
export const findIn = (box: HTMLTextAreaElement | null, words: string) => { const at = box?.value.indexOf(words) ?? -1; if (at < 0) return; box!.focus(); box!.setSelectionRange(at, at + words.length); };
const lastSentence = (t: string) => (t.trim().match(/[^.!?\n]+[.!?]*["”’]?\s*$/)?.[0] ?? "").trim();

export function WriteStep({ k, done, start }: { k: Kept; done: () => void; /** The part to begin with */ start?: number }) {
  const g = k.guide!, s = shapeOf(g)!, [i, setI] = React.useState(() => start ?? Math.max(0, s.parts.findIndex((p) => countWords(textOf(g, s, p)) < room(g, p) * 0.4))), p = s.parts[Math.min(i, s.parts.length - 1)];
  const key = `${s.id}.${p.id}`, text = textOf(g, s, p), words = countWords(text), most = room(g, p), sheet = React.useRef<HTMLTextAreaElement>(null), top = React.useRef<HTMLDivElement>(null);
  const sprint = useSprint(words, 5), [stuck, setStuck] = React.useState(() => g.id % g.plan.stuck.length), used = g.data.used?.[key] ?? [], before = i > 0 ? lastSentence(textOf(g, s, s.parts[i - 1])) : "", last = i === s.parts.length - 1;
  const write = (t: string) => k.put("parts", key, t || null);
  const go = (n: number) => { k.save(); if (sprint.left !== null) sprint.stop(); setI(n); if ((top.current?.getBoundingClientRect().top ?? 0) < 0) top.current?.scrollIntoView({ behavior: "smooth", block: "start" }); };
  const put = (id: string) => { // a slip is the student's own text: it goes in where the cursor stands
    const n = noteOf(g, id)!, box = sheet.current!, at = document.activeElement === box || box.selectionStart < text.length ? box.selectionStart : text.length, add = n.more ? `${n.text} ${n.more}` : n.text;
    const pre = text.slice(0, at), post = text.slice(at), gap = pre && !/\s$/.test(pre) ? " " : "", end = post && !/^\s/.test(post) ? " " : "";
    write(pre + gap + add + end + post); k.put("used", key, [...new Set([...used, id])]); dropFrom(box, 0.8);
    requestAnimationFrame(() => { box.focus({ preventScroll: true }); const c = (pre + gap + add).length; box.setSelectionRange(c, c); });
  };
  const show = (w: string) => findIn(sheet.current, w);
  const slips = laidOut(g, s).get(p.id) ?? [];
  return (
    <section ref={top} className="scroll-mt-24">
      <Bar g={g} s={s} at={i} go={go} />
      <div className="mt-7 grid items-start gap-x-14 gap-y-10 lg:grid-cols-[minmax(0,1fr)_20rem] xl:grid-cols-[minmax(0,1fr)_23rem]">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div key={p.id} initial={{ opacity: 0, x: 50 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }} transition={{ duration: 0.26, ease: [0.2, 0.8, 0.2, 1] }} className="min-w-0">
            <Said className="font-display text-[2.1rem] font-bold leading-[1.1] tracking-[-.02em] md:text-5xl">{p.name}</Said>
            <p className="mt-3 max-w-[58ch] text-lg leading-relaxed text-ink-2">{p.job}</p>
            {before && <p className="mt-6 max-w-[62ch] font-serif text-lg italic leading-relaxed text-ink-3">{before}</p>}
            <Paper ref={sheet} label={p.name} lines={8} className="mt-4 overflow-hidden" value={text} onChange={write} placeholder="Just begin. It’s only the first version.">
              <Burning s={sprint} /></Paper>
            <div className="mt-3 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
              <p className={cn("text-base tabular-nums", words > most * 1.35 ? "text-ochre" : "text-ink-2")}><b className="text-xl text-ink">{words}</b> of about {most} words</p>
              <Clock s={sprint} />
            </div>
            {sprint.left === null && <Hint text={text} className="mt-3" />}
            <div className="mt-4 flex flex-wrap items-start gap-3">
              <Button size="lg" className="max-w-full !whitespace-normal leading-tight" onClick={() => (last ? (k.save(), done()) : go(i + 1))} disabled={last && !s.parts.some((x) => textOf(g, s, x).trim())}>{last ? "Read it whole" : `Next: ${s.parts[i + 1].name}`} <ArrowRight size={23} /></Button>
              <Begin s={sprint} onStart={() => sheet.current?.focus()} />
            </div>
            <div className="mt-8"><Reader key={key} text={text} got={g.data.looks?.[key]} paused={g.ai.paused} onPlace={show}
              ask={async () => { if (await k.flush()) k.got("looks", key, await api(`/guides/${g.id}/look`, { method: "POST", json: { id: p.id }, stay: true })); }} /></div>
          </motion.div></AnimatePresence>
        <aside aria-label="Help for this part" className="min-w-0 space-y-9">
          {slips.length > 0 && <div>
            <h2 className="font-display text-xl font-bold">Your slips for this part</h2>
            <p className="mt-1 text-base leading-snug text-ink-2">Press one to put your words into the text.</p>
            <div className="mt-4 space-y-4">{slips.map((id) => { const n = noteOf(g, id)!; return <Slip key={id} id={id} q={n.ask} used={used.includes(id)} onClick={() => put(id)} name="Put into the text" lines={5}>{n.more ? `${n.text}\n${n.more}` : n.text}</Slip>; })}</div></div>}
          <div>
            <h2 className="font-display text-xl font-bold">Ways to begin</h2>
            <ul className="mt-2 space-y-1.5">{p.ways.map((w) => <li key={w} className="text-lg leading-snug text-ink-2">{w}</li>)}</ul>
            <p className="mt-4 border-l-4 border-l-ochre pl-4 text-base leading-relaxed text-ink-2">{p.care}</p>
          </div>
          <div className="pane rounded-2xl border border-rule/60 p-5">
            <div className="flex items-center justify-between gap-3"><h2 className="font-display text-xl font-bold">Stuck?</h2>
              <button type="button" onClick={() => setStuck((stuck + 1) % g.plan.stuck.length)} aria-label="Another idea" className="focus-ring group rounded-full p-2.5 text-ink-2 hover:bg-paper-2 hover:text-hi"><RefreshCw size={20} className="transition-transform duration-500 group-active:rotate-180" /></button></div>
            <AnimatePresence mode="wait" initial={false}><motion.p key={stuck} initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -14 }} transition={{ duration: 0.2 }} className="mt-1 text-lg leading-snug text-ink-2">{g.plan.stuck[stuck]}</motion.p></AnimatePresence></div>
          <Books key={p.id} p={p} />
          <Link href={`/academy/${p.lesson}`} className="focus-ring group inline-flex min-h-11 items-center gap-2.5 rounded-lg text-lg font-semibold text-hi underline-offset-4 hover:underline"><BookOpen size={22} /> The lesson about this</Link>
        </aside>
      </div>
    </section>);
}
