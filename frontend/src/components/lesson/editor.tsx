"use client";
/** Everything about one lesson, for the owner to change. One part at a time, in fields that look like what they become. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowUp, Eye, EyeOff, ExternalLink, Plus, RotateCcw, Trash2 } from "lucide-react";
import * as React from "react";
import { api, cn, countWords } from "@/lib/api";
import { Groups } from "../browse";
import { Markdown } from "../markdown";
import { notice } from "../notice";
import { Select } from "../pick";
import { sure } from "../questions";
import { Button, ErrorNote, Field, Input, Textarea } from "../ui";
import type { Lesson, Prompt } from "./types";

export type Draft = Pick<Lesson, "slug" | "track" | "title" | "summary" | "body_md" | "examples" | "mistakes" | "exercises" | "quiz" | "reading" | "order" | "published" | "ours" | "changed"> & { practice: Prompt };
const PROMPT: Prompt = { title: "", minutes: 10, ask: "", steps: [], start: "", look: [], job: "", cards: [], words: "" };
export const NEW: Draft = { slug: "", track: "Writing Techniques", title: "", summary: "", body_md: "", examples: [], mistakes: [], exercises: [], quiz: [], reading: [], order: 99, published: false, practice: PROMPT };
export const draftOf = (m: Lesson): Draft => ({ ...m, practice: { ...PROMPT, ...m.practice } });

const said = (t?: string) => !!t?.trim(), grow = "[field-sizing:content] text-lg";
/** Without the rows that were left empty. */
const tidy = (d: Draft) => ({
  ...d, title: d.title.trim(), examples: d.examples.filter((e) => said(e.weak) || said(e.strong)), mistakes: d.mistakes.filter((x) => said(x.what)), exercises: d.exercises.filter(said), reading: d.reading.filter((r) => said(r.title)).map((r) => ({ ...r, url: r.url.trim() })),
  quiz: d.quiz.filter((q) => said(q.q)).map((q) => { const right = q.options[q.answer], options = q.options.filter(said); return { ...q, options, answer: Math.max(0, options.indexOf(right)) }; }), practice: { ...d.practice, steps: d.practice.steps.filter(said), look: d.practice.look.filter(said) },
});
/** What the server wouldn't take, in words that say what to do. */
function wrong(d: Draft): string | null {
  if (!said(d.title)) return "The lesson needs a title.";
  const q = d.quiz.find((x) => x.options.length < 2); if (q) return `“${q.q}” needs at least two answers to choose from.`;
  const r = d.reading.find((x) => x.url && !/^https?:\/\/\S+$/.test(x.url)); if (r) return `The address of “${r.title}” has to start with https://`;
  return null;
}

function Small({ label, onClick, disabled, danger, children }: { label: string; onClick: () => void; disabled?: boolean; danger?: boolean; children: React.ReactNode }) {
  return <button type="button" aria-label={label} title={label} onClick={onClick} disabled={disabled} className={cn("focus-ring flex h-11 w-11 items-center justify-center rounded-full text-ink-3 transition-colors disabled:opacity-25", danger ? "hover:bg-margin-soft hover:text-margin" : "hover:bg-paper-2 hover:text-ink")}>{children}</button>;
}
const moved = <T,>(all: T[], i: number) => all.map((x, n) => (n === i - 1 ? all[i] : n === i ? all[i - 1] : x));

function Rows<T extends object>({ all, onChange, blank, name, add, children }: { all: T[]; onChange: (all: T[]) => void; blank: T; /** What one of them is called */ name: string; add: string; children: (x: T, set: (part: Partial<T>) => void, i: number) => React.ReactNode }) {
  return (<>
    <ul className="space-y-5">{all.map((x, i) => (
      <motion.li key={i} layout="position" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="rounded-2xl border border-rule/60 bg-paper/40 p-5 md:p-6">
        <div className="-mr-2 -mt-1 mb-2 flex items-center justify-between"><h3 className="font-display text-xl font-bold">{name} {i + 1}</h3><span className="flex">
          <Small label={`Move ${name.toLowerCase()} ${i + 1} up`} disabled={!i} onClick={() => onChange(moved(all, i))}><ArrowUp size={21} /></Small><Small danger label={`Delete ${name.toLowerCase()} ${i + 1}`} onClick={() => onChange(all.filter((_, n) => n !== i))}><Trash2 size={21} /></Small></span></div>
        <div className="space-y-4">{children(x, (part) => onChange(all.map((y, n) => (n === i ? { ...y, ...part } : y))), i)}</div></motion.li>))}</ul>
    <Button type="button" variant="outline" className={all.length ? "mt-5" : ""} onClick={() => onChange([...all, blank])}><Plus size={21} /> {add}</Button>
  </>);
}

