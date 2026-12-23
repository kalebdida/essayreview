"use client";
/** One question at a time. What is kept becomes a slip of paper and floats on the water beside it. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Check, CornerDownLeft, Lightbulb, Loader2, MessageCircleQuestion, SkipForward } from "lucide-react";
import * as React from "react";
import { api, cn, countWords } from "@/lib/api";
import { type Nudge, nudge } from "@/lib/nudge";
import { Button } from "../ui";
import { type Data, full, type Kept, type Question } from "./keep";
import { Paper, Said, Slip } from "./paper";

/** The word that hides something, a moment after the typing stops. */
function useNudge(text: string) {
  const [passed, setPassed] = React.useState<string[]>([]), [n, setN] = React.useState<Nudge | null>(null);
  React.useEffect(() => { const t = setTimeout(() => setN(nudge(text, passed)), text ? 900 : 0); return () => clearTimeout(t); }, [text, passed]);
  return { n: n && text.toLowerCase().includes(n.word.toLowerCase()) ? n : null, pass: () => n && setPassed([...passed, n.word.toLowerCase()]) };
}

export function Hint({ text, className }: { text: string; className?: string }) {
  const { n, pass } = useNudge(text);
  return (
    <div aria-live="polite" className={cn("min-h-8", className)}><AnimatePresence mode="wait">{n && (
      <motion.p key={n.word} initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="flex flex-wrap items-baseline gap-x-2 gap-y-1 text-base text-ink-2">
        <span><span className="hl font-serif [--hl:var(--color-margin)]">{n.word}</span> {n.say}</span>
        <button type="button" onClick={pass} className="focus-ring rounded text-sm text-ink-3 underline underline-offset-4 hover:text-ink">It’s fine as it is</button></motion.p>)}</AnimatePresence></div>);
}

/** MARGIN asks further about one answer. Only when the button is pressed, because only then does the answer go to the AI. */
function Further({ k, q, text }: { k: Kept; q: Question; text: string }) {
  const g = k.guide!, asked = g.data.asked?.[q.id], [busy, setBusy] = React.useState(false), [why, setWhy] = React.useState("");
  const go = async () => {
    if (g.ai.paused) return setWhy(g.ai.paused);
    setBusy(true); setWhy("");
    try { if (await k.flush()) k.got("asked", q.id, await api(`/guides/${g.id}/ask`, { method: "POST", json: { id: q.id }, stay: true })); }
    catch (e: any) { setWhy(e.message); } finally { setBusy(false); }
  };
  return (<>
    {(full(text) && countWords(text) >= 5 || asked) && !asked && (
      <Button type="button" variant="ghost" onClick={go} disabled={busy}>{busy ? <><Loader2 size={21} className="animate-spin" /> MARGIN is reading it</> : <><MessageCircleQuestion size={22} /> Ask me more about this</>}</Button>)}
    <AnimatePresence>{(asked || why) && (
      <motion.div key={asked?.question ?? "why"} initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} transition={{ duration: 0.4, ease: [0.2, 0.8, 0.2, 1] }} className="w-full overflow-clip">
        {asked ? (
          <div className="pb-2 pt-4">
            {asked.words && <p className="font-serif text-lg text-ink-2"><span className="hl">{asked.words}</span></p>}
            <Said as="p" className="mt-2 font-display text-2xl font-bold leading-snug">{asked.question}</Said>
            <Paper label={asked.question} className="mt-4" lines={2} value={g.data.replies?.[q.id] ?? ""} onChange={(t) => k.put("replies", q.id, t || null)} />
            <button type="button" onClick={go} disabled={busy} className="focus-ring mt-3 rounded text-base text-ink-3 underline underline-offset-4 hover:text-ink">{busy ? "One moment" : "Ask me something else"}</button>
            {why && <p role="alert" className="mt-2 text-base text-margin">{why}</p>}
          </div>) : <p role="alert" className="pt-3 text-base text-ink-2">{why}</p>}
      </motion.div>)}</AnimatePresence>
  </>);
}

