"use client";
/** A review the way it is read: while the notes arrive (LiveReview), and finished (Report). For the reviews of a student, and for the examples everyone may open. */
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, ArrowLeft, ArrowRight, BookMarked, Check, ChevronDown, Copy, Play, Printer, Star, Wand2, X } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "@/components/link";
import * as React from "react";
import { createPortal } from "react-dom";
import { missing } from "@/components/three/missing";
import { Diff } from "@/components/diff";
import { saveDrafts } from "@/components/draft";
import { useSome } from "@/components/browse";
import { AnimatedNumber, FillBar } from "@/components/motion";
import { AppShell, Back } from "@/components/shell";
import { AnswerQuestion, type Told } from "@/components/second-look";
import { Since } from "@/components/since";
import { Badge, Button, Fold, PriorityBadge, Textarea, useLayer } from "@/components/ui";
import { api, cn, READINESS } from "@/lib/api";

const MarkedPage = dynamic(() => import("@/components/three/marked-page").catch(missing), { ssr: false });
const ReadingScene = dynamic(() => import("@/components/three/reading-scene").catch(missing), { ssr: false });

type Kind = "strength" | "issue" | "line" | "fix";
type Ref = { start: number; end: number; text: string; paragraph?: number | null };
type Note = {
  id: string; kind: Kind; priority: string; title: string; quote: string; ref: Ref | null; para: number | null;
  suggestion?: string; benefit?: string; drawback?: string; subjective?: boolean; sug?: any;
  observation?: string; effect?: string; question?: string; withheld?: boolean; confidence?: string; rule?: boolean; fix?: string; job?: string;
};

const KIND: Record<Kind, { label: string; plural: string; color: string; soft: string }> = {
  issue: { label: "Issue", plural: "Issues", color: "#ff6fae", soft: "rgb(255 111 174 / .22)" },
  line: { label: "Line note", plural: "Line notes", color: "#ffa34d", soft: "rgb(255 163 77 / .22)" },
  fix: { label: "Fix", plural: "Fixes", color: "#7cc4ff", soft: "rgb(124 196 255 / .22)" },
  strength: { label: "Strength", plural: "Strengths", color: "#5fe8b5", soft: "rgb(95 232 181 / .2)" },
};
const labelOf = (n: Note) => (n.job === "ask" && n.question ? "Question" : n.job === "tighten" ? "Shorter version" : KIND[n.kind].label);
const FOCUS = { color: "#ffe14d", soft: "rgb(255 225 77 / .3)" }; // the passage being read right now
const PORDER: Record<string, number> = { critical: 0, important: 1, optional: 2 };
const DIM_LABEL = (d: string) => d.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
const PARA_RE = /[^\n]+(?:\n(?!\s*\n)[^\n]+)*/g;
const LINE_RE = /[^\n]+/g;

// Mirrors the backend: blank lines separate paragraphs; text with only single line breaks treats each line as one.
function paragraphSpans(text: string) {
  const out: { start: number; end: number }[] = [];
  const re = /\n\s*\n/.test(text) ? PARA_RE : LINE_RE;
  for (const m of text.matchAll(re)) if (m[0].trim()) out.push({ start: m.index!, end: m.index! + m[0].length });
  return out;
}

/* ---------- data shaping ---------- */
function buildNotes(r: any): Note[] {
  const res = r.result, text: string = r.reviewed_text || "";
  const paras = paragraphSpans(text);
  const paraOf = (ref: Ref | null) => {
    if (!ref) return null;
    if (ref.paragraph) return ref.paragraph;
    let p = 0; paras.forEach((x, i) => { if (x.start <= ref.start) p = i + 1; });
    return p || null;
  };
  const sugs: any[] = r.suggestions || [];
  const findSug = (ref: Ref | null, kind: string) => ref ? sugs.find((s) => s.start === ref.start && s.end === ref.end && (kind === "fix" ? s.kind === "correction" : s.kind !== "correction")) : undefined;
  const out: Note[] = [];
  const fixOf = (ref: Ref | null) => ref ? res.recommendations.find((x: any) => x.quote_ref?.start === ref.start && x.quote_ref?.end === ref.end)?.action : undefined;
  res.weaknesses.forEach((w: any, i: number) => out.push({ id: `w${i}`, kind: "issue", fix: fixOf(w.quote_ref), priority: w.priority, title: w.point, quote: w.quote, ref: w.quote_ref, para: paraOf(w.quote_ref), question: w.question, subjective: w.subjective, confidence: w.confidence }));
  res.line_comments.forEach((c: any, i: number) => out.push({ id: `c${i}`, kind: "line", priority: c.priority, title: c.comment, quote: c.quote, ref: c.quote_ref, para: paraOf(c.quote_ref),
    suggestion: c.suggestion, benefit: c.benefit, drawback: c.drawback, sug: findSug(c.quote_ref, "line"),
    observation: c.observation, effect: c.effect, question: c.question, withheld: c.withheld_suggestion, confidence: c.confidence, job: c.kind }));
  res.corrections.forEach((c: any, i: number) => out.push({ id: `x${i}`, kind: "fix", priority: "important", title: c.explanation || "", quote: c.quote, ref: c.quote_ref, para: paraOf(c.quote_ref),
    suggestion: c.corrected, sug: findSug(c.quote_ref, "fix"), rule: c.source === "rule" }));
  res.strengths.forEach((s: any, i: number) => out.push({ id: `s${i}`, kind: "strength", priority: "optional", title: s.point, quote: s.quote, ref: s.quote_ref, para: paraOf(s.quote_ref), confidence: s.confidence }));
  return out;
}