/** Lines of text, each in a field of its own. */
function Lines({ label, hint, all, onChange, add }: { label: string; hint?: string; all: string[]; onChange: (all: string[]) => void; add: string }) {
  return (
    <fieldset><legend className="text-sm font-semibold text-ink-2">{label}</legend>{hint && <p className="text-sm text-ink-3">{hint}</p>}
      <div className="mt-2 space-y-2.5">{all.map((t, i) => (
        <div key={i} className="flex items-start gap-1"><Textarea rows={1} aria-label={`${label}, ${i + 1}`} className={grow} value={t} onChange={(e) => onChange(all.map((x, n) => (n === i ? e.target.value : x)))} />
          <Small label={`Move line ${i + 1} up`} disabled={!i} onClick={() => onChange(moved(all, i))}><ArrowUp size={20} /></Small><Small danger label={`Delete line ${i + 1}`} onClick={() => onChange(all.filter((_, n) => n !== i))}><Trash2 size={20} /></Small></div>))}
        <Button type="button" size="sm" variant="ghost" className="-ml-3" onClick={() => onChange([...all, ""])}><Plus size={19} /> {add}</Button></div>
    </fieldset>);
}

export function Editor({ start, tracks, onSaved, onGone, onDirty }: { start: Draft; tracks: string[]; onSaved: (d: Draft) => void; onGone: () => void; /** Whether something would be lost */ onDirty: (dirty: boolean) => void }) {
  const [d, setD] = React.useState(start), [base, setBase] = React.useState(start), [tab, setTab] = React.useState("text"), [look, setLook] = React.useState(false), [err, setErr] = React.useState<string | null>(null), [busy, setBusy] = React.useState(false);
  const dirty = React.useMemo(() => JSON.stringify(d) !== JSON.stringify(base), [d, base]), made = !base.slug, p = d.practice;
  React.useEffect(() => { onDirty(dirty); return () => onDirty(false); }, [dirty, onDirty]);
  const set = (part: Partial<Draft>) => setD((now) => ({ ...now, ...part })), prompt = (part: Partial<Prompt>) => setD((now) => ({ ...now, practice: { ...now.practice, ...part } }));
  const took = (m: Lesson, say: string) => { const now = draftOf(m); setD(now); setBase(now); onSaved(now); notice("action", { text: say, good: true }); };
  const run = async (what: () => Promise<void>) => { setErr(null); setBusy(true); try { await what(); } catch (e: any) { setErr(e.message); } finally { setBusy(false); } };
  const save = (more: Partial<Draft> = {}) => run(async () => {
    const body = tidy({ ...d, ...more }), no = wrong(body); if (no) return setErr(no);
    const m = await api<Lesson>(made ? "/academy" : `/academy/${base.slug}`, { method: made ? "POST" : "PUT", json: body, stay: true });
    took(m, more.published === undefined ? "Saved." : m.published ? "Students see it now." : "Hidden. Students don’t see it any more.");
  });
  const words = countWords(d.body_md);
  return (
    <div>
      {!made && <div className="-mt-1 mb-4 flex flex-wrap items-center justify-between gap-x-4">
        <p className="text-lg text-ink-2">{base.published ? "Students see this lesson." : <span className="font-semibold text-margin">Hidden from students.</span>}{base.changed ? " You’ve changed it." : base.ours ? "" : " You wrote it."}</p>
        <div className="-mx-3 flex flex-wrap">
          <Button asChild size="sm" variant="ghost"><a href={`/academy/${base.slug}`} target="_blank"><ExternalLink size={19} /> Open it</a></Button>
          <Button type="button" size="sm" variant="ghost" onClick={() => save({ published: !base.published })} disabled={busy}>{base.published ? <><EyeOff size={20} /> Hide it</> : <><Eye size={20} /> Show it to students</>}</Button>
          {base.changed && <Button type="button" size="sm" variant="ghost" disabled={busy} onClick={async () => { if (await sure("Bring back MARGIN’s text?", "Bring it back", "What you changed in this lesson is lost. What students wrote stays.")) run(async () => took(await api<Lesson>(`/academy/${base.slug}/original`, { method: "POST" }), "MARGIN’s text is back.")); }}><RotateCcw size={19} /> Undo my changes</Button>}
          {!base.ours && <Button type="button" size="sm" variant="ghost" className="!text-margin" disabled={busy} onClick={async () => { if (await sure("Delete this lesson?", "Delete it", "What students wrote for it is deleted too.")) run(async () => { await api(`/academy/${base.slug}`, { method: "DELETE" }); onGone(); }); }}><Trash2 size={19} /> Delete it</Button>}</div></div>}
      <div className="grid gap-x-5 gap-y-4 md:grid-cols-[minmax(0,1fr)_16rem]">
        <Field label="Title"><Input className="!h-15 font-display !text-2xl font-bold" value={d.title} maxLength={200} onChange={(e) => set({ title: e.target.value })} /></Field>
        <Field label="Subject"><Select className="!h-15" value={d.track} onChange={(e) => set({ track: e.target.value })}>{[...new Set([...tracks, d.track])].map((t) => <option key={t} value={t}>{t}</option>)}</Select></Field>
        <Field label="In one sentence" className="md:col-span-2"><Textarea rows={1} className={grow} value={d.summary} onChange={(e) => set({ summary: e.target.value })} /></Field>
      </div>
      <Groups label="Parts of the lesson" className="mt-7 border-y border-rule/50 py-2" value={tab} onChange={setTab} groups={[{ key: "text", label: "Text", count: words }, { key: "examples", label: "Examples", count: d.examples.length }, { key: "mistakes", label: "What goes wrong", count: d.mistakes.length },
        { key: "prompt", label: "Prompt", count: "" }, { key: "quiz", label: "Questions", count: d.quiz.length }, { key: "more", label: "To take along", count: d.exercises.length + d.reading.length }]} />
      <AnimatePresence mode="wait" initial={false}><motion.div key={tab} initial={{ opacity: 0, x: 26 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -14 }} transition={{ duration: 0.22 }} className="py-6">
        {tab === "text" && <>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3"><p className="text-base text-ink-3">## a heading, **bold**, *italic*, - a list, &gt; on paper</p>
            <Button type="button" size="sm" variant="outline" aria-pressed={look} onClick={() => setLook(!look)}>{look ? "Go on writing" : <><Eye size={20} /> See how it looks</>}</Button></div>
          {look ? <Markdown className="lesson" text={d.body_md} /> : <Textarea aria-label="The text of the lesson" rows={16} className="min-h-[24rem] font-serif !text-xl !leading-[1.7] [field-sizing:content]" value={d.body_md} onChange={(e) => set({ body_md: e.target.value })} />}</>}
        {tab === "examples" && <Rows all={d.examples} onChange={(examples) => set({ examples })} blank={{ weak: "", strong: "", note: "" }} name="Example" add="Add an example">{(x, put) => <>
          <Field label="The weak line"><Textarea rows={2} className={grow} value={x.weak} onChange={(e) => put({ weak: e.target.value })} /></Field><Field label="A better one"><Textarea rows={2} className={grow} value={x.strong} onChange={(e) => put({ strong: e.target.value })} /></Field>
          <Field label="Why it’s better"><Textarea rows={2} className={grow} value={x.note} onChange={(e) => put({ note: e.target.value })} /></Field></>}</Rows>}
        {tab === "mistakes" && <Rows all={d.mistakes} onChange={(mistakes) => set({ mistakes })} blank={{ what: "", instead: "" }} name="Mistake" add="Add a mistake">{(x, put) => <>
          <Field label="What goes wrong"><Textarea rows={1} className={grow} value={x.what} onChange={(e) => put({ what: e.target.value })} /></Field><Field label="What to do instead"><Textarea rows={2} className={grow} value={x.instead} onChange={(e) => put({ instead: e.target.value })} /></Field></>}</Rows>}
        {tab === "prompt" && <div className="space-y-6">
          <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_9rem]"><Field label="Its name"><Input value={p.title} onChange={(e) => prompt({ title: e.target.value })} /></Field><Field label="Minutes"><Input type="number" min={1} max={60} value={p.minutes} onChange={(e) => prompt({ minutes: Math.min(60, Math.max(1, Number(e.target.value) || 1)) })} /></Field></div>
          <Field label="What the student is asked to write"><Textarea rows={3} className="font-serif !text-xl !leading-relaxed [field-sizing:content]" value={p.ask} onChange={(e) => prompt({ ask: e.target.value })} /></Field>
          <Lines label="The way there" hint="Students tick these off." all={p.steps} onChange={(steps) => prompt({ steps })} add="Add a step" />
          <Field label="First words" hint="They stand on the empty sheet. Leave it empty if the student works on a draft."><Input value={p.start} onChange={(e) => prompt({ start: e.target.value })} /></Field>
          <Lines label="What is true when it’s good" all={p.look} onChange={(look) => prompt({ look })} add="Add a sentence" />
          <Field label="For the AI: what the piece should do" hint="It gets this when a student asks what a reader sees."><Textarea rows={2} className={grow} value={p.job} onChange={(e) => prompt({ job: e.target.value })} /></Field>
          <Field label="For the library: words to look for" hint="Principles from your books with these words stand beside the text."><Input value={p.words} onChange={(e) => prompt({ words: e.target.value })} /></Field></div>}
        {tab === "quiz" && <Rows all={d.quiz} onChange={(quiz) => set({ quiz })} blank={{ q: "", options: ["", "", ""], answer: 0, explanation: "" }} name="Question" add="Add a question">{(x, put, i) => <>
          <Field label="The question"><Textarea rows={1} className={grow} value={x.q} onChange={(e) => put({ q: e.target.value })} /></Field>
          <fieldset><legend className="text-sm font-semibold text-ink-2">Answers. Press “Right” beside the one that is.</legend><div className="mt-2 space-y-2.5">{x.options.map((o, n) => (
            <div key={n} className="flex items-start gap-2"><Textarea rows={1} aria-label={`Question ${i + 1}, answer ${n + 1}`} className={grow} value={o} onChange={(e) => put({ options: x.options.map((y, k) => (k === n ? e.target.value : y)) })} />
              <button type="button" aria-pressed={x.answer === n} onClick={() => put({ answer: n })} className="focus-ring min-h-12 shrink-0 rounded-lg px-2 text-base font-semibold text-ink-3 hover:text-ink"><span className="pick [--pen:var(--color-sage)]">Right</span></button></div>))}</div></fieldset>
          <Field label="Why"><Textarea rows={2} className={grow} value={x.explanation} onChange={(e) => put({ explanation: e.target.value })} /></Field></>}</Rows>}
        {tab === "more" && <div className="space-y-9">
          <Lines label="Try this week" all={d.exercises} onChange={(exercises) => set({ exercises })} add="Add an exercise" />
          <div><h3 className="mb-1 font-display text-xl font-bold">Worth reading</h3><p className="mb-4 text-base text-ink-3">Only pages that you’ve opened yourself.</p><Rows all={d.reading} onChange={(reading) => set({ reading })} blank={{ title: "", url: "", note: "" }} name="Page" add="Add a page">{(x, put) => <>
            <div className="grid gap-4 md:grid-cols-2"><Field label="Its name"><Input value={x.title} onChange={(e) => put({ title: e.target.value })} /></Field><Field label="Address"><Input type="url" inputMode="url" value={x.url} placeholder="https://" onChange={(e) => put({ url: e.target.value })} /></Field></div>
            <Field label="What’s in it"><Textarea rows={1} className={grow} value={x.note} onChange={(e) => put({ note: e.target.value })} /></Field></>}</Rows></div></div>}
      </motion.div></AnimatePresence>
      <ErrorNote error={err} />
      <AnimatePresence>{(dirty || made) && (
        <motion.div initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 40 }} transition={{ type: "spring", stiffness: 380, damping: 30 }} className="sticky bottom-[calc(82px+env(safe-area-inset-bottom))] z-20 mt-4 flex items-center gap-4 rounded-2xl border border-rule/80 bg-paper/95 px-4 py-3 lg:bottom-5">
          <Button type="button" onClick={() => save()} disabled={busy || !dirty}>{busy ? "One moment" : "Save"}</Button><p className="text-base text-ink-2">{dirty ? "Not saved yet" : "Give it a title and a text."}</p></motion.div>)}</AnimatePresence>
    </div>);
}
