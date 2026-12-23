"use client";
import CharacterCount from "@tiptap/extension-character-count";
import Highlight from "@tiptap/extension-highlight";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Bold, Check, Download, FileText, Heading2, Highlighter, History, Italic, ListChecks, Loader2, Pencil, Quote, Redo2, Save, SlidersHorizontal, Sparkles, Undo2, X } from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import dynamic from "next/dynamic";
import Link from "@/components/link";
import { useParams, useRouter } from "next/navigation";
import * as React from "react";
import { flushSync } from "react-dom";
import { missing } from "@/components/three/missing";
import { useAuth, useFetch, useLiveReview } from "@/components/auth";
import { useDraft } from "@/components/draft";
import { Hand, Held, mark, Spot, useCard } from "@/components/hand";
import { notice } from "@/components/notice";
import { findRange, OpenNotes, Revise } from "@/components/revise";
import { AnswerQuestion } from "@/components/second-look";
import { AppShell, BOTTOM, TAB, TabFace } from "@/components/shell";
import { useWide } from "@/components/sheet";
import { NotHere } from "@/components/struck-out";
import { Select } from "@/components/pick";
import { Badge, Button, Card, ErrorNote, Field, Input, PriorityBadge, Spinner, Textarea, useTab } from "@/components/ui";
import { useAi } from "@/components/ai";
import { api, CATEGORY_LABELS, cn, countWords, fmtDate } from "@/lib/api";
import { useCalm } from "@/lib/calm";
import { paragraphsOf, tidy } from "@/lib/pasted";
import { ask, sure } from "@/components/questions";
import { DateField } from "@/components/date";

const ReadingScene = dynamic(() => import("@/components/three/reading-scene").catch(missing), { ssr: false });

type Tab = "review" | "suggestions" | "history" | "details" | "stats";
/** A phone shows one of them at a time; the numbers about the text are under its details there. */
const BAR = [["text", "Text", FileText], ["review", "Review", Highlighter], ["suggestions", "Suggestions", ListChecks], ["history", "History", History], ["details", "Details", SlidersHorizontal]] as const;
/** Saves what is typed; true once it is saved. Whatever works with the text on the server has to wait for that. */
type Flush = () => Promise<boolean>;
const NOT_SAVED = "Your last changes aren't saved yet, so this can't be done right now. Please try again in a moment.";

