"use client";
/** What the student did about the notes of an earlier review. The server compares the two drafts word by word (analysis/progress.py), without the AI;
 *  here that meets the new report: is there a note at the same place again, or is it a strength by now? */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { diffWords } from "@/components/diff";
import { AnimatedNumber } from "@/components/motion";
import type { Looked, Told } from "@/components/second-look";
import { cn, READINESS } from "@/lib/api";
import { Select } from "@/components/pick";

type Span = { start: number; end: number };
export type Past = {
  kind: "issue" | "line" | "fix"; text: string; step: string; question: string; priority: string; quote: string; before: string; start: number; end: number; paragraph: number | null;
  state: "same" | "changed" | "cut"; now: (Span & { text: string }) | null; used: boolean; dismissed: boolean; looked: { check?: Looked; answer?: Told; left?: boolean } | null;
};
type Mark = { id: string; kind: string; ref: Span | null };
type Seen = Past & { again?: Mark; strong?: boolean };

const when = (d: string) => new Date(d).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
const many = (n: number, one: string, more = one + "s") => `${n} ${n === 1 ? one : more}`;

/** A change the way a pen makes it: a line through the old words, the new ones written in. */
export function Pen({ a, b, delay = 0, className }: { a: string; b: string; delay?: number; className?: string }) {
  const parts = React.useMemo(() => {
    const p = diffWords(a, b), size = (t: string) => t.replace(/\s/g, "").length;
    const kept = p.filter((x) => x.op === "same").reduce((n, x) => n + size(x.t), 0);
    return kept / Math.max(size(a), size(b), 1) >= 0.45 ? p : null; // written anew: word by word would be confetti
  }, [a, b]);
  let k = 0;
  if (!parts) return <span className={className}><del className="pen-out" style={{ animationDelay: `${delay}s` }}>{a}</del>{b && <><br /><ins className="pen-in" style={{ animationDelay: `${delay + 0.35}s` }}>{b}</ins></>}</span>;
  return (
    <span className={className}>{parts.map((p, i) => {
      if (p.op === "same") return <span key={i}>{p.t}</span>;
      const C = p.op === "del" ? "del" : "ins";
      return <C key={i} className={p.op === "del" ? "pen-out" : "pen-in"} style={{ animationDelay: `${delay + k++ * 0.22}s` }}>{p.t}</C>;
    })}</span>);
}

/** `more`: only on paper, until someone asks for the rest. */
function Strip({ p, i, live, onNote, onPlace, more }: { p: Seen; i: number; more: boolean; live?: boolean; onNote: (id: string) => void; onPlace: (s: Span) => void }) {
  const [open, setOpen] = React.useState(false);
  const delay = 0.25 + Math.min(i, 6) * 0.18;
  const said = p.state === "cut" ? "Cut." : p.state === "changed"
    ? (p.used ? "Changed to MARGIN’s version." : "Changed.") + (live ? "" : p.again ? " There is a new note here." : p.strong ? " It is one of your strengths now." : " No new note.")
    : p.dismissed ? "You dismissed this note." : live ? "Still the same." : p.again ? "Still the same, and marked again." : "Still the same. Not marked this time.";
  return (
    <motion.li initial={{ opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-20px" }} transition={{ duration: 0.45, delay: Math.min(i, 6) * 0.07, ease: [0.2, 0.8, 0.2, 1] }}
      className={cn("border-t border-rule/70 first:border-t-0", more && "hidden print:block")}>
      <button onClick={() => setOpen(!open)} aria-expanded={open} className="focus-ring group block w-full rounded-lg py-3.5 text-left">
        <span className="block font-serif text-[15.5px] leading-[1.75] text-ink-2">
          {p.state === "same" ? <span className={cn("underline decoration-2 underline-offset-4", p.dismissed ? "decoration-rule" : "decoration-ochre")}>{p.quote}</span>
            : p.now?.text ? <Pen a={p.before} b={p.now.text} delay={delay} />
              : <Pen a={p.quote} b="" delay={delay} />}
        </span>
        <span className="mt-1.5 flex flex-wrap items-center gap-x-3 text-[13px] text-ink-3">
          <span className={cn(p.state !== "same" && !p.again && !live && "text-sage", p.again && "text-ochre")}>{said}{p.state === "changed" && !p.now?.text && " This whole part of the essay is new."}</span>
          <span className="underline decoration-rule underline-offset-4 transition group-hover:text-ink print:hidden">{open ? "Close" : "What the note said"}</span>
        </span>
      </button>
      <AnimatePresence initial={false}>{open && (
        <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.3, ease: [0.2, 0.8, 0.2, 1] }} className="overflow-hidden">
          <div className="space-y-2 pb-4 text-[14.5px] leading-relaxed">
            <p className="text-ink">{p.text}</p>
            {(p.step || p.question) && <p className="text-ink-2"><span className="font-semibold text-ink-3">{p.step ? "What to do: " : "The question: "}</span>{p.step || p.question}</p>}
            <div className="flex flex-wrap gap-4 pt-1 text-[13px] font-semibold print:hidden">
              {p.now && <button onClick={() => onPlace(p.now!)} className="focus-ring rounded text-hi hover:underline">Show in essay</button>}
              {p.again && <button onClick={() => onNote(p.again!.id)} className="focus-ring rounded text-hi hover:underline">Open the new note</button>}
            </div>
          </div>
        </motion.div>)}</AnimatePresence>
    </motion.li>);
}