/* ---------- annotated essay ---------- */
function AnnotatedEssay({ text, notes, active, onPick, hidden, spotlight, focus }: { text: string; notes: Note[]; active: string | null; onPick: (id: string) => void; hidden: Set<Kind>; spotlight?: Kind | null; focus?: { start: number; end: number } | null }) {
  const [hover, setHover] = React.useState<{ n: Note; x: number; y: number } | null>(null);
  const box = React.useRef<HTMLDivElement>(null);
  const reading = focus && !notes.some((n) => n.ref && n.ref.start < focus.end && focus.start < n.ref.end)
    ? [{ id: "focus", kind: "line", priority: "", title: "", quote: "", ref: { ...focus, text: "" }, para: null } as Note] : [];
  const spans = [...notes.filter((n) => n.ref && !hidden.has(n.kind)), ...reading].sort((a, b) => a.ref!.start - b.ref!.start || (b.ref!.end - b.ref!.start) - (a.ref!.end - a.ref!.start));
  const paras = paragraphSpans(text);
  let k = 0;
  return (
    <div ref={box} className="relative" onMouseLeave={() => setHover(null)}>
      {paras.map((p, pi) => {
        const out: React.ReactNode[] = []; let pos = p.start;
        for (const s of spans) {
          const st = Math.max(s.ref!.start, p.start), en = Math.min(s.ref!.end, p.end);
          if (en <= st || st < pos) continue;
          if (st > pos) out.push(text.slice(pos, st));
          const here = s.id === "focus";
          const c = here ? FOCUS : KIND[s.kind], on = active === s.id || spotlight === s.kind, idx = k++, dim = !!spotlight && spotlight !== s.kind;
          out.push(
            <mark key={s.id + st} id={st === s.ref!.start ? `span-${s.id}` : undefined} onClick={() => !here && onPick(s.id)} data-kind={here ? "reading" : s.kind}
              onMouseEnter={(e) => { if (here) return; const r = e.currentTarget.getBoundingClientRect(), pr = box.current!.getBoundingClientRect(); setHover({ n: s, x: Math.min(r.left - pr.left, pr.width - 300), y: r.bottom - pr.top }); }}
              className={cn("cursor-pointer rounded-[3px] px-[1px] text-ink transition-[color,box-shadow,opacity] duration-300", dim && "opacity-40")}
              style={{
                backgroundImage: `linear-gradient(${on ? c.color : c.soft}, ${on ? c.color : c.soft})`, backgroundRepeat: "no-repeat", backgroundPosition: "0 100%",
                backgroundSize: "100% 100%", color: on ? "#0e1433" : undefined, boxShadow: `inset 0 -2px 0 ${c.color}`,
                animation: `swipe .8s ${200 + Math.min(idx, 25) * 70}ms cubic-bezier(.65,0,.35,1) both`, WebkitBoxDecorationBreak: "clone", boxDecorationBreak: "clone",
              }}>{text.slice(st, en)}</mark>);
          pos = en;
        }
        out.push(text.slice(pos, p.end));
        return (
          <div key={pi} className="group relative grid grid-cols-[2.2rem_1fr] gap-2">
            <span className="select-none pt-[.4rem] text-right font-sans text-sm font-bold text-ink-3 transition-colors group-hover:text-hi">P{pi + 1}</span>
            <p className="mb-5 whitespace-pre-wrap font-serif text-[1.06rem] leading-[1.95] text-ink/95">{out}</p>
          </div>
        );
      })}
      <AnimatePresence>
        {hover && (
          <motion.div key={hover.n.id} initial={{ opacity: 0, y: 6, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}
            className="pointer-events-none absolute z-20 w-[min(20rem,90%)] rounded-2xl border bg-paper/95 p-3.5 text-base shadow-2xl"
            style={{ left: Math.max(0, hover.x), top: hover.y + 8, borderColor: KIND[hover.n.kind].color + "77" }}>
            <p className="text-sm font-bold" style={{ color: KIND[hover.n.kind].color }}>{KIND[hover.n.kind].label}{hover.n.kind === "issue" || hover.n.kind === "line" ? `, ${hover.n.priority}` : ""}</p>
            <p className="mt-1 line-clamp-4 leading-snug text-ink">{hover.n.kind === "fix" ? `Change to: ${hover.n.suggestion}` : hover.n.title}</p>
            <p className="mt-1.5 text-sm text-ink-3">Click to open the note</p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/** Brings a passage of the essay into view, whether there is a note on it or not. */
function useSpot(notes: Note[], show: (id: string) => void) {
  const [spot, setSpot] = React.useState<{ start: number; end: number } | null>(null);
  const place = (s: { start: number; end: number }) => {
    const n = notes.find((x) => x.ref && x.ref.start < s.end && s.start < x.ref.end);
    setSpot(n ? null : { ...s });
    if (n) show(n.id); else setTimeout(() => document.getElementById("span-focus")?.scrollIntoView({ behavior: "smooth", block: "center" }), 60);
  };
  return { spot, place };
}

/* ---------- note card ---------- */
/** A finished report, whose questions can be answered on the spot. (In an example they can't: it isn't the reader's essay.) */
const Finished = React.createContext<{ rid: number; looks: Record<string, { answer?: Told }>; onUse: () => void } | "example" | null>(null);

function Question({ n }: { n: Note }) {
  const where = React.useContext(Finished), on = where === "example" ? null : where, at = n.ref, done = ["accepted", "edited"].includes(n.sug?.status);
  return (
    <div className="mt-4 rounded-xl border border-sky/30 bg-sky-soft p-3.5">
      <p className="mb-1 text-sm font-bold text-sky">A question for you</p>
      <p className="text-base leading-relaxed text-ink">{n.question}</p>
      {n.withheld && <p className="mt-2 text-sm text-ink-3">MARGIN drafted a rewrite here but held it back, because it added details that aren&apos;t in your essay. Only you know what really happened.</p>}
      {on && at && n.sug?.status !== "stale" && (!done || on.looks[`${at.start}-${at.end}`]?.answer) && <AnswerQuestion rid={on.rid} at={at} quote={n.quote} past={on.looks[`${at.start}-${at.end}`]?.answer}
        applied={done ? n.sug.final_text : null} ready={saveDrafts} onUse={on.onUse} />}
      {where === "example" && <p className="mt-2 text-base leading-relaxed text-ink-2">In a review of your own you answer here, and MARGIN shows how your answer could go into the sentence.</p>}
    </div>);
}

function NoteCard({ n, active, onLocate, onAct, busy, writing }: { n: Note; active: boolean; onLocate: () => void; onAct: (n: Note, action: "accept" | "reject" | "reset") => void; busy: boolean; writing?: boolean }) {
  const c = KIND[n.kind];
  const [copied, setCopied] = React.useState(false);
  const status = n.sug?.status;
  const done = status === "accepted" || status === "edited";
  return (
    <motion.article layout id={`item-${n.id}`} initial={{ opacity: 0, y: 16 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-40px" }}
      transition={{ duration: 0.45, ease: [0.2, 0.8, 0.2, 1] }}
      className={cn("group relative overflow-hidden rounded-2xl border bg-card/80 p-5 pl-6 transition-shadow duration-300", active ? "shadow-[0_0_0_2px_var(--ring)]" : "border-rule/70 hover:border-rule")}
      style={{ ["--ring" as any]: c.color, borderColor: active ? c.color : undefined }}>
      <span className="absolute inset-y-0 left-0 w-1" style={{ background: c.color }} />
      <div className="mb-2.5 flex flex-wrap items-center gap-2">
        <span className="text-sm font-bold" style={{ color: c.color }}>{labelOf(n)}</span>
        {(n.kind === "issue" || n.kind === "line") && <PriorityBadge p={n.priority} />}
        {n.para && <button onClick={onLocate} title="Show in essay" className="focus-ring inline-flex min-h-9 items-center rounded-full bg-paper-2 px-3.5 text-sm font-bold text-ink-2 transition hover:-translate-y-0.5 hover:bg-hi hover:text-paper">P{n.para}</button>}
        {n.subjective && <Badge>Matter of taste</Badge>}
        {n.confidence === "medium" && <span title="MARGIN is less sure about this note: check it against your own reading before acting on it."><Badge tone="ochre">Tentative</Badge></span>}
        {n.rule && <span title="Found by a fixed spelling and punctuation rule, not the AI model."><Badge tone="sky">Rule check</Badge></span>}
        {done && <Badge tone="green"><Check size={15} /> Applied</Badge>}
        {status === "rejected" && <Badge>Dismissed</Badge>}
        {status === "stale" && <Badge tone="ochre">Passage changed</Badge>}
      </div>
      {n.kind === "fix" ? (
        <>
          <Diff a={n.quote} b={n.suggestion || ""} className="font-serif text-lg leading-relaxed" />
          {n.title && <p className="mt-2 text-base text-ink-2">{n.title}</p>}
        </>
      ) : (
        <>
          {n.kind === "line" && n.observation && n.effect ? (
            <div className="space-y-1.5">
              <p className="text-lg leading-relaxed text-ink"><span className="mr-1.5 text-sm font-bold text-ink-3">What the text does</span>{n.observation}</p>
              {n.effect && <p className="text-lg leading-relaxed text-ink-2"><span className="mr-1.5 text-sm font-bold text-ink-3">Likely effect</span>{n.effect}</p>}
            </div>
          ) : <p className="text-lg leading-relaxed text-ink">{n.title}</p>}
          {n.quote ? (
            <button onClick={onLocate} className="mt-3 block w-full rounded-xl border-l-2 bg-paper/50 px-3.5 py-2 text-left font-serif text-base italic leading-relaxed text-ink-2 transition hover:bg-paper-2/80"
              style={{ borderColor: c.color }}>&ldquo;{n.quote}&rdquo;</button>
          ) : n.kind !== "strength" && <p className="mt-2 text-sm text-ink-3">No verifiable quotation for this point.</p>}
        </>
      )}
      {n.kind === "issue" && (n.fix || writing) && (
        <div className="mt-4 rounded-xl bg-paper-2/60 p-3.5">
          <p className="mb-1 text-sm font-bold text-sage">What to do</p>
          {n.fix ? <motion.p initial={writing === undefined ? false : { opacity: 0 }} animate={{ opacity: 1 }} className="text-base leading-relaxed text-ink">{n.fix}</motion.p>
            : <div className="skeleton h-5 w-4/5 rounded-md" aria-label="Being written" />}
        </div>
      )}
      {n.question && <Question n={n} />}
      {n.kind === "line" && n.suggestion && (
        <div className="mt-4 rounded-xl bg-paper-2/60 p-3.5">
          <p className="mb-1.5 text-sm font-semibold text-ink-3">Suggested revision, shown as changes to your sentence</p>
          <Diff a={n.quote} b={n.suggestion} className="font-serif text-lg leading-relaxed" />
          {(n.benefit || n.drawback) && (
            <div className="mt-3 grid gap-2 text-base sm:grid-cols-2">
              {n.benefit && <p><span className="font-semibold text-sage">Gains: </span><span className="text-ink-2">{n.benefit}</span></p>}
              {n.drawback && <p><span className="font-semibold text-margin">Costs: </span><span className="text-ink-2">{n.drawback}</span></p>}
            </div>
          )}
        </div>
      )}
      {n.suggestion && n.sug && (
        <div className="mt-4 flex flex-wrap gap-2 print:hidden">
          {!done && status !== "stale" && <Button size="sm" disabled={busy} onClick={() => onAct(n, "accept")}><Wand2 size={18} /> Apply to essay</Button>}
          {status === "pending" && <Button size="sm" variant="ghost" disabled={busy} onClick={() => onAct(n, "reject")}><X size={18} /> Dismiss</Button>}
          {status === "rejected" && <Button size="sm" variant="ghost" disabled={busy} onClick={() => onAct(n, "reset")}>Undo dismiss</Button>}
          <Button size="sm" variant="ghost" onClick={() => { navigator.clipboard?.writeText(n.suggestion!); setCopied(true); setTimeout(() => setCopied(false), 1500); }}>
            {copied ? <><Check size={18} /> Copied</> : <><Copy size={18} /> Copy</>}
          </Button>
        </div>
      )}
    </motion.article>
  );
}

/* ---------- walkthrough ---------- */
function Walkthrough({ notes, text, start, onClose, onAct, busy }: { notes: Note[]; text: string; start: number; onClose: () => void; onAct: (n: Note, a: "accept" | "reject" | "reset") => void; busy: boolean }) {
  const [i, setI] = React.useState(start);
  const [dir, setDir] = React.useState(1);
  const box = React.useRef<HTMLDivElement>(null);
  const n = notes[i], layer = useLayer(!!n, onClose);
  const go = React.useCallback((d: number) => { setDir(d); setI((x) => Math.max(0, Math.min(notes.length - 1, x + d))); }, [notes.length]);
  React.useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLTextAreaElement) { if (e.key === "Escape") { e.preventDefault(); e.target.blur(); } return; } // the keys belong to the answer being written
      if (e.key === "ArrowRight") go(1); else if (e.key === "ArrowLeft") go(-1); else if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [go, onClose]);
  if (!n) return null;
  const c = KIND[n.kind];
  let ctx: React.ReactNode = null;
  if (n.ref) {
    const p = paragraphSpans(text).find((x) => x.start <= n.ref!.start && n.ref!.start < x.end) || { start: 0, end: text.length };
    const from = Math.max(p.start, n.ref.start - 420), to = Math.min(p.end, n.ref.end + 420);
    ctx = (<>
      {from > p.start ? "… " : ""}{text.slice(from, n.ref.start)}
      <mark className="rounded px-0.5 text-paper" style={{ background: c.color }}>{text.slice(n.ref.start, n.ref.end)}</mark>
      {text.slice(n.ref.end, to)}{to < p.end ? " …" : ""}
    </>);
  }
  return createPortal(
    <motion.div ref={layer} tabIndex={-1} className="fixed inset-0 z-50 flex flex-col bg-paper outline-none" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} role="dialog" aria-modal="true" aria-label="Walk through review notes">
      <div className="h-1 bg-paper-2"><motion.div className="h-full bg-hi" animate={{ width: `${((i + 1) / notes.length) * 100}%` }} transition={{ type: "spring", stiffness: 200, damping: 30 }} /></div>
      <div className="flex items-center justify-between px-5 py-4 md:px-10">
        <p className="text-base text-ink-2"><span className="font-bold tabular-nums text-ink">{i + 1}</span> of {notes.length}<span className="ml-3 hidden text-ink-3 sm:inline">Use ← and → to move, Esc to close</span></p>
        <button onClick={onClose} className="focus-ring rounded-full p-2 text-ink-2 transition hover:bg-paper-2 hover:text-ink" aria-label="Close walkthrough"><X size={25} /></button>
      </div>
      <div ref={box} tabIndex={0} aria-live="polite" className="focus-ring flex flex-1 justify-center overflow-y-auto px-5 pb-6 md:px-10">
        <AnimatePresence mode="wait" custom={dir} onExitComplete={() => box.current?.scrollTo(0, 0)}>
          <motion.div key={n.id} initial={{ opacity: 0, x: dir * 60 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: dir * -60 }} transition={{ duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }}
            className="my-auto grid w-full max-w-6xl gap-8 lg:grid-cols-[1.15fr_1fr]">{/* my-auto: in the middle, but a long note starts at the top */}
            <div className="rounded-3xl border border-rule/70 bg-card/70 p-7 md:p-9">
              <p className="mb-4 text-sm font-bold text-ink-3">{n.para ? `Paragraph ${n.para}` : "Whole essay"}</p>
              <p className="whitespace-pre-wrap font-serif text-lg leading-[2] text-ink-2">{ctx || <span className="italic text-ink-3">This point is about the essay as a whole rather than one passage.</span>}</p>
            </div>
            <div className="flex flex-col justify-center">
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <span className="rounded-full px-3 py-1 text-sm font-bold text-paper" style={{ background: c.color }}>{labelOf(n)}</span>
                {(n.kind === "issue" || n.kind === "line") && <PriorityBadge p={n.priority} />}
                {n.subjective && <Badge>Matter of taste</Badge>}
        {n.confidence === "medium" && <span title="MARGIN is less sure about this note: check it against your own reading before acting on it."><Badge tone="ochre">Tentative</Badge></span>}
        {n.rule && <span title="Found by a fixed spelling and punctuation rule, not the AI model."><Badge tone="sky">Rule check</Badge></span>}
              </div>
              {n.kind === "fix" ? <Diff a={n.quote} b={n.suggestion || ""} className="font-serif text-2xl leading-relaxed" /> :
                <p className="font-display text-2xl font-semibold leading-snug tracking-[-.01em] text-ink md:text-[1.7rem]">{n.title}</p>}
              {n.kind === "fix" && n.title && <p className="mt-3 text-ink-2">{n.title}</p>}
              {n.kind === "issue" && n.fix && (
                <div className="mt-6 rounded-2xl bg-paper-2/70 p-5">
                  <p className="mb-1.5 text-sm font-bold text-sage">What to do</p>
                  <p className="text-lg leading-relaxed text-ink">{n.fix}</p>
                </div>
              )}
              {n.question && <Question n={n} />}
      {n.kind === "line" && n.suggestion && (
                <div className="mt-6 rounded-2xl bg-paper-2/70 p-5">
                  <p className="mb-2 text-sm font-semibold text-ink-3">Suggested revision</p>
                  <Diff a={n.quote} b={n.suggestion} className="font-serif text-lg leading-relaxed" />
                  {n.benefit && <p className="mt-3 text-base"><span className="font-semibold text-sage">Gains: </span><span className="text-ink-2">{n.benefit}</span></p>}
                  {n.drawback && <p className="mt-1 text-base"><span className="font-semibold text-margin">Costs: </span><span className="text-ink-2">{n.drawback}</span></p>}
                </div>
              )}
              {n.sug && n.suggestion && (
                <div className="mt-6 flex flex-wrap gap-2">
                  {n.sug.status === "pending" && <><Button disabled={busy} onClick={() => onAct(n, "accept")}><Wand2 size={20} /> Apply to essay</Button>
                    <Button variant="outline" disabled={busy} onClick={() => { onAct(n, "reject"); go(1); }}>Dismiss and continue</Button></>}
                  {(n.sug.status === "accepted" || n.sug.status === "edited") && <Badge tone="green" className="px-3 py-1.5 text-base"><Check size={19} /> Applied to your essay</Badge>}
                  {n.sug.status === "rejected" && <Badge className="px-3 py-1.5 text-base">Dismissed</Badge>}
                  {n.sug.status === "stale" && <Badge tone="ochre" className="px-3 py-1.5 text-base">The passage has changed since this review</Badge>}
                </div>
              )}
            </div>
          </motion.div>
        </AnimatePresence>
      </div>
      <div className="flex items-center justify-between gap-3 border-t border-rule/60 px-5 py-4 md:px-10">
        <Button variant="outline" onClick={() => go(-1)} disabled={i === 0}><ArrowLeft size={20} /> Previous</Button>
        <div className="hidden flex-wrap justify-center md:flex">{notes.map((x, j) => (
          <button key={x.id} onClick={() => { setDir(j > i ? 1 : -1); setI(j); }} aria-label={`Note ${j + 1}`} aria-current={j === i || undefined}
            className={cn("focus-ring group flex h-6 items-center rounded-sm px-0.5 transition-all", j === i ? "w-10" : "w-6")}>
            <span className={cn("h-1.5 w-full rounded-sm transition-opacity", j !== i && "opacity-40 group-hover:opacity-100")} style={{ background: KIND[x.kind].color }} /></button>))}</div>
        {i < notes.length - 1 ? <Button onClick={() => go(1)}>Next <ArrowRight size={20} /></Button> : <Button onClick={onClose}><Check size={20} /> Finish</Button>}
      </div>
    </motion.div>, document.body);
}

/* ---------- page ---------- */
/** How far a review can be trusted: whether its quotes are real, and what MARGIN threw out of it before anybody saw it. */
function Checked({ v, by, ms }: { v: any; by: string; ms?: number }) {
  const all = v.quotes_checked ?? 0, real = v.quotes_verified ?? 0, open = React.useState(false);
  const out = ([[v.items_dropped, "a note without a real quote", "notes without a real quote"], [v.misquotes_dropped, "a note that misquoted you", "notes that misquoted you"], [v.generic_dropped, "a comment that would fit any essay", "comments that would fit any essay"],
    [v.suggestions_withheld, "a rewrite that added what you didn’t write", "rewrites that added what you didn’t write"], [v.corrections_rejected, "a “correction” that changed more than a mistake", "“corrections” that changed more than a mistake"],
    [v.examples_withheld, "a made-up example", "made-up examples"], [v.questions_dropped, "a question that assumed something about you", "questions that assumed something about you"], [v.questions_repeated, "a question that was asked already", "questions that were asked already"], [v.answered_already, "a question that your essay already answers", "questions that your essay already answers"]] as [number | undefined, string, string][]).filter(([n]) => n);
  return (
    <div className="mt-6 max-w-2xl text-sm leading-relaxed text-ink-3">
      <p>{all > 0 && <>{real === all ? `MARGIN looked for ${all === 1 ? "its quote" : `all ${all} quotes`} in your essay, and ${all === 1 ? "it is" : "every one is"} there. ` : `MARGIN looked for its ${all} quotes in your essay. ${real ? `${real} ${real === 1 ? "is" : "are"} there, and the rest was thrown out.` : "None of them is there, so all were thrown out."} `}</>}
        Written by {by.split("/").pop()}{ms ? ` in ${Math.round(ms / 1000)} seconds` : ""}, for the draft you had when it started.</p>
      {out.length > 0 && <><button type="button" aria-expanded={open[0]} onClick={() => open[1](!open[0])} className="focus-ring min-h-11 rounded font-semibold text-ink-2 underline decoration-rule underline-offset-4 hover:text-ink print:hidden">{open[0] ? "Hide what it threw out" : "What it threw out before you saw it"}</button>
        <AnimatePresence initial={false}>{open[0] && <motion.ul initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.3, ease: [0.2, 0.8, 0.2, 1] }} className="overflow-hidden">{out.map(([n, one, many]) => <li key={one} className="py-0.5">{n === 1 ? one[0].toUpperCase() + one.slice(1) : `${n} ${many}`}</li>)}</motion.ul>}</AnimatePresence></>}
    </div>);
}

function Sources({ all, linked }: { all: any[]; linked: boolean }) {
  const { some, more } = useSome<any>(all, 6), row = "block rounded-xl border border-rule/70 bg-card/80 px-4 py-3.5 text-base leading-snug";
  return <><ul className="space-y-2.5">{some.map((s) => {
    const pages = s.page_start && (s.page_end && s.page_end !== s.page_start ? `pages ${s.page_start} to ${s.page_end}` : `page ${s.page_start}`);
    const what = <><span className="block text-lg font-semibold leading-snug">{s.kind === "principle" ? s.name : s.title}</span><span className="mt-0.5 block text-ink-3">{s.kind === "principle" ? s.source_label : [s.author, s.section, pages].filter(Boolean).join(", ")}</span>{s.excerpt && <span className="mt-1 line-clamp-2 text-ink-3">{s.excerpt}</span>}</>;
    return <li key={s.id}>{linked && s.kind === "principle" && s.card_id ? <Link href={`/library/principles/${s.card_id}`} className={cn(row, "lift focus-ring")}>{what}</Link> : <div className={row}>{what}</div>}</li>; })}</ul><div className="print:hidden">{more}</div></>;
}

const SECTIONS = [["issues", "Issues"], ["lines", "Line notes"], ["fixes", "Fixes"], ["plan", "Revision plan"], ["strengths", "Strengths"], ["scores", "Scores"], ["analysis", "Analysis"], ["prompt", "Prompt"], ["sources", "Sources"]] as const;

/* ---------- live view: verified notes arrive while the rest is still being written ---------- */
type GlanceData = { paragraphs: { first: string; sentences: number; thinking: number; words: number }[]; sentences: number; thinking: number; you: number; others: number };

/** Measured the moment a review starts, without the model: the essay as a skimming reader meets it. */
function Glance({ g }: { g: GlanceData }) {
  const ps = g.paragraphs;
  const at = ps.flatMap((p, i) => (p.thinking ? [i] : []));
  const where = !at.length ? "" : at.length === 1 ? (at[0] === ps.length - 1 && ps.length > 1 ? ", all in the last paragraph" : `, all in paragraph ${at[0] + 1}`) : ` across ${at.length} of ${ps.length} paragraphs`;
  return (
    <div className="rounded-3xl border border-rule/70 bg-card/60 p-5 md:p-6">
      <h2 className="font-display text-xl font-bold tracking-[-.01em]">If someone only skims</h2>
      <p className="mt-1 text-base text-ink-3">The first sentence of each paragraph. Do these lines alone tell your story?</p>
      <ol className="mt-4 space-y-3.5">
        {ps.map((p, i) => (
          <motion.li key={i} initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.12 + i * 0.09, type: "spring", stiffness: 260, damping: 28 }}>
            <p className="font-serif text-lg leading-relaxed text-ink">{p.first}</p>
            <div className="mt-1.5 flex gap-[3px]" role="img" aria-label={`Paragraph ${i + 1}: ${p.thinking} of ${p.sentences} sentences show your thinking`}>
              {Array.from({ length: Math.min(p.sentences, 24) }, (_, k) => (
                <motion.span key={k} className={cn("h-1.5 max-w-8 flex-1 rounded-sm", k < p.thinking ? "bg-hi" : "bg-rule")} initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} style={{ originX: 0 }} transition={{ delay: 0.25 + i * 0.09 + k * 0.03 }} />))}
            </div>
          </motion.li>))}
      </ol>
      <p className="mt-5 text-base leading-relaxed text-ink-2">
        <span className="font-semibold text-hi">Your own thinking</span> shows in {g.thinking} of {g.sentences} sentences{where}. {g.others > g.you ? "More sentences follow someone else than follow you. " : ""}
        <span className="text-ink-3">This is a quick count of phrases like “I wondered” or “I used to,” so trust your own reading over it.</span></p>
    </div>);
}