export default function Workspace() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { refresh: refreshUser } = useAuth();
  const draft = useDraft(id), flush = draft.flush;
  const [ready, setReady] = React.useState(draft.text === null); // back on an essay whose last words are still being saved
  React.useEffect(() => { if (!ready) flush().finally(() => setReady(true)); }, [ready, flush]);
  const { data: essay, setData: setEssay, error: loadError } = useFetch<any>(ready ? `/essays/${id}` : null);
  useTab(essay?.title);
  const { data: modes } = useFetch<any>("/review-modes");
  const [tab, setTab] = React.useState<Tab>("review");
  const phone = !useWide(1024), calm = useCalm(), [reading, setReading] = React.useState(true), [hand, setHand] = React.useState<string | null>(null);
  const aside = React.useRef<HTMLElement>(null), column = React.useRef<HTMLDivElement>(null), open = !phone ? "all" : reading ? "text" : tab, last = React.useRef({ open, at: {} as Record<string, number> });
  /** Each of a phone's panels is left where it was, and comes in from the side it lies on. */
  const turn = (to: "text" | Tab) => { if (to === open) { window.scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" }); return; } last.current.at[open] = window.scrollY; setReading(to === "text"); if (to !== "text") setTab(to); };
  React.useLayoutEffect(() => {
    const before = last.current.open; last.current.open = open;
    if (before === open || open === "all" || before === "all") return;
    window.scrollTo(0, last.current.at[open] || 0);
    const by = BAR.findIndex(([k]) => k === open) > BAR.findIndex(([k]) => k === before) ? 1 : -1, box = open === "text" ? column.current : aside.current;
    if (!calm) box?.animate([{ transform: `translateX(${by * 22}%)`, opacity: 0 }, { transform: "none", opacity: 1 }], { duration: 340, easing: "cubic-bezier(.16,1,.3,1)" });
  }, [open, calm]);
  const [wc, setWc] = React.useState(0);
  React.useEffect(() => { draft.onSaved = (e) => setEssay((x: any) => x && { ...x, content_text: e.content_text, word_count: e.word_count }); return () => { draft.onSaved = () => {}; }; }, [draft, setEssay]);

  const editor = useEditor({
    immediatelyRender: false,
    extensions: [StarterKit.configure({ heading: { levels: [2, 3] } }), Highlight, CharacterCount, OpenNotes, Spot],
    editorProps: { attributes: { class: "prose-essay ProseMirror", "aria-label": "Essay editor" }, transformPastedHTML: (h) => tidy(h), transformPastedText: (t) => /[\r\n]/.test(t.trim()) ? paragraphsOf(t).join("\n") : tidy(t) },
    onUpdate: ({ editor }) => {
      setWc(countWords(editor.getText({ blockSeparator: "\n\n" })));
      draft.write(editor.getHTML());
    },
  });
  const loaded = React.useRef(false);
  React.useEffect(() => {
    if (!editor || !essay || loaded.current) return;
    if (draft.text === null) draft.took(essay);
    editor.commands.setContent(draft.text ?? essay.content_html ?? "", { emitUpdate: false }); setWc(countWords(editor.getText({ blockSeparator: "\n\n" }))); loaded.current = true;
  }, [editor, essay, draft]);

  const locate = (text: string) => {
    if (!editor) return false;
    const r = findRange(editor, text);
    if (!r) return false;
    if (phone) { // the passage is marked in the upper part of the screen; its keyboard comes when the student begins to write
      if (!reading) { last.current.at[open] = window.scrollY; flushSync(() => setReading(true)); }
      mark(editor, r); window.scrollBy({ top: editor.view.coordsAtPos(r.from).top - window.innerHeight * 0.17, behavior: calm ? "auto" : "smooth" });
      return true;
    }
    // Not Tiptap's focus(): on phones it selects once more a frame later, over a cursor that was moved meanwhile, and the next word would replace the passage.
    editor.view.focus(); editor.chain().setTextSelection(r).scrollIntoView().run();
    return true;
  };
  const show = (id: string, text?: string) => {
    const found = !!text && locate(text);
    if (phone && (found || reading)) { if (id.startsWith("todo-")) setTab("review"); setHand(id); }
    return found;
  };
  const putAway = () => { setHand(null); if (editor) mark(editor, null); };
  /** Show the text as it is on the server now. */
  const take = React.useCallback((e: { content_html: string; mark: string }) => { draft.took(e); editor?.commands.setContent(e.content_html, { emitUpdate: false }); setWc(countWords(editor?.getText({ blockSeparator: "\n\n" }) || "")); }, [draft, editor]);
  React.useEffect(() => {
    // Back on this page: show what was written on another device in the meantime.
    const look = async () => {
      if (document.hidden || !loaded.current || !(await flush())) return;
      const seen = draft.seen, e = await api<any>(`/essays/${id}`, { stay: true });
      if (e.mark !== seen && draft.seen === seen && draft.text === null) { take(e); setEssay(e); notice("elsewhere", { good: true, text: "This is the newest text, changed on another device or in another window." }); }
    };
    const back = () => { look().catch(() => {}); };
    document.addEventListener("visibilitychange", back); return () => document.removeEventListener("visibilitychange", back);
  }, [id, draft, flush, take, setEssay]);

  const keep = async () => { if (!(await flush())) return; const label = await ask("Keep this version", "Save version", "Name (optional)", "You can go back to it at any time, or compare it with a later one."); if (label === null) return; await api(`/essays/${id}/versions`, { method: "POST", json: { label } }); if (phone) turn("history"); else setTab("history"); setKept((n) => n + 1); };
  const [kept, setKept] = React.useState(0);
  const word = <a href={`/api/essays/${id}/export?fmt=docx`} onClick={async (e) => { if (draft.text === null) return; e.preventDefault(); const { href } = e.currentTarget; if (await flush()) window.location.href = href; }}><Download size={14} /> {phone ? "Download as Word file" : ".docx"}</a>;
  if (loadError && !essay) return <NotHere error={loadError} to="/essays">My essays</NotHere>;
  if (!essay || !modes) return <AppShell><Spinner /></AppShell>;
  const limit = essay.word_limit as number | null;
  const pct = limit ? Math.min(100, (wc / limit) * 100) : 0;
  const panel = (k: Tab) => k === "review" ? <ReviewPanel essayId={id} essay={essay} modes={modes.modes} model={modes.model} beforeRun={flush} onDone={refreshUser}
      todo={(last) => <Revise key={last} essayId={id} editor={editor} saved={draft.state === "saved"} locate={locate} ready={flush} onEssay={(e, v) => { take(e); locate(v); }} onSuggestions={() => (phone ? turn("suggestions") : setTab("suggestions"))} />} />
    : k === "suggestions" ? <SuggestionsPanel essayId={id} locate={locate} beforeAct={flush} onApplied={take} />
    : k === "history" ? <>{phone && <Button size="lg" className="mb-5 w-full" onClick={keep}><Save size={16} /> Save this version</Button>}<HistoryPanel key={kept} essayId={id} onRestore={(e) => { take(e); setEssay(e); }} beforeRestore={flush} /></>
    : <>{k === "details" && <DetailsPanel essay={essay} onSaved={setEssay} onDeleted={() => { draft.drop(); router.push("/essays", { transitionTypes: ["back"] }); }} />}
      {k === "details" && phone && <Button size="lg" variant="outline" asChild className="mb-9 mt-4 w-full">{word}</Button>}
      {(k === "stats" || phone) && <StatsPanel essayId={id} key={essay.content_text?.length} locate={(t) => { setHand(null); return locate(t); }} />}</>;
  const docked = phone && reading && hand !== null, saving = draft.state === "saving" ? "Saving…" : draft.state === "waiting" ? "Unsaved changes" : draft.state === "failed" ? <span className="font-semibold text-margin">Not saved yet</span> : "All changes saved";
  return (
    <AppShell wide>
      <Hand.Provider value={{ at: docked ? hand : null, show }}>
      <div className="mx-auto grid max-w-[1400px] grid-cols-[minmax(0,1fr)] gap-8 lg:grid-cols-[minmax(0,1fr)_360px] xl:grid-cols-[minmax(0,1fr)_420px]">
        <div ref={column} className={cn("min-w-0", phone && !reading && "hidden", docked && "pb-[42dvh]")}>
          <div className="mb-4 flex flex-wrap items-start justify-between gap-x-3 gap-y-1">
            <div className="min-w-0">
              <p className="text-xs font-semibold text-margin">{CATEGORY_LABELS[essay.category]}{essay.institution ? `, ${essay.institution}` : ""}</p>
              <h1 className="mt-1 truncate font-display text-3xl tracking-tight">{essay.title}</h1>
            </div>
            <div className="flex items-center gap-2 text-xs text-ink-3">
              <span aria-live="polite">{saving}</span>
              {!phone && <><Button size="sm" variant="outline" onClick={keep}><Save size={14} /> Save version</Button><Button size="sm" variant="ghost" asChild>{word}</Button></>}
            </div>
          </div>
          {essay.prompt && <details className="group mb-4 rounded-xl bg-card px-4 py-3 text-sm"><summary className="cursor-pointer font-semibold text-ink-2">Prompt</summary><p className="mt-2 font-serif text-base text-ink-2">{essay.prompt}</p></details>}
          <Card className="overflow-clip max-lg:-mx-4 max-lg:rounded-none max-lg:border-x-0">
            <div className="flex flex-wrap items-center gap-1 border-b border-rule bg-[#111842] px-3 py-1.5 max-lg:sticky max-lg:top-[var(--bar,84px)] max-lg:z-20 max-lg:transition-[top] max-lg:duration-300">
              {[[Bold, () => editor?.chain().focus().toggleBold().run(), "Bold"], [Italic, () => editor?.chain().focus().toggleItalic().run(), "Italic"],
                [Heading2, () => editor?.chain().focus().toggleHeading({ level: 2 }).run(), "Heading"], [Quote, () => editor?.chain().focus().toggleBlockquote().run(), "Quote"],
                [Undo2, () => editor?.chain().focus().undo().run(), "Undo"], [Redo2, () => editor?.chain().focus().redo().run(), "Redo"]].map(([I, fn, l]: any) => (
                <button key={l} aria-label={l} title={l} onClick={fn} className="focus-ring rounded-md p-2 text-ink-2 hover:bg-paper-2 hover:text-ink max-lg:p-2.5"><I size={phone ? 18 : 15} /></button>))}
              <div className="ml-auto flex items-center gap-3 pr-1 text-sm tabular-nums">
                {limit && <div className="hidden h-1.5 w-28 overflow-hidden rounded-full bg-paper-2 sm:block"><div className={cn("h-full transition-all", wc > limit ? "bg-margin" : wc > limit * 0.9 ? "bg-ochre" : "bg-sage")} style={{ width: `${pct}%` }} /></div>}
                <span className={cn(limit && wc > limit ? "font-semibold text-margin" : "text-ink-2")} data-testid="word-count">{wc}{limit ? ` / ${limit}` : ""} words</span>
              </div>
            </div>
            {limit && wc > limit && <p className="border-b border-margin/20 bg-margin-soft/50 px-5 py-2 text-sm text-margin">{wc - limit} words over the limit.</p>}
            <div className="relative px-6 py-8 md:px-14 md:py-12">
              <div className="pointer-events-none absolute inset-y-0 left-3 w-px bg-hi/25 md:left-8" />
              <EditorContent editor={editor} />
            </div>
          </Card>
        </div>

        {phone && !reading && <h1 className="sr-only">{essay.title}</h1>}
        <aside ref={aside} aria-label="Reviews and notes" className={cn("lg:sticky lg:top-[88px] lg:h-[calc(100vh-6.5rem)] lg:overflow-y-auto", phone && reading && !docked && "hidden", docked && "in-hand")}>
          {docked && <Held key={tab} at={hand!} box={aside} editor={editor} close={putAway} />}
          {!phone && <div className="glass mb-4 flex flex-wrap gap-1 rounded-full border border-rule/70 p-1 text-sm" role="tablist">
            {([["review", "Review"], ["suggestions", "Suggestions"], ["history", "History"], ["details", "Details"], ["stats", "Stats"]] as [Tab, string][]).map(([k, l]) => (
              <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={cn("relative flex-1 rounded-full px-1 py-1.5 text-[13px] font-semibold transition-colors xl:px-3 xl:text-sm", tab === k ? "text-paper" : "text-ink-2 hover:text-ink")}>
                {tab === k && <motion.span layoutId="ws-tab" className="absolute inset-0 rounded-full bg-hi" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
                <span className="relative">{l}</span>
              </button>))}
          </div>}
          {phone ? [...new Set<Tab>(["review", tab])].map((k) => <div key={k} className={cn("only", k !== tab && "hidden")}>{panel(k)}</div>) /* the review stays: it underlines what is open in the text */
            : <AnimatePresence mode="wait" initial={false}><motion.div key={tab} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.25 }}>{panel(tab)}</motion.div></AnimatePresence>}
        </aside>
      </div>
      </Hand.Provider>
      {phone && <motion.div role="tablist" aria-label="This essay" className={BOTTOM} initial={{ y: 90 }} animate={{ y: 0 }} transition={{ type: "spring", stiffness: 380, damping: 36, delay: 0.1 }}>
        <div className="mx-auto flex h-[66px] max-w-lg items-stretch px-1 py-1">{BAR.map(([k, l, icon]) => (
          <button key={k} role="tab" type="button" aria-selected={open === k} onClick={() => turn(k)} className={TAB}><TabFace icon={icon} label={l} on={open === k} bar="essay-marker" /></button>))}</div>
      </motion.div>}
    </AppShell>
  );
}