function Column({ title, tone, of, live, onNote, onPlace }: { title: string; tone: string; of: Seen[]; live?: boolean; onNote: (id: string) => void; onPlace: (s: Span) => void }) {
  const [all, setAll] = React.useState(false);
  const notes = of.filter((p) => p.kind !== "fix"), errors = of.filter((p) => p.kind === "fix"), most = live ? 3 : 4;
  return (
    <div className="min-w-0">
      <h3 className="flex items-baseline gap-2.5 text-[15px] font-bold"><span className={cn("font-display text-2xl font-extrabold", tone)}><AnimatedNumber value={of.length} /></span>{title}</h3>
      <ul className="mt-1">
        {notes.map((p, i) => <Strip key={p.start + p.kind} p={p} i={i} live={live} onNote={onNote} onPlace={onPlace} more={!all && i >= most} />)}
        {notes.length > most && <li className="border-t border-rule/70 py-3 print:hidden"><button onClick={() => setAll(!all)} className="focus-ring rounded text-[13px] font-semibold text-hi hover:underline">{all ? "Show fewer" : `Show ${notes.length - most} more`}</button></li>}
        {errors.length > 0 && (
          <li className="border-t border-rule/70 py-3.5 first:border-t-0">
            <p className="text-[13px] text-ink-3">{errors[0].state === "same" ? `${many(errors.length, "small error")} still there` : `${many(errors.length, "small error")} corrected`}</p>
            <div className="mt-2 flex flex-wrap gap-1.5">{errors.slice(0, 12).map((p, i) => (
              <motion.button key={p.start} initial={{ opacity: 0, scale: 0.8 }} whileInView={{ opacity: 1, scale: 1 }} viewport={{ once: true }} transition={{ delay: i * 0.04, type: "spring", stiffness: 380, damping: 24 }}
                onClick={() => p.now && onPlace(p.now)} title={p.text} className="max-w-full truncate rounded-lg bg-sky-soft px-2.5 py-1 font-serif text-[14px] text-ink-2 transition hover:text-ink">
                {p.state === "same" ? p.quote : <span className="pen-out" style={{ animationDelay: `${0.4 + i * 0.08}s` }}>{p.quote}</span>}</motion.button>))}</div>
          </li>)}
      </ul>
    </div>);
}

function Fact({ label, className, children }: { label: string; className?: string; children: React.ReactNode }) {
  return <div className={className}><dt className="text-[13px] text-ink-3">{label}</dt><dd className="mt-1 flex flex-wrap items-center gap-2 text-[15px] font-semibold text-ink">{children}</dd></div>;
}
const Then = () => <motion.span initial={{ x: -8, opacity: 0 }} whileInView={{ x: 0, opacity: 1 }} viewport={{ once: true }} transition={{ delay: 0.5, type: "spring", stiffness: 200, damping: 16 }} className="text-ink-3"><ArrowRight size={16} aria-hidden /><span className="sr-only">then</span></motion.span>;