export function LiveReview({ r }: { r: any }) {
  const [active, setActive] = React.useState<string | null>(null);
  // Keyed by passage, because the order of notes can change as more arrive.
  const notes = React.useMemo(() => buildNotes(r).map((n) => ({ ...n, id: `${n.kind}-${n.ref?.start ?? n.title}-${n.ref?.end ?? ""}` })), [r]);
  const order = React.useRef<string[]>([]);
  for (const n of notes) if (!order.current.includes(n.id)) order.current.push(n.id);
  const newest = [...notes].sort((a, b) => order.current.indexOf(b.id) - order.current.indexOf(a.id));
  const lastIssue = notes.filter((n) => n.kind === "issue").sort((a, b) => order.current.indexOf(b.id) - order.current.indexOf(a.id))[0]?.id;
  const pct = +(/roughly (\d+)%/.exec(r.progress || "")?.[1] ?? 2);
  const left = /(under a minute left|about \d+ min left)/.exec(r.progress || "")?.[1];
  const show = (id: string, where: "span" | "item") => { setActive(id); document.getElementById(`${where}-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); };
  const { spot, place } = useSpot(notes, (id) => show(id, "span"));
  return (
    <AppShell wide>
      <div className="mx-auto max-w-[1440px]">
        <Back href={`/essays/${r.essay_id}`} phone>Back to the essay</Back>
        <header className="mb-8 grid items-center gap-6 overflow-hidden rounded-[2rem] border border-rule/70 bg-card/60 p-6 md:p-8 lg:grid-cols-[1fr_260px]">
          <div>
            <p className="text-base font-medium text-ink-3">{r.mode_label}</p>
            <h1 className="mt-1 font-display text-4xl font-bold tracking-[-.02em]">Reading your essay…</h1>
            <p className="mt-3 text-lg text-ink-2" aria-live="polite">{notes.length ? <><AnimatedNumber value={notes.length} /> {notes.length === 1 ? "note" : "notes"} so far. You can start reading them now; the summary comes last.</> : "The first notes are on their way."}</p>
            <div className="mt-5 flex max-w-xl items-center gap-4">
              <div className="h-2 flex-1 overflow-hidden rounded-full bg-paper-2" role="progressbar" aria-label="Review progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
                <motion.div className="h-full rounded-full bg-hi" initial={false} animate={{ width: `${pct}%` }} transition={{ duration: 1.1, ease: "easeOut" }} />
              </div>
              <span className="whitespace-nowrap text-sm tabular-nums text-ink-3">{left || `${pct}%`}</span>
            </div>
          </div>
          <div className="hidden h-[170px] lg:block" aria-hidden><ReadingScene /></div>
        </header>
        <div className="grid gap-8 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
          <section className="lg:sticky lg:top-[88px] lg:max-h-[calc(100vh-6.5rem)] lg:overflow-y-auto lg:pr-2" aria-label="Your essay, being read">
            <div className="rounded-3xl border border-rule/70 bg-card/70 p-5 md:p-8">
              <AnnotatedEssay text={r.reviewed_text} notes={notes} active={active} onPick={(id) => show(id, "item")} hidden={new Set()} focus={spot || r.result.focus} />
            </div>
          </section>
          <section className="min-w-0 space-y-3" aria-label="Notes so far">
            <AnimatePresence initial={false}>
              {newest.map((n) => (
                <motion.div key={n.id} layout initial={{ opacity: 0, y: -24, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 320, damping: 30 }}>
                  <NoteCard n={n} active={active === n.id} onLocate={() => show(n.id, "span")} onAct={() => {}} busy writing={n.id === lastIssue} />
                </motion.div>))}
            </AnimatePresence>
            {!notes.length && <div className="skeleton h-28 rounded-2xl" />}
            <motion.div layout><Since r={r} live onPlace={place} /></motion.div>
            {r.glance?.paragraphs.length > 1 && <motion.div layout><Glance g={r.glance} /></motion.div>}
          </section>
        </div>
      </div>
    </AppShell>);
}

/** `decide`: what applying or dismissing a suggestion does, and `reload` what comes after it. `example`: anyone may read this one, nothing can be sent from it;
 *  the text says what it is. */
export function Report({ r, decide, reload = () => {}, example }: { r: any; decide: (suggestion: any, action: "accept" | "reject" | "reset") => Promise<unknown> | void; reload?: () => unknown; example?: string }) {
  const Head = example ? "h2" : "h1"; // the examples have a heading of their own
  const [active, setActive] = React.useState<string | null>(null);
  const [hidden, setHidden] = React.useState<Set<Kind>>(new Set());
  const [hot, setHot] = React.useState<Kind | null>(null);
  const [prio, setPrio] = React.useState<string>("all");
  const [walk, setWalk] = React.useState<number | null>(null);
  const [section, setSection] = React.useState<string>("issues");
  const [busy, setBusy] = React.useState(false);
  const [toast, setToast] = React.useState<{ msg: string; bad?: boolean } | null>(null);
  const [plan, setPlan] = React.useState<Record<number, boolean>>({});
  const [openDim, setOpenDim] = React.useState<number | null>(0);
  const [rating, setRating] = React.useState(0);
  const [comment, setComment] = React.useState("");
  const [sent, setSent] = React.useState(false);

  React.useEffect(() => { try { setPlan(JSON.parse(localStorage.getItem(`margin-plan-${r.id}`) || "{}")); } catch {} }, [r.id]);
  React.useEffect(() => { if (toast) { const t = setTimeout(() => setToast(null), 3200); return () => clearTimeout(t); } }, [toast]);
  const pressed = React.useRef(0); // when a tab was: until the page has arrived there, the ones it passes don't light up
  React.useEffect(() => {
    let asked = 0;
    const look = () => {
      asked = 0;
      if (Date.now() - pressed.current < 1200) return;
      const line = 15 * parseFloat(getComputedStyle(document.documentElement).fontSize), all = [...document.querySelectorAll("[id^=sec-]")]; // just below where a section stops
      const at = all.filter((el) => el.getBoundingClientRect().top <= line).pop() || all[0];
      if (at) setSection(at.id.slice(4));
    };
    const soon = () => { asked ||= requestAnimationFrame(look); };
    look(); window.addEventListener("scroll", soon, { passive: true }); window.addEventListener("resize", soon);
    return () => { cancelAnimationFrame(asked); window.removeEventListener("scroll", soon); window.removeEventListener("resize", soon); };
  }, []);

  const tabs = React.useRef<HTMLElement>(null);
  React.useEffect(() => { // the lit tab stays in sight in a bar that is wider than the phone
    const bar = tabs.current, lit = bar?.querySelector<HTMLElement>("[aria-current]");
    if (bar && lit) bar.scrollTo({ left: lit.offsetLeft - (bar.clientWidth - lit.offsetWidth) / 2, behavior: "smooth" });
  }, [section]);

  const notes = React.useMemo(() => buildNotes(r), [r]);
  const { spot, place } = useSpot(notes, (nid) => { setActive(nid); document.getElementById(`span-${nid}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); });
  const pageMarks = React.useMemo(() => notes.filter((n) => n.ref).map((n) => ({ id: n.id, start: n.ref!.start, end: n.ref!.end, color: KIND[n.kind].color })), [notes]);

  const res = r.result;
  const rd = READINESS[res.readiness.level] || READINESS.needs_revision;
  const v = r.validation || {};
  const sourceById: Record<string, any> = Object.fromEntries((r.sources || []).map((s: any) => [s.id, s]));
  const byKind = (k: Kind) => notes.filter((n) => n.kind === k);
  const issues = byKind("issue").filter((n) => prio === "all" || n.priority === prio);
  const lines = byKind("line").filter((n) => prio === "all" || n.priority === prio);
  const walkOrder = [...byKind("issue"), ...byKind("line"), ...byKind("fix")].sort((a, b) => (PORDER[a.priority] - PORDER[b.priority]) || ((a.ref?.start ?? 1e9) - (b.ref?.start ?? 1e9))).concat(byKind("strength"));
  const planDone = res.recommendations.filter((_: any, i: number) => plan[i]).length;
  const counts = { issue: byKind("issue").length, line: byKind("line").length, fix: byKind("fix").length, strength: byKind("strength").length };
  const prios = ["critical", "important", "optional"].filter((p) => notes.some((n) => (n.kind === "issue" || n.kind === "line") && n.priority === p)); // only what there is to choose from
  const analysed = res.scores?.length && res.analyses.every((a: any) => a.score) ? 0 : res.analyses.length; // what the scores say already isn't said again
  const sectionCount: Record<string, number> = { issues: counts.issue, lines: counts.line, fixes: counts.fix, plan: res.recommendations.length, strengths: counts.strength,
    scores: res.scores?.length || 0, analysis: analysed, prompt: res.prompt_analysis ? 1 : 0, sources: r.sources?.length || 0 };
  const SEC_OF: Record<Kind, string> = { issue: "issues", line: "lines", fix: "fixes", strength: "strengths" };

  const scrollTo = (sec: string) => { pressed.current = Date.now(); setSection(sec); document.getElementById(`sec-${sec}`)?.scrollIntoView({ behavior: "smooth", block: "start" }); };
  const pick = (nid: string) => { setActive(nid); document.getElementById(`item-${nid}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); };
  const locate = (nid: string) => { setActive(nid); document.getElementById(`span-${nid}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); };
  const act = async (n: Note, action: "accept" | "reject" | "reset") => {
    if (!n.sug) return;
    setBusy(true);
    try {
      await decide(n.sug, action);
      setToast({ msg: action === "accept" ? (example ? "Applied. In a review of your own, your essay changes with it." : "Applied to your essay. The previous version is saved in history.") : action === "reject" ? "Dismissed." : "Restored." });
      await reload();
    } catch (e: any) { setToast({ msg: e.message, bad: true }); } finally { setBusy(false); }
  };
  const togglePlan = (i: number) => { const p = { ...plan, [i]: !plan[i] }; setPlan(p); localStorage.setItem(`margin-plan-${r.id}`, JSON.stringify(p)); };
  const card = (n: Note) => <NoteCard key={n.id} n={n} active={active === n.id} onLocate={() => locate(n.id)} onAct={act} busy={busy} />;

  return (
    <Finished.Provider value={example ? "example" : { rid: r.id, looks: res.second_looks || {}, onUse: () => { reload(); } }}>
      <div className="mx-auto max-w-[1440px]">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 print:hidden">
          {example ? <p className="text-base text-ink-3">{example}</p>
            : <Back href={`/essays/${r.essay_id}`} phone>Back to the essay</Back>}
          <div className="flex gap-2">
            {walkOrder.length > 0 && <Button size="sm" onClick={() => setWalk(0)}><Play size={18} /> Walk through notes</Button>}
            {!example && <Button size="sm" variant="outline" onClick={() => window.print()}><Printer size={19} /> Print</Button>}
          </div>
        </div>

        <header className="relative mb-10 grid items-center gap-6 overflow-hidden rounded-[2rem] border border-rule/70 bg-card/60 p-6 md:p-10 lg:grid-cols-[1fr_340px]">
          <div className="relative z-10">
            <div className="flex flex-wrap items-center gap-3">
              <Head className="text-base font-medium tracking-normal text-ink-3">{r.mode_label}{r.essay_title && <> of <span className="text-ink-2">{r.essay_title}</span></>}</Head>
              <motion.span initial={{ scale: 0.6, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ type: "spring", delay: 0.3 }} className={cn("rounded-full px-3 py-1 text-base font-bold", rd.tone)}>{rd.label}</motion.span>
            </div>
            <motion.p initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, delay: 0.1 }}
              className="mt-5 max-w-3xl font-serif text-[1.15rem] leading-[1.6] text-ink sm:text-[1.4rem] md:text-[1.65rem]">{res.verdict}</motion.p>
            <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }} className="mt-4 max-w-3xl text-lg leading-relaxed text-ink-2">
              <span className="font-semibold text-ink">Before you submit: </span>{res.readiness.explanation}</motion.p>
            {v.missing?.length > 0 && <p role="status" className="mt-4 max-w-3xl rounded-xl border border-ochre/40 bg-paper-2/60 px-4 py-3 text-base leading-relaxed text-ink-2">
              <span className="font-semibold text-ink">One part is missing: </span>{v.missing.join("; ")}. The AI didn&apos;t finish it, and the rest was checked as usual. Run the review again if you want this part too.</p>}
            {res.remembered?.length > 0 && (
              <div className="mt-7 max-w-3xl">
                <p className="text-base font-semibold text-ink">What a reader will remember about you</p>
                <ul className="mt-2.5 flex flex-wrap gap-2.5">
                  {res.remembered.map((t: string, i: number) => (
                    <motion.li key={t} initial={{ opacity: 0, y: 12, rotate: -1.5 }} animate={{ opacity: 1, y: 0, rotate: 0 }} transition={{ delay: 0.5 + i * 0.15, type: "spring", stiffness: 240, damping: 18 }}
                      className="rounded-xl bg-hi px-3.5 py-2 text-lg font-semibold leading-snug text-paper">{t}</motion.li>))}
                </ul>
                <p className="mt-2 text-sm text-ink-3">Is that what you want to be remembered for? If not, that is your next revision.</p>
              </div>)}
            <div className="stagger mt-8 grid grid-cols-2 gap-3 sm:grid-cols-4">
              {(["issue", "line", "fix", "strength"] as Kind[]).map((k) => {
                const inside = <><p className={cn("font-display text-3xl font-extrabold", !counts[k] && "text-ink-3")} style={{ color: counts[k] ? KIND[k].color : undefined }}><AnimatedNumber value={counts[k]} /></p>
                  <p className="mt-0.5 text-base text-ink-2">{counts[k] === 1 ? KIND[k].label : KIND[k].plural}</p></>;
                // nothing to go to: not a button
                return !counts[k] ? <div key={k} className="rounded-2xl border border-rule/50 px-4 py-3">{inside}</div> : (
                  <motion.button key={k} whileHover={{ y: -4, scale: 1.02 }} whileTap={{ scale: 0.96 }} onClick={() => scrollTo(SEC_OF[k])}
                    onMouseEnter={() => setHot(k)} onMouseLeave={() => setHot(null)}
                    className="group rounded-2xl border bg-paper/50 px-4 py-3 text-left transition-colors"
                    style={{ borderColor: hot === k ? KIND[k].color : "rgb(44 54 114 / .7)" }}>{inside}</motion.button>); })}
            </div>
            <Checked v={v} by={r.model} ms={r.duration_ms} />
          </div>
          <div className="print:hidden">
            <div className="h-[300px] lg:h-[400px]" role="img" aria-label={`Your essay as a page. ${counts.strength} strengths, ${counts.issue + counts.line + counts.fix} notes to work on.`}>
              <MarkedPage text={r.reviewed_text || ""} marks={pageMarks} onPick={pick} />
            </div>
            {pageMarks.length > 0 && <p className="mt-1 text-center text-sm text-ink-3">Your essay, marked where the notes are. Choose a stroke to open its note.</p>}
          </div>
        </header>

        {!example && <Since r={r} marks={notes} onNote={pick} onPlace={place} className="mb-10" />}

        <div className="grid gap-8 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
          <section tabIndex={0} className="focus-ring rounded-3xl lg:sticky lg:top-[88px] lg:max-h-[calc(100vh-6.5rem)] lg:overflow-y-auto lg:pr-2" aria-label="Your essay with annotations">
            <div className="rounded-3xl border border-rule/70 bg-card/70 p-5 md:p-8">
              <div className="mb-6 flex flex-wrap items-center gap-2 print:hidden">
                {counts.issue + counts.line + counts.fix + counts.strength > 0 && <span className="mr-1 text-sm font-semibold text-ink-3">Show</span>}
                {(["issue", "line", "fix", "strength"] as Kind[]).filter((k) => counts[k]).map((k) => {
                  const off = hidden.has(k);
                  return (
                    <motion.button key={k} whileHover={{ y: -2 }} whileTap={{ scale: 0.92 }} onClick={() => { const h = new Set(hidden); if (off) h.delete(k); else h.add(k); setHidden(h); }} aria-pressed={!off}
                      title={off ? `Show ${KIND[k].plural.toLowerCase()}` : `Hide ${KIND[k].plural.toLowerCase()}`}
                      className={cn("group inline-flex items-center min-h-11 gap-2 rounded-full border px-4 text-sm font-bold transition-colors", off ? "border-rule text-ink-3" : "text-ink")}
                      style={{ borderColor: off ? undefined : KIND[k].color + "aa", background: off ? undefined : KIND[k].soft }}>
                      {KIND[k].plural}
                      <span className="rounded-full px-1.5 tabular-nums" style={{ background: off ? undefined : KIND[k].color, color: off ? undefined : "#0e1433" }}>{counts[k]}</span>
                    </motion.button>);
                })}
              </div>
              <AnnotatedEssay text={r.reviewed_text} notes={notes} active={active} onPick={pick} hidden={hidden} spotlight={hot} focus={spot} />
            </div>
          </section>

          <section className="min-w-0">
            <nav ref={tabs} className="sticky top-[var(--bar,84px)] z-20 mb-6 transition-[top] duration-300 flex gap-1 overflow-x-auto rounded-2xl border border-rule/70 bg-card/98 p-1.5 print:hidden" aria-label="Report sections">
              {SECTIONS.filter(([k]) => sectionCount[k] > 0).map(([k, l]) => (
                <button key={k} onClick={() => scrollTo(k)} aria-current={section === k || undefined}
                  className={cn("focus-ring relative min-h-11 whitespace-nowrap rounded-xl px-3.5 text-base font-semibold transition-colors", section === k ? "text-paper" : "text-ink-2 hover:text-ink")}>
                  {section === k && <motion.span layoutId="sec-pill" className="absolute inset-0 rounded-xl" style={{ background: SEC_COLOR[k] }} transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
                  <span className="relative">{l}</span>
                </button>))}
            </nav>

            {prios.length > 1 && (
              <div className="mb-6 flex flex-wrap items-center gap-2 print:hidden">
                <span className="text-sm font-semibold text-ink-3">Priority</span>
                {["all", ...prios].map((p) => (
                  <motion.button key={p} whileTap={{ scale: 0.92 }} aria-pressed={prio === p} onClick={() => setPrio(p)} className={cn("group relative min-h-10 rounded-full px-4 text-sm font-semibold capitalize transition", prio === p ? "text-paper" : "bg-paper-2/60 text-ink-2 hover:text-ink")}>
                    {prio === p && <motion.span layoutId="prio-pill" className="absolute inset-0 rounded-full bg-ink" />}
                    <span className="relative flex items-center gap-1.5">{p}</span>
                  </motion.button>))}
              </div>)}

            <div className="space-y-14">
              {counts.issue > 0 && <Section id="issues" title="Issues to fix" sub="Ordered by how much each one holds the essay back.">
                {issues.length ? issues.map(card) : <p className="text-base text-ink-3">No issues at this priority.</p>}
              </Section>}
              {counts.line > 0 && <Section id="lines" title="Line notes" sub="Sentence-level comments. Apply a suggestion, rewrite it in your own words, or dismiss it. Nothing changes until you choose.">
                {lines.length ? lines.map(card) : <p className="text-base text-ink-3">No line notes at this priority.</p>}
              </Section>}
              {counts.fix > 0 && <Section id="fixes" title="Fixes" sub="Objective errors in grammar, spelling or punctuation.">{byKind("fix").map(card)}</Section>}
              {res.recommendations.length > 0 && <Section id="plan" title="Revision plan" sub="Work through these in order. Ticks are saved on this device.">
                <div className="mb-2 flex items-center gap-3"><FillBar value={planDone} max={res.recommendations.length} className="flex-1" color="bg-sage" /><span className="text-sm tabular-nums text-ink-2">{planDone} of {res.recommendations.length} done</span></div>
                <ol className="space-y-3">{res.recommendations.map((rec: any, i: number) => (
                  <motion.li key={i} layout className={cn("flex gap-4 rounded-2xl border border-rule/70 bg-card/80 p-4 transition-opacity", plan[i] && "opacity-60")}>
                    <button onClick={() => togglePlan(i)} aria-label={plan[i] ? "Mark step as not done" : "Mark step as done"} aria-pressed={!!plan[i]}
                      className={cn("focus-ring relative mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border-2 transition-all before:absolute before:-inset-1.5", plan[i] ? "scale-110 border-sage bg-sage text-paper" : "border-rule text-transparent hover:border-sage")}>
                      <Check size={24} strokeWidth={3} />
                    </button>
                    <div className="text-base">
                      <div className="mb-1.5 flex items-center gap-2"><span className="font-display text-base font-bold text-ink-3">Step {i + 1}</span><PriorityBadge p={rec.priority} />
                        {rec.quote_ref && (() => { const w = notes.find((n) => n.kind === "issue" && n.ref?.start === rec.quote_ref.start); return w ? <button onClick={() => locate(w.id)} title="Show in essay" className="focus-ring inline-flex min-h-9 items-center rounded-full bg-paper-2 px-3.5 text-sm font-bold text-ink-2 transition hover:-translate-y-0.5 hover:bg-hi hover:text-paper">P{w.para}</button> : null; })()}</div>
                      <p className={cn("text-lg font-medium leading-relaxed text-ink", plan[i] && "line-through decoration-sage/70")}>{rec.action}</p>
                      {rec.rationale && <p className="mt-1 leading-relaxed text-ink-2">{rec.rationale}</p>}
                      {rec.source_ids?.length > 0 && <p className="mt-2 text-sm text-ink-3"><BookMarked size={15} className="mr-1 inline" />Informed by {rec.source_ids.map((sid: string) => { const s = sourceById[sid]; return s ? (s.kind === "principle" ? s.name : `${s.title}${s.section ? `, ${s.section}` : ""}${s.page_start ? `, p. ${s.page_start}` : ""}`) : sid; }).join("; ")}</p>}
                    </div>
                  </motion.li>))}</ol>
              </Section>}
              {counts.strength > 0 && <Section id="strengths" title="What’s working" sub="Keep these as you revise.">{byKind("strength").map(card)}</Section>}
              {r.glance?.paragraphs.length > 1 && <Glance g={r.glance} />}
              {res.scores?.length > 0 && <Section id="scores" title="Diagnostic scores" sub="A rough 1–5 diagnostic from an AI model, not a grade or a measurement. Scores don't predict admission and can't be compared across essays; read the reasons, not the numbers.">
                {res.scores.map((s: any, i: number) => { const q = res.analyses.find((a: any) => a.dimension === s.dimension)?.quote; return (
                  <div key={i} className="rounded-2xl border border-rule/70 bg-card/80 p-4">
                    <div className="flex items-center justify-between gap-3"><span className="font-semibold">{DIM_LABEL(s.dimension)}</span><span className="font-display text-xl font-extrabold tabular-nums text-ink">{s.score}<span className="text-base text-ink-3"> / 5</span></span></div>
                    <FillBar value={s.score} max={5} className="mt-2" delay={i * 0.08} color={s.score >= 4 ? "bg-sage" : s.score >= 3 ? "bg-hi" : "bg-margin"} />
                    {s.confidence === "low"
                      ? <p className="mt-2.5 text-base leading-relaxed text-ink-3">MARGIN couldn&rsquo;t verify its explanation for this score{s.confidence_reasons?.length ? ` (${s.confidence_reasons.join("; ")})` : ""}, so it isn&rsquo;t shown. Treat this number as unexplained.</p>
                      : <p className="mt-2.5 text-base leading-relaxed text-ink-2">{s.confidence === "medium" && <span className="mr-1.5 align-middle" title="MARGIN is less sure about this explanation: check it against your own reading."><Badge tone="ochre">Tentative</Badge></span>}{s.rationale}</p>}
                    {s.confidence !== "low" && q && <p className="mt-2.5 rounded-xl border-l-2 border-hi bg-paper/50 px-3.5 py-2 font-serif text-base italic text-ink-2">&ldquo;{q}&rdquo;</p>}
                  </div>); })}
              </Section>}
              {analysed > 0 && <Section id="analysis" title="Analysis by dimension">
                {res.analyses.map((a: any, i: number) => (
                  <div key={i} className="overflow-hidden rounded-2xl border border-rule/70 bg-card/80">
                    <button onClick={() => setOpenDim(openDim === i ? null : i)} className="flex w-full items-center justify-between px-5 py-3.5 text-left font-semibold" aria-expanded={openDim === i}>
                      {DIM_LABEL(a.dimension)}<motion.span animate={{ rotate: openDim === i ? 180 : 0 }}><ChevronDown size={22} /></motion.span>
                    </button>
                    <AnimatePresence initial={false}>{openDim === i && (
                      <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.3 }}>
                        <div className="px-5 pb-5 text-lg leading-relaxed text-ink-2">{a.confidence === "low"
                          ? <p className="text-ink-3">MARGIN couldn&rsquo;t verify this assessment{a.confidence_reasons?.length ? ` (${a.confidence_reasons.join("; ")})` : ""}, so it isn&rsquo;t shown.</p>
                          : <p>{a.confidence === "medium" && <span className="mr-1.5 align-middle"><Badge tone="ochre">Tentative</Badge></span>}{a.assessment}</p>}
                          {a.confidence !== "low" && a.quote && <p className="mt-3 rounded-xl border-l-2 border-hi bg-paper/50 px-3.5 py-2 font-serif italic">&ldquo;{a.quote}&rdquo;</p>}</div>
                      </motion.div>)}</AnimatePresence>
                  </div>))}
              </Section>}
              {res.prompt_analysis && <Section id="prompt" title="Prompt analysis">
                <div className="space-y-4 rounded-2xl border border-rule/70 bg-card/80 p-5 text-base">
                  <p className="text-lg"><span className="font-semibold">The question being asked: </span>{res.prompt_analysis.central_question}</p>
                  <ul className="space-y-3">{res.prompt_analysis.requirements.map((q: any, i: number) => (
                    <li key={i} className="flex gap-3"><Badge tone={q.addressed === "yes" ? "green" : q.addressed === "partly" ? "ochre" : "red"} className="h-fit capitalize">{q.addressed}</Badge>
                      <div><p>{q.requirement}</p>{q.evidence_quote && <p className="mt-1 font-serif italic text-ink-2">&ldquo;{q.evidence_quote}&rdquo;</p>}{q.note && <p className="mt-1 text-sm text-ink-3">{q.note}</p>}</div></li>))}</ul>
                  {res.prompt_analysis.incomplete_answer_would_miss && <p className="text-ink-2"><span className="font-semibold text-ink">An incomplete answer would miss: </span>{res.prompt_analysis.incomplete_answer_would_miss}</p>}
                </div>
              </Section>}
              {res.needs_verification?.length > 0 && (
                <div className="rounded-2xl border border-ochre/40 bg-ochre-soft p-5 text-base">
                  <p className="mb-2 flex items-center gap-2 font-semibold text-ochre"><AlertTriangle size={20} /> Check these against official sources before submitting</p>
                  <ul className="list-disc space-y-1 pl-5 text-ink">{res.needs_verification.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul>
                </div>)}
              {res.uncertain?.length > 0 && (
                <div className="rounded-2xl border border-rule/70 bg-card/60 px-5 py-3 text-base"><Fold title={`Less certain notes (${res.uncertain.length})`} text="MARGIN couldn’t check these against your essay. They’re here only so that nothing is hidden from you.">
                  <ul className="space-y-3 pb-3">{res.uncertain.map((u: any, i: number) => (
                    <li key={i} className="rounded-xl bg-paper/50 p-4"><p className="text-ink-2">{u.text}</p>
                      <p className="mt-1 text-sm text-ink-3">Why it&apos;s here: {u.reasons.join("; ")}</p></li>))}</ul></Fold></div>
              )}
              {r.sources?.length > 0 && <Section id="sources" title="What MARGIN looked up" sub="Pages of the library that were open beside your essay during this review.">
                <Sources all={r.sources} linked={!example} />
              </Section>}
              {!example && <div className="rounded-2xl border border-rule/70 bg-card/80 p-5 print:hidden">
                <p className="font-semibold">Was this review useful?</p>
                {sent ? <motion.p initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="mt-2 flex items-center gap-2 text-base text-sage"><Check size={20} /> Thanks. This helps us evaluate review quality.</motion.p> : (<>
                  <div className="mt-2 -ml-2 flex">{[1, 2, 3, 4, 5].map((n) => <motion.button whileHover={{ scale: 1.2, rotate: -8 }} whileTap={{ scale: 0.9 }} key={n} aria-label={`${n} stars`} aria-pressed={n <= rating} onClick={() => setRating(n)} className="focus-ring rounded-xl p-2"><Star size={32} className={n <= rating ? "fill-hi text-hi" : "text-rule"} /></motion.button>)}</div>
                  <Textarea className="mt-3" rows={2} placeholder="What was wrong, missing, or helpful? (optional)" value={comment} onChange={(e) => setComment(e.target.value)} />
                  <Button size="sm" className="mt-3" disabled={!rating} onClick={async () => { await api(`/reviews/${r.id}/feedback`, { method: "POST", json: { rating, comment } }); setSent(true); }}>Send feedback</Button></>)}
              </div>}
              <p className="text-sm leading-relaxed text-ink-3">This review was produced by an open-weight language model guided by MARGIN&rsquo;s methodology. It can miss things or be wrong, it does not represent any admissions office, and it cannot predict outcomes. Treat it as one careful reader&rsquo;s perspective.</p>
            </div>
          </section>
        </div>
      </div>

      <AnimatePresence>{walk !== null && <Walkthrough notes={walkOrder} text={r.reviewed_text} start={walk} onClose={() => setWalk(null)} onAct={act} busy={busy} />}</AnimatePresence>
      <AnimatePresence>{toast && (
        <motion.div initial={{ y: 40, opacity: 0, x: "-50%" }} animate={{ y: 0, opacity: 1, x: "-50%" }} exit={{ y: 40, opacity: 0, x: "-50%" }} role="status"
          className={cn("fixed left-1/2 z-[60] w-max max-w-[calc(100vw-2rem)] rounded-3xl border px-5 py-2.5 text-center text-base font-medium shadow-2xl", walk !== null ? "bottom-24" : "bottom-6", toast.bad ? "border-margin/50 bg-paper/95 text-margin" : "border-sage/50 bg-paper/95 text-sage")}>
          {toast.msg}</motion.div>)}</AnimatePresence>
    </Finished.Provider>
  );
}

const SEC_COLOR: Record<string, string> = { issues: "#ff6fae", lines: "#ffa34d", fixes: "#7cc4ff", plan: "#ffe14d", strengths: "#5fe8b5", scores: "#ffe14d", analysis: "#b9a6ff", prompt: "#7cc4ff", sources: "#a7b0e0" };
function Section({ id, title, sub, children }: { id: string; title: string; sub?: string; children: React.ReactNode }) {
  return (
    <section id={`sec-${id}`} className="scroll-mt-44 first:scroll-mt-[16.5rem] lg:first:scroll-mt-56">{/* the first one: with the row of filters above it in sight */}
      <h2 className="font-display text-[1.7rem] font-bold tracking-[-.015em]">{title}</h2>
      {sub && <p className="mt-1 text-base text-ink-3">{sub}</p>}
      <div className="mt-5 space-y-3">{children}</div>
    </section>
  );
}