// The backend reports real streamed-token progress ("roughly 40% (720 tokens)"); show it as a bar when present.
function ProgressBar({ text }: { text?: string }) {
  const m = /roughly (\d+)%/.exec(text || "");
  if (!m) return null;
  return (
    <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-paper" role="progressbar" aria-valuenow={+m[1]} aria-valuemin={0} aria-valuemax={100} aria-label="Review progress">
      <motion.div className="h-full rounded-full bg-hi" initial={false} animate={{ width: `${m[1]}%` }} transition={{ duration: 0.8 }} />
    </div>);
}

/** `todo`: what the last finished review left to do. */
function ReviewPanel({ essayId, essay, modes, model, beforeRun, onDone, todo }: { essayId: string; essay: any; modes: any[]; model?: any; beforeRun: Flush; onDone: () => void; todo: (last: number) => React.ReactNode }) {
  const [mode, setMode] = React.useState("comprehensive");
  const [review, setReview] = React.useState<any>(null);
  const [error, setError] = React.useState<string | null>(null);
  const { data: past, reload } = useFetch<any[]>(`/essays/${essayId}/reviews`);
  React.useEffect(() => {
    const active = past?.find((r) => r.status === "queued" || r.status === "running");
    if (active && !review) api(`/reviews/${active.id}`).then(setReview);
  }, [past, review]);
  useLiveReview(review, setReview, (r) => { reload(); if (r.status === "completed") onDone(); });
  const run = async () => {
    setError(null); if (phone) window.scrollTo({ top: 0, behavior: "smooth" }); // where the notes will arrive
    if (!(await beforeRun())) { setError(NOT_SAVED); return; }
    try { setReview(await api(`/essays/${essayId}/reviews`, { method: "POST", json: { mode } })); } catch (e: any) { setError(e.message); }
  };
  // The model reads the draft while the student is still choosing, so the first notes come sooner.
  React.useEffect(() => { const t = setTimeout(() => api("/reviews/warm-up", { method: "POST", json: { essay_id: +essayId, mode } }).catch(() => {}), 500); return () => clearTimeout(t); }, [essayId, mode]);
  const ai = useAi(), phone = !useWide(1024);
  const m = modes.find((x) => x.key === mode), off = (x: any) => (x.needs_prompt && !essay.prompt) || running;
  const running = review && ["queued", "running"].includes(review.status);
  const last = past?.find((r) => r.status === "completed")?.id;
  const left = last && <React.Fragment key="left">{todo(last)}</React.Fragment>;
  const soFar = ["weaknesses", "line_comments", "corrections", "strengths"].reduce((n, k) => n + (review?.result?.[k]?.length || 0), 0);
  const card = (
      <Card key="run" className="space-y-4 p-5">
        {phone ? <Field label="What should MARGIN look at?"><Select value={mode} disabled={running} onChange={(e) => setMode(e.target.value)} className="h-12 text-base font-semibold">{modes.map((x) => (
          <option key={x.key} value={x.key} disabled={off(x)} data-about={off(x) ? "Needs the prompt. Add it under Details." : x.description}>{x.label}</option>))}</Select></Field>
        : <div role="radiogroup" aria-label="Review mode">
          <p className="mb-2 text-[13px] font-semibold text-ink-2">Choose a lens</p>
          <div className="grid grid-cols-2 gap-1.5">
            {modes.map((x) => {
              const on = mode === x.key;
              return (
                <button key={x.key} role="radio" aria-checked={on} disabled={off(x)} onClick={() => setMode(x.key)} title={x.needs_prompt && !essay.prompt ? "Add the essay prompt in Details first" : x.description}
                  className={cn("focus-ring relative min-h-11 rounded-xl px-3 py-2 text-left text-[13.5px] font-semibold leading-tight transition-colors disabled:opacity-40 lg:min-h-0", on ? "text-paper" : "bg-paper-2/50 text-ink-2 hover:bg-paper-2 hover:text-ink")}>
                  {on && <motion.span layoutId="mode-pill" className="absolute inset-0 rounded-xl bg-hi" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
                  <span className="relative">{x.label.replace(/ Review$/, "")}</span>
                </button>);
            })}
          </div>
        </div>}
        <AnimatePresence mode="wait">{m && <motion.p key={m.key} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="text-sm leading-relaxed text-ink-2">{m.description}</motion.p>}</AnimatePresence>
        {model?.tier === "light" && !model.light_modes?.includes(mode) && (
          <p className="rounded-xl border border-ochre/40 bg-ochre-soft p-3 text-[13px] leading-relaxed text-ink">
            <span className="font-semibold text-ochre">Small model active ({model.name}). </span>
            It is suited to grammar and proofreading. For this lens its feedback is shallower and less reliable, so treat it as a rough first pass.
          </p>)}
        {model?.tier === "light" && model.light_modes?.includes(mode) && <p className="text-[12px] text-ink-3">Running on the small model ({model.name}), which suits this lens.</p>}
        <ErrorNote error={error} />
        {running ? (
          <div className="overflow-hidden rounded-xl bg-paper-2/70 p-4 text-sm">
            <div className="-mx-4 -mt-4 mb-3 h-44" aria-hidden><ReadingScene /></div>
            <p className="flex items-center gap-2 font-medium"><Loader2 size={15} className="animate-spin text-hi" /> {review.status === "queued" ? `Queued${review.queue_position ? `, position ${review.queue_position}` : ""}` : "Reviewing"}</p>
            <p className="mt-1 text-ink-2">{review.progress}</p>
            <ProgressBar text={review.progress} />
            <AnimatePresence>{running && soFar > 0 && (
              <motion.div key="live" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} className="overflow-hidden">
                <Link href={`/reviews/${review.id}`} className="mt-3 block rounded-xl bg-hi px-4 py-3 font-semibold text-paper transition hover:-translate-y-0.5">
                  <motion.span key={soFar} initial={{ y: -8, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="inline-block tabular-nums">{soFar}</motion.span> {soFar === 1 ? "note is" : "notes are"} ready. Start reading</Link>
              </motion.div>)}</AnimatePresence>
            <p className="mt-2 text-xs text-ink-3">{ai && !ai.hosted && "The model runs on local hardware, so a full review takes a couple of minutes. "}Notes appear as they are written. You can keep editing; the review uses the draft as it was when you started.</p>
            <Button size="sm" variant="ghost" className="mt-2" onClick={async () => { await api(`/reviews/${review.id}/cancel`, { method: "POST" }); setReview(await api(`/reviews/${review.id}`)); reload(); }}><X size={14} /> Cancel</Button>
          </div>
        ) : <><Button className="w-full" onClick={run}><Sparkles size={15} /> Run {m?.label}</Button>
          {ai?.hosted && <p className="text-xs leading-relaxed text-ink-3">Your draft is sent to {ai.by}, which runs the AI model for MARGIN, when you press Run. <Link href="/privacy" className="underline underline-offset-4 hover:text-ink">What happens to it</Link></p>}</>}
        {review?.status === "failed" && <ErrorNote error={review.error} />}
        {review?.status === "completed" && <Link href={`/reviews/${review.id}`} className="block rounded-xl bg-hi p-4 text-sm text-paper transition hover:-translate-y-0.5"><span className="font-semibold">Your review is ready.</span> <span className="text-paper/70">Open the full report. Notes on single sentences are under Suggestions.</span></Link>}
      </Card>);
  return (
    <div className="space-y-4">
      {phone && !review ? [left, card] : [card, left]}
      <div>
        <p className="mb-2 text-xs font-semibold text-ink-3">Past reviews</p>
        {(past || []).length === 0 ? <p className="text-sm text-ink-3">None yet.</p> : (
          <ul className="space-y-1.5">{past!.map((r) => (
            <li key={r.id}><Link href={`/reviews/${r.id}`} className="focus-ring flex min-h-11 items-center justify-between gap-3 rounded-xl bg-card px-3.5 py-2 text-sm transition hover:translate-x-0.5 hover:bg-paper-2">
              <span className="font-semibold">{modes.find((x) => x.key === r.mode)?.label ?? r.mode}</span><span className="shrink-0 text-xs text-ink-3">{r.status === "completed" ? fmtDate(r.created_at) : r.status}</span></Link></li>))}</ul>)}
      </div>
    </div>
  );
}

function Suggested({ id, stale, children }: { id: string; stale: boolean; children: (show: (text: string) => boolean) => React.ReactNode }) {
  const { card, show } = useCard(id);
  return <Card {...card} className={cn("p-4 text-sm", stale && "opacity-60")}>{children(show)}</Card>;
}

function SuggestionsPanel({ essayId, locate, beforeAct, onApplied }: { essayId: string; locate: (t: string) => boolean; beforeAct: Flush; onApplied: (e: { content_html: string; mark: string }) => void }) {
  const { data, reload, loading } = useFetch<any[]>(`/essays/${essayId}/suggestions`);
  const [editing, setEditing] = React.useState<number | null>(null);
  const [draft, setDraft] = React.useState("");
  const [msg, setMsg] = React.useState<string | null>(null);
  const act = async (s: any, action: string, text?: string) => {
    setMsg(null);
    if (!(await beforeAct())) { setMsg(NOT_SAVED); return; }
    try {
      const r = await api<any>(`/suggestions/${s.id}`, { method: "POST", json: { action, text } });
      if (r.essay) onApplied(r.essay);
      setEditing(null); reload();
    } catch (e: any) { setMsg(e.message); reload(); }
  };
  if (loading) return <Spinner />;
  if (!data?.length) return <Card className="p-6 text-sm text-ink-2"><ListChecks className="mb-2 text-ink-3" size={18} />No open suggestions. Run a review to get line-level comments; nothing is applied without your click.</Card>;
  return (
    <div className="space-y-3">
      <ErrorNote error={msg} />
      {data.map((s) => (
        <Suggested key={s.id} id={`suggestion-${s.id}`} stale={s.status === "stale"}>{(show) => <>
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2"><PriorityBadge p={s.priority} /><Badge>{s.kind}</Badge></div>
            <span className="text-[11px] text-ink-3">{s.mode.charAt(0).toUpperCase() + s.mode.slice(1).replace(/_/g, " ")}</span>
          </div>
          <button data-show className="focus-ring block w-full rounded text-left" onClick={() => { setMsg(null); if (!show(s.original)) setMsg("That passage is no longer in your draft."); }}>
            <p className="border-l-2 border-ochre pl-3 font-serif text-[15px] text-ink-2 hover:text-ink">“{s.original}”</p>
          </button>
          <p className="mt-2 leading-relaxed">{s.reason}</p>
          {s.suggested && editing !== s.id && <p className="mt-2 border-l-2 border-sage pl-3 font-serif text-[15px] text-sage">{s.suggested}</p>}
          {s.question && s.present && editing !== s.id && <><p className="mt-2 leading-relaxed text-sky">{s.question}</p>
            <AnswerQuestion rid={s.review_id} at={s} quote={s.original} past={s.answer} ready={beforeAct} onUse={(e, v) => { onApplied(e); locate(v); reload(); }} /></>}
          {(s.benefit || s.drawback) && <div className="mt-2 grid gap-1 text-xs text-ink-2">{s.benefit && <p><span className="font-semibold text-sage">Benefit:</span> {s.benefit}</p>}{s.drawback && <p><span className="font-semibold text-margin">Trade-off:</span> {s.drawback}</p>}</div>}
          {editing === s.id && <Textarea className="mt-2 font-serif" rows={3} value={draft} onChange={(e) => setDraft(e.target.value)} />}
          {s.status === "stale" ? <p className="mt-2 text-xs text-ink-3">The passage changed since this review. <button className="underline" onClick={() => act(s, "reject")}>Dismiss</button></p> : (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {editing === s.id ? (<><Button size="sm" onClick={() => act(s, "edit", draft)}><Check size={13} /> Apply my version</Button><Button size="sm" variant="ghost" onClick={() => setEditing(null)}>Cancel</Button></>) : (<>
                {s.suggested && <Button size="sm" onClick={() => act(s, "accept")}><Check size={13} /> Accept</Button>}
                <Button size="sm" variant="outline" onClick={() => { setEditing(s.id); setDraft(s.suggested || s.original); }}><Pencil size={13} /> Edit</Button>
                <Button size="sm" variant="ghost" onClick={() => act(s, "reject")}><X size={13} /> {s.suggested ? "Reject" : "Resolve"}</Button></>)}
            </div>)}
        </>}</Suggested>))}
    </div>
  );
}

function HistoryPanel({ essayId, onRestore, beforeRestore }: { essayId: string; onRestore: (e: any) => void; beforeRestore: Flush }) {
  const { data, reload, error } = useFetch<any[]>(`/essays/${essayId}/versions`);
  const [sel, setSel] = React.useState<number[]>([]);
  const [diff, setDiff] = React.useState<any>(null);
  React.useEffect(() => { if (sel.length === 2) { const [a, b] = [...sel].sort((x, y) => x - y); api(`/essays/${essayId}/compare?a=${a}&b=${b}`).then(setDiff); } else setDiff(null); }, [sel, essayId]);
  if (!data) return <Spinner error={error} />;
  return (
    <div className="space-y-3">
      <p className="text-xs text-ink-3"><History size={12} className="mr-1 inline" />Select two versions to compare. Restoring keeps your current text as a version too.</p>
      <ul className="space-y-1.5">{data.map((v) => (
        <li key={v.id} className={cn("flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors", sel.includes(v.id) ? "bg-paper-2" : "bg-card")}>
          <input type="checkbox" aria-label={`Select version ${v.id}`} checked={sel.includes(v.id)} onChange={() => setSel(sel.includes(v.id) ? sel.filter((x) => x !== v.id) : [...sel.slice(-1), v.id])} />
          <div className="min-w-0 flex-1"><p className="truncate">{v.label || (v.source === "autosave" ? "Autosave" : "Version")} <span className="text-ink-3">#{v.id}</span></p><p className="text-xs text-ink-3">{new Date(v.created_at).toLocaleString()}, {v.word_count} words, {v.source.replace("_", " ")}</p></div>
          <button className="focus-ring -mr-1 rounded-lg px-2 py-2 text-[13px] font-semibold text-margin hover:underline" onClick={async () => { if (!(await sure("Go back to this version?", "Restore it", "The text you have now is kept as a version first."))) return; if (!(await beforeRestore())) { notice("action", { text: NOT_SAVED }); return; } onRestore(await api(`/essays/${essayId}/versions/${v.id}/restore`, { method: "POST" })); reload(); }}>Restore</button>
        </li>))}</ul>
      {diff && (
        <Card className="p-4">
          <p className="mb-2 text-xs text-ink-3">#{diff.a.id} ({diff.a.word_count} words) → #{diff.b.id} ({diff.b.word_count} words)</p>
          <div className="max-h-[50vh] overflow-y-auto whitespace-pre-wrap font-serif text-[15px] leading-relaxed">
            {diff.ops.map((o: any, i: number) => <span key={i} className={o.op === "insert" ? "bg-sage-soft text-sage" : o.op === "delete" ? "bg-margin-soft text-margin line-through" : ""}>{o.text}</span>)}
          </div>
        </Card>)}
    </div>
  );
}

function DetailsPanel({ essay, onSaved, onDeleted }: { essay: any; onSaved: (e: any) => void; onDeleted: () => void }) {
  const [f, setF] = React.useState({ ...essay, word_limit: essay.word_limit ?? "" });
  const [msg, setMsg] = React.useState<string | null>(null);
  const { data: projects } = useFetch<any[]>("/projects");
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  const save = async () => {
    try {
      const e = await api(`/essays/${essay.id}`, { method: "PATCH", json: { title: f.title, category: f.category, essay_type: f.category === "personal_statement" ? "personal_statement" : "supplemental", institution: f.institution, prompt: f.prompt,
        word_limit: f.word_limit ? Number(f.word_limit) : null, intended_major: f.intended_major, context: f.context, research_notes: f.research_notes, project_id: f.project_id ? Number(f.project_id) : null, deadline: f.deadline || null, status: f.status } });
      onSaved(e); setMsg("Saved.");
    } catch (e: any) { setMsg(e.message); }
  };
  return (
    <Card className="space-y-4 p-5">
      <Field label="Title"><Input value={f.title} onChange={set("title")} /></Field>
      <div className="grid gap-3 min-[440px]:grid-cols-2">
        <Field label="Category"><Select value={f.category} onChange={set("category")}>{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
        <Field label="Status"><Select value={f.status} onChange={set("status")}>{["not_started", "drafting", "revising", "final", "submitted"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}</Select></Field>
        <Field label="Word limit"><Input type="number" value={f.word_limit} onChange={set("word_limit")} /></Field>
        <Field label="Deadline"><DateField value={f.deadline || ""} onChange={set("deadline")} /></Field>
      </div>
      <Field label="Institution"><Input value={f.institution} onChange={set("institution")} /></Field>
      <Field label="Prompt"><Textarea rows={3} value={f.prompt} onChange={set("prompt")} /></Field>
      <Field label="Intended major"><Input value={f.intended_major} onChange={set("intended_major")} /></Field>
      <Field label="Context for reviewer"><Textarea rows={2} value={f.context} onChange={set("context")} /></Field>
      <Field label="Verified research notes"><Textarea rows={3} value={f.research_notes} onChange={set("research_notes")} /></Field>
      <Field label="Application project"><Select value={f.project_id ?? ""} onChange={set("project_id")}><option value="">None</option>{(projects || []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</Select></Field>
      {msg && <p className="text-sm text-ink-2">{msg}</p>}
      <div className="flex justify-between"><Button onClick={save}>Save details</Button><Button variant="danger" onClick={async () => { if (await sure("Delete this essay?", "Delete the essay", "Its versions and reviews go with it. This can’t be undone.")) { await api(`/essays/${essay.id}`, { method: "DELETE" }); onDeleted(); } }}>Delete</Button></div>
    </Card>
  );
}

function StatsPanel({ essayId, locate }: { essayId: string; locate: (t: string) => boolean }) {
  const { data, error } = useFetch<any>(`/essays/${essayId}/stats`);
  if (!data) return <Spinner error={error} />;
  return (
    <div className="space-y-4 text-sm">
      <Card className="grid grid-cols-3 gap-3 p-4 text-center">
        {[["Words", data.word_count], ["Sentences", data.sentence_count], ["Paragraphs", data.paragraph_count], ["Avg sentence", `${data.avg_sentence_length}w`], ["Variation (sd)", data.sentence_length_sd], ["Reading ease", data.flesch_reading_ease ?? "—"]].map(([l, v]) => (
          <div key={l as string}><p className="font-display text-2xl">{v}</p><p className="text-[11px] text-ink-3">{l}</p></div>))}
      </Card>
      <p className="text-xs text-ink-3">Automated, model-free measurements. They describe the draft; they are not grades.</p>
      {data.cliches.length > 0 && <Card className="p-4"><p className="mb-2 font-semibold">Commonly overused phrases</p><div className="flex flex-wrap gap-1.5">{data.cliches.map((c: any, i: number) => <button key={i} onClick={() => locate(c.phrase)} className="rounded-full bg-ochre-soft px-2.5 py-1 text-xs text-ochre">{c.phrase}</button>)}</div><p className="mt-2 text-xs text-ink-3">Not errors — but worth checking whether your own words would be more precise.</p></Card>}
      {data.repeated_words.length > 0 && <Card className="p-4"><p className="mb-2 font-semibold">Frequently repeated words</p><p className="text-ink-2">{data.repeated_words.map((w: any) => `${w.word} ×${w.count}`).join(" · ")}</p></Card>}
      {data.repeated_sentence_openers.length > 0 && <Card className="p-4"><p className="mb-2 font-semibold">Repeated sentence openers</p><p className="text-ink-2">{data.repeated_sentence_openers.map((w: any) => `“${w.word}…” ×${w.count}`).join(" · ")}</p></Card>}
      {data.intensifiers.length > 0 && <Card className="p-4"><p className="mb-2 font-semibold">Intensifiers</p><p className="text-ink-2">{data.intensifiers.map((w: any) => `${w.word} ×${w.count}`).join(" · ")}</p></Card>}
      {data.mechanics.length > 0 && <Card className="p-4"><p className="mb-2 font-semibold">Possible mechanics issues</p><ul className="space-y-1">{data.mechanics.map((m: any, i: number) => <li key={i}><button className="text-left hover:underline" onClick={() => m.start != null && locate(m.text.trim())}>{m.issue}: <span className="font-mono text-xs">{m.text.trim() || "␣"}</span></button></li>)}</ul></Card>}
      <Card className="p-4"><p className="mb-2 font-semibold">Longest sentences</p><ul className="space-y-2">{data.longest_sentences.map((s: any, i: number) => <li key={i}><button onClick={() => locate(s.text)} className="text-left font-serif text-ink-2 hover:text-ink">{s.words} words — “{s.text.slice(0, 120)}{s.text.length > 120 ? "…" : ""}”</button></li>)}</ul></Card>
    </div>
  );
}