/** `marks`: the notes of the report on this page. `live`: it is still being written, so only the comparison of the two texts is shown. */
export function Since({ r, marks = [], live, onNote = () => {}, onPlace, className }: { r: any; marks?: Mark[]; live?: boolean; onNote?: (id: string) => void; onPlace: (s: Span) => void; className?: string }) {
  const [other, setOther] = React.useState<number | null>(null);
  const { data: d } = useFetch<any>(`/reviews/${r.id}/since${other ? `?other=${other}` : ""}`);
  if (!d?.review) return null;
  const notes: Seen[] = (d.notes as Past[]).map((p) => {
    const here = p.now ? marks.filter((m) => m.ref && m.ref.start < p.now!.end && p.now!.start < m.ref.end) : [];
    return { ...p, again: here.find((m) => m.kind !== "strength"), strong: here.some((m) => m.kind === "strength") };
  });
  const changed = notes.filter((p) => p.state !== "same"), same = notes.filter((p) => p.state === "same"), quiet = changed.filter((p) => !p.again).length;
  const past = d.review, level = past.mode === r.mode ? r.result?.readiness?.level : null;
  const kept: string[] = past.remembered, stays: string[] = r.result?.remembered || [];
  if (!notes.length && !d.same_text) return null;
  const n = notes.length;
  return (
    <motion.section initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, ease: [0.2, 0.8, 0.2, 1] }} aria-label="Since an earlier review" data-testid="since"
      className={cn("rounded-[2rem] border border-rule/70 bg-card/60", live ? "p-5 md:p-6" : "p-6 md:p-10", className)}>
      <div className={cn("grid gap-x-12 gap-y-6", !live && "lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]")}>
        <div>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ink-3">
            <h2 className="text-sm font-medium tracking-normal">Since your review of</h2>
            {d.earlier.length > 1
              ? <Select value={past.id} onChange={(e) => setOther(+e.target.value)} aria-label="Compare with another review" className="-ml-1.5 !h-9 !w-auto max-w-full rounded-lg !px-2 !text-sm font-semibold text-ink-2 print:border-0 print:bg-transparent">
                {d.earlier.map((e: any) => <option key={e.id} value={e.id}>{when(e.created_at)}, {e.mode_label.replace(/ Review$/, "")}</option>)}</Select>
              : <span className="-ml-1.5 font-semibold text-ink-2">{when(past.created_at)}</span>}
          </div>
          <p className={cn("mt-3 font-display font-bold leading-[1.15] tracking-[-.02em]", live ? "text-xl md:text-2xl" : "text-2xl md:text-[2.3rem]")}>
            {d.same_text ? "Your draft is word for word the same."
              : !changed.length ? (n === 1 ? "The passage marked then is still the same." : `The ${n} passages marked then are all still the same.`)
                : changed.length === n ? (n === 1 ? "You changed the passage marked then." : <>You changed all <span className="text-sage"><AnimatedNumber value={n} /></span> passages marked then.</>)
                  : <>You changed <span className="text-sage"><AnimatedNumber value={changed.length} /></span> of the {n} passages marked then.</>}</p>
          <p className="mt-2.5 max-w-xl text-[15px] leading-relaxed text-ink-2">
            {d.same_text ? "So whatever is different in this report comes from the AI, which doesn’t see the same things every time, and not from your writing."
              : live ? "The new notes will show how the changed passages read now."
                : !changed.length ? "You worked on other parts of the draft."
                  : !quiet ? "Each of the changed passages has a new note." : quiet === changed.length ? "Nothing is marked there any more." : `${quiet} of them ${quiet === 1 ? "has" : "have"} no note any more.`}</p>
        </div>
        {!live && !d.same_text && (
          <dl className="grid content-start gap-5 sm:grid-cols-2 lg:grid-cols-1">
            {level && past.readiness && READINESS[past.readiness] && READINESS[level] && <Fact label="How close it is">
              {past.readiness === level ? <>Still “{READINESS[level].label.toLowerCase()}”</> : <><span className={cn("rounded-full px-3 py-1 text-sm", READINESS[past.readiness].tone)}>{READINESS[past.readiness].label}</span><Then />
                <motion.span initial={{ scale: 0.6, opacity: 0 }} whileInView={{ scale: 1, opacity: 1 }} viewport={{ once: true }} transition={{ delay: 0.7, type: "spring" }} className={cn("rounded-full px-3 py-1 text-sm", READINESS[level].tone)}>{READINESS[level].label}</motion.span></>}</Fact>}
            {d.words[0] !== d.words[1] && <Fact label="Length"><span className="tabular-nums text-ink-3">{d.words[0]}</span><Then /><span><AnimatedNumber value={d.words[1]} /> words</span></Fact>}
            {kept.length > 0 && stays.length > 0 && kept.join() !== stays.join() && <Fact className="sm:col-span-2 lg:col-span-1" label="What a reader would have remembered then">
              <span className="font-serif text-[15px] font-normal italic leading-relaxed text-ink-2">{kept.join("; ")}</span></Fact>}
          </dl>)}
      </div>
      {!d.same_text && n > 0 && (<>
        <div className={cn("mt-8 grid gap-x-12 gap-y-9", !live && changed.length > 0 && same.length > 0 && "lg:grid-cols-2")}>
          {changed.length > 0 && <Column title="changed" tone="text-sage" of={changed} live={live} onNote={onNote} onPlace={onPlace} />}
          {same.length > 0 && <Column title="still the same" tone="text-ochre" of={same} live={live} onNote={onNote} onPlace={onPlace} />}
        </div>
        <p className="mt-6 text-xs leading-relaxed text-ink-3">MARGIN compares your two drafts word by word, without the AI. It can see that you changed a passage; whether it is better now is for you to judge.</p>
      </>)}
    </motion.section>);
}