export function Asking({ k, into, questions, need, top, further, done, doneLabel, enough }: {
  k: Kept; into: "answers" | "dig"; questions: Question[]; need: number; top?: React.ReactNode; further?: boolean; done: () => void; doneLabel: string;
  /** What is said beside the slips, by how many there are */ enough: (n: number) => string;
}) {
  const g = k.guide!, texts = (g.data[into] ?? {}) as Record<string, string>, skipped = g.data.skipped ?? {};
  const next = (after?: string) => { // the next one that is still open, from here on, and then from the start
    const from = after ? questions.findIndex((q) => q.id === after) + 1 : 0, open = [...questions.slice(from), ...questions.slice(0, from)].filter((q) => !full(texts[q.id]) && q.id !== after);
    return (open.find((q) => !skipped[q.id]) ?? null)?.id ?? null;
  };
  const [now, setNow] = React.useState<string | null>(() => next()), [landed, setLanded] = React.useState<string | null>(null), [example, setExample] = React.useState(false), started = React.useRef(false);
  const q = questions.find((x) => x.id === now), text = now ? texts[now] ?? "" : "", top0 = React.useRef<HTMLDivElement>(null);
  const kept = questions.filter((x) => full(texts[x.id]) && x.id !== now), n = questions.filter((x) => full(texts[x.id])).length, left = questions.filter((x) => !full(texts[x.id]) && skipped[x.id]);
  const go = (to: string | null) => { started.current = true; setExample(false); setNow(to); if ((top0.current?.getBoundingClientRect().top ?? 0) < 0) top0.current?.scrollIntoView({ behavior: "smooth", block: "start" }); };
  const keep = () => { if (!q || !full(text)) return; setLanded(q.id); k.save(); go(next(q.id)); };
  const skip = () => { if (!q) return; k.put("skipped" as keyof Data, q.id, true); go(next(q.id)); };
  const fact = q?.fact;
  return (
    <div ref={top0} className="grid scroll-mt-24 items-start gap-x-14 gap-y-10 lg:grid-cols-[minmax(0,1fr)_19rem] xl:grid-cols-[minmax(0,1fr)_22rem]">
      <div className="min-w-0">
        {top}
        <AnimatePresence mode="popLayout" initial={false}>
          {q ? (
            <motion.section key={q.id} initial={started.current ? { opacity: 0, x: 60 } : false} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, transition: { duration: 0.14 } }} transition={{ duration: 0.42, ease: [0.16, 1, 0.3, 1] }}>
              <Said className="max-w-[22ch] font-display text-[2.1rem] font-bold leading-[1.1] tracking-[-.02em] md:text-5xl">{q.ask}</Said>
              <p className="mt-4 max-w-[52ch] text-lg leading-relaxed text-ink-2">{q.hint}</p>
              <motion.div layoutId={`slip-${q.id}`} transition={{ type: "spring", stiffness: 260, damping: 28 }} className="mt-6">
                <Paper key={q.id} label={q.ask} focus={started.current || undefined} lines={3} value={text} onChange={(t) => k.put(into, q.id, t || null)} onEnter={keep} /></motion.div>
              <Hint text={fact ? "" : text} className="mt-3" />
              <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-3">
                <Button type="button" size="lg" onClick={keep} disabled={!full(text)}>Keep it <CornerDownLeft size={22} className="max-md:hidden" /><Check size={22} className="md:hidden" /></Button>
                <Button type="button" variant="ghost" onClick={skip}>Skip <SkipForward size={20} /></Button>
                {q.sample && <Button type="button" variant="ghost" aria-expanded={example} onClick={() => setExample(!example)}><Lightbulb size={21} /> {example ? "Hide the example" : "Show an example"}</Button>}
                {n >= need && <Button type="button" variant="accent" onClick={done} className="lg:hidden">{doneLabel} <ArrowRight size={21} /></Button>}
                {further && <Further key={q.id} k={k} q={q} text={text} />}
              </div>
              <AnimatePresence>{example && (
                <motion.div initial={{ opacity: 0, y: 24, rotate: 4 }} animate={{ opacity: 1, y: 0, rotate: 0 }} exit={{ opacity: 0, y: 10 }} transition={{ type: "spring", stiffness: 240, damping: 20 }} className="mt-6 max-w-lg">
                  <div className="slip px-5 pb-5 pt-3 [--lie:.8deg] before:!bg-[#ffd3e6]"><span className="q block text-xs font-medium">{fact ? "What it should look like" : "A made-up answer, to show how small it can be"}</span><span className="mt-1 block text-lg leading-snug">{q.sample}</span></div></motion.div>)}</AnimatePresence>
            </motion.section>
          ) : (
            <motion.section key="over" initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}>
              <Said className="max-w-[20ch] font-display text-[2.1rem] font-bold leading-[1.1] tracking-[-.02em] md:text-5xl">{n >= need ? "That’s all of them." : "Those were the questions."}</Said>
              <p className="mt-4 max-w-[52ch] text-lg leading-relaxed text-ink-2">{n >= need ? "Read your slips once more. Press one to change it." : `${need - n} more and you can go on.`}{left.length > 0 && ` You skipped ${left.length}.`}</p>
              <div className="mt-6 flex flex-wrap gap-3">
                {n >= need && <Button size="lg" onClick={done}>{doneLabel} <ArrowRight size={23} /></Button>}
                {left.length > 0 && <Button variant="outline" size={n >= need ? "md" : "lg"} onClick={() => { left.forEach((x) => k.put("skipped" as keyof Data, x.id, null)); go(left[0].id); }}>Look at the skipped ones</Button>}</div>
            </motion.section>)}
        </AnimatePresence>
      </div>
      <aside aria-label="What you kept" className="min-w-0 lg:sticky lg:top-28">
        <p className="flex items-baseline gap-2.5"><motion.span key={n} initial={{ scale: 1.5, color: "#ffe14d" }} animate={{ scale: 1, color: "#f4f0e6" }} transition={{ type: "spring", stiffness: 300, damping: 14 }} className="font-display text-4xl font-extrabold tabular-nums">{n}</motion.span>
          <span className="font-display text-xl font-bold">{n === 1 ? "slip" : "slips"}</span></p>
        <p className="mt-1 text-base leading-snug text-ink-2">{enough(n)}</p>
        <AnimatePresence>{n >= need && q && <motion.div initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} transition={{ type: "spring", stiffness: 340, damping: 16 }} className="mt-4 origin-left max-lg:hidden"><Button variant="accent" onClick={done}>{doneLabel} <ArrowRight size={21} /></Button></motion.div>}</AnimatePresence>
        <div className="-mx-4 mt-5 flex snap-x gap-4 overflow-x-auto px-5 pb-6 pt-2 lg:mx-0 lg:max-h-[56dvh] lg:flex-col-reverse lg:justify-end lg:gap-3 lg:overflow-y-auto lg:overflow-x-visible lg:px-2">
          {kept.map((x) => <Slip key={x.id} id={x.id} q={x.ask} lands={landed === x.id} float onClick={() => go(x.id)} name="Change" className="w-56 shrink-0 snap-center lg:w-full">{texts[x.id]}</Slip>)}
        </div>
      </aside>
    </div>);
}
