"use client";
import CharacterCount from "@tiptap/extension-character-count";
import Highlight from "@tiptap/extension-highlight";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Bold, Check, Download, Heading2, History, Italic, ListChecks, Loader2, Pencil, Quote, Redo2, Save, Sparkles, Undo2, X } from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import * as React from "react";
import { missing } from "@/components/three/missing";
import { useAuth, useFetch, useLiveReview } from "@/components/auth";
import { useDraft } from "@/components/draft";
import { notice } from "@/components/notice";
import { findRange, OpenNotes, Revise } from "@/components/revise";
import { AnswerQuestion } from "@/components/second-look";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Badge, Button, Card, ErrorNote, Field, Input, PriorityBadge, Select, Spinner, Textarea, useTab } from "@/components/ui";
import { useAi } from "@/components/ai";
import { api, CATEGORY_LABELS, cn, countWords, fmtDate } from "@/lib/api";
import { paragraphsOf, tidy } from "@/lib/pasted";

const ReadingScene = dynamic(() => import("@/components/three/reading-scene").catch(missing), { ssr: false });

type Tab = "review" | "suggestions" | "history" | "details" | "stats";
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
  const [wc, setWc] = React.useState(0);
  React.useEffect(() => { draft.onSaved = (e) => setEssay((x: any) => x && { ...x, content_text: e.content_text, word_count: e.word_count }); return () => { draft.onSaved = () => {}; }; }, [draft, setEssay]);

  const editor = useEditor({
    immediatelyRender: false,
    extensions: [StarterKit.configure({ heading: { levels: [2, 3] } }), Highlight, CharacterCount, OpenNotes],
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
    // Not Tiptap's focus(): on phones it selects once more a frame later, over a cursor that was moved meanwhile, and the next word would replace the passage.
    editor.view.focus(); editor.chain().setTextSelection(r).scrollIntoView().run();
    return true;
  };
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

  if (loadError && !essay) return <NotHere error={loadError} to="/essays">My essays</NotHere>;
  if (!essay || !modes) return <AppShell><Spinner /></AppShell>;
  const limit = essay.word_limit as number | null;
  const pct = limit ? Math.min(100, (wc / limit) * 100) : 0;
  return (
    <AppShell wide>
      <div className="mx-auto grid max-w-[1400px] gap-8 xl:grid-cols-[minmax(0,1fr)_420px]">
        <div className="min-w-0">
          <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-xs font-semibold text-margin">{CATEGORY_LABELS[essay.category]}{essay.institution ? ` · ${essay.institution}` : ""}</p>
              <h1 className="mt-1 truncate font-display text-3xl tracking-tight">{essay.title}</h1>
            </div>
            <div className="flex items-center gap-2 text-xs text-ink-3">
              <span aria-live="polite">{draft.state === "saving" ? "Saving…" : draft.state === "waiting" ? "Unsaved changes" : draft.state === "failed" ? <span className="font-semibold text-margin">Not saved yet</span> : "All changes saved"}</span>
              <Button size="sm" variant="outline" onClick={async () => { if (!(await flush())) return; const label = prompt("Name this version (optional)") ?? ""; await api(`/essays/${id}/versions`, { method: "POST", json: { label } }); setTab("history"); }}><Save size={14} /> Save version</Button>
              <Button size="sm" variant="ghost" asChild><a href={`/api/essays/${id}/export?fmt=docx`} onClick={async (e) => { if (draft.text === null) return; e.preventDefault(); const { href } = e.currentTarget; if (await flush()) window.location.href = href; }}><Download size={14} /> .docx</a></Button>
            </div>
          </div>
          {essay.prompt && <details className="mb-4 rounded-xl border border-rule bg-card px-4 py-3 text-sm"><summary className="cursor-pointer font-semibold text-ink-2">Prompt</summary><p className="mt-2 font-serif text-base text-ink-2">{essay.prompt}</p></details>}
          <Card className="overflow-hidden">
            <div className="flex flex-wrap items-center gap-1 border-b border-rule bg-paper/60 px-3 py-2">
              {[[Bold, () => editor?.chain().focus().toggleBold().run(), "Bold"], [Italic, () => editor?.chain().focus().toggleItalic().run(), "Italic"],
                [Heading2, () => editor?.chain().focus().toggleHeading({ level: 2 }).run(), "Heading"], [Quote, () => editor?.chain().focus().toggleBlockquote().run(), "Quote"],
                [Undo2, () => editor?.chain().focus().undo().run(), "Undo"], [Redo2, () => editor?.chain().focus().redo().run(), "Redo"]].map(([I, fn, l]: any) => (
                <button key={l} aria-label={l} title={l} onClick={fn} className="focus-ring rounded-md p-2 text-ink-2 hover:bg-paper-2 hover:text-ink"><I size={15} /></button>))}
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

        <aside className="xl:sticky xl:top-[88px] xl:h-[calc(100vh-6.5rem)] xl:overflow-y-auto">
          <div className="glass mb-4 flex flex-wrap gap-1 rounded-full border border-rule/70 p-1 text-sm" role="tablist">
            {([["review", "Review"], ["suggestions", "Suggestions"], ["history", "History"], ["details", "Details"], ["stats", "Stats"]] as [Tab, string][]).map(([k, l]) => (
              <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={cn("relative flex-1 rounded-full px-1 py-1.5 text-[13px] font-semibold transition-colors sm:px-3 sm:text-sm", tab === k ? "text-paper" : "text-ink-2 hover:text-ink")}>
                {tab === k && <motion.span layoutId="ws-tab" className="absolute inset-0 rounded-full bg-hi" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
                <span className="relative">{l}</span>
              </button>))}
          </div>
          <AnimatePresence mode="wait">
          <motion.div key={tab} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.25 }}>
          {tab === "review" && <ReviewPanel essayId={id} essay={essay} modes={modes.modes} model={modes.model} beforeRun={flush} onDone={refreshUser}
            todo={(last) => <Revise key={last} essayId={id} editor={editor} saved={draft.state === "saved"} locate={locate} ready={flush} onEssay={(e, v) => { take(e); locate(v); }} onSuggestions={() => setTab("suggestions")} />} />}
          {tab === "suggestions" && <SuggestionsPanel essayId={id} locate={locate} beforeAct={flush} onApplied={take} />}
          {tab === "history" && <HistoryPanel essayId={id} onRestore={(e) => { take(e); setEssay(e); }} beforeRestore={flush} />}
          {tab === "details" && <DetailsPanel essay={essay} onSaved={setEssay} onDeleted={() => { draft.drop(); router.push("/essays"); }} />}
          {tab === "stats" && <StatsPanel essayId={id} key={essay.content_text?.length} locate={locate} />}
          </motion.div>
          </AnimatePresence>
        </aside>
      </div>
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
    setError(null);
    if (!(await beforeRun())) { setError(NOT_SAVED); return; }
    try { setReview(await api(`/essays/${essayId}/reviews`, { method: "POST", json: { mode } })); } catch (e: any) { setError(e.message); }
  };
  // The model reads the draft while the student is still choosing, so the first notes come sooner.
  React.useEffect(() => { const t = setTimeout(() => api("/reviews/warm-up", { method: "POST", json: { essay_id: +essayId, mode } }).catch(() => {}), 500); return () => clearTimeout(t); }, [essayId, mode]);
  const ai = useAi();
  const m = modes.find((x) => x.key === mode);
  const running = review && ["queued", "running"].includes(review.status);
  const last = past?.find((r) => r.status === "completed")?.id;
  const soFar = ["weaknesses", "line_comments", "corrections", "strengths"].reduce((n, k) => n + (review?.result?.[k]?.length || 0), 0);
  return (
    <div className="space-y-4">
      <Card className="space-y-4 p-5">
        <div role="radiogroup" aria-label="Review mode">
          <p className="mb-2 text-[13px] font-semibold text-ink-2">Choose a lens</p>
          <div className="grid grid-cols-2 gap-1.5">
            {modes.map((x) => {
              const off = (x.needs_prompt && !essay.prompt) || running, on = mode === x.key;
              return (
                <button key={x.key} role="radio" aria-checked={on} disabled={off} onClick={() => setMode(x.key)} title={x.needs_prompt && !essay.prompt ? "Add the essay prompt in Details first" : x.description}
                  className={cn("relative rounded-xl border px-3 py-2 text-left text-[13px] font-semibold leading-tight transition-all active:scale-[.97] disabled:opacity-40", on ? "border-hi text-paper" : "border-rule/70 bg-paper/40 text-ink-2 hover:border-hi/50 hover:text-ink")}>
                  {on && <motion.span layoutId="mode-pill" className="absolute inset-0 rounded-[11px] bg-hi" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
                  <span className="relative">{x.label.replace(/ Review$/, "")}</span>
                </button>);
            })}
          </div>
        </div>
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
                  <motion.span key={soFar} initial={{ y: -8, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="inline-block tabular-nums">{soFar}</motion.span> {soFar === 1 ? "note is" : "notes are"} ready. Start reading →</Link>
              </motion.div>)}</AnimatePresence>
            <p className="mt-2 text-xs text-ink-3">{ai && !ai.hosted && "The model runs on local hardware, so a full review takes a couple of minutes. "}Notes appear as they are written. You can keep editing; the review uses the draft as it was when you started.</p>
            <Button size="sm" variant="ghost" className="mt-2" onClick={async () => { await api(`/reviews/${review.id}/cancel`, { method: "POST" }); setReview(await api(`/reviews/${review.id}`)); reload(); }}><X size={14} /> Cancel</Button>
          </div>
        ) : <><Button className="w-full" onClick={run}><Sparkles size={15} /> Run {m?.label}</Button>
          {ai?.hosted && <p className="text-xs leading-relaxed text-ink-3">Your draft is sent to {ai.by}, which runs the AI model for MARGIN, when you press Run. <Link href="/privacy" className="underline underline-offset-4 hover:text-ink">What happens to it</Link></p>}</>}
        {review?.status === "failed" && <ErrorNote error={review.error} />}
        {review?.status === "completed" && <Link href={`/reviews/${review.id}`} className="block rounded-xl bg-hi p-4 text-sm text-paper transition hover:-translate-y-0.5"><span className="font-semibold">Review complete →</span> <span className="text-paper/70">Open the full report. Line-level suggestions are in the Suggestions tab.</span></Link>}
      </Card>
      {last && todo(last)}
      <div>
        <p className="mb-2 text-xs font-semibold text-ink-3">Past reviews</p>
        {(past || []).length === 0 ? <p className="text-sm text-ink-3">None yet.</p> : (
          <ul className="space-y-1.5">{past!.map((r) => (
            <li key={r.id}><Link href={`/reviews/${r.id}`} className="flex items-center justify-between rounded-lg border border-rule/70 bg-card/70 px-3 py-2 text-sm transition hover:translate-x-0.5 hover:border-hi/50">
              <span className="capitalize">{r.mode.replace(/_/g, " ")}</span><span className="text-xs text-ink-3">{r.status === "completed" ? fmtDate(r.created_at) : r.status}</span></Link></li>))}</ul>)}
      </div>
    </div>
  );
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
        <Card key={s.id} className={cn("p-4 text-sm", s.status === "stale" && "opacity-60")}>
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2"><PriorityBadge p={s.priority} /><Badge>{s.kind}</Badge></div>
            <span className="text-[11px] capitalize text-ink-3">{s.mode.replace(/_/g, " ")}</span>
          </div>
          <button className="block w-full text-left" onClick={() => { if (!locate(s.original)) setMsg("That passage is no longer in your draft."); }}>
            <p className="border-l-2 border-ochre pl-3 font-serif text-[15px] text-ink-2 hover:text-ink">“{s.original}”</p>
          </button>
          <p className="mt-2 leading-relaxed">{s.reason}</p>
          {s.suggested && editing !== s.id && <p className="mt-2 border-l-2 border-sage pl-3 font-serif text-[15px] text-sage">→ {s.suggested}</p>}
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
        </Card>))}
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
        <li key={v.id} className={cn("flex items-center gap-3 rounded-lg border bg-card px-3 py-2 text-sm", sel.includes(v.id) ? "border-ink" : "border-rule")}>
          <input type="checkbox" aria-label={`Select version ${v.id}`} checked={sel.includes(v.id)} onChange={() => setSel(sel.includes(v.id) ? sel.filter((x) => x !== v.id) : [...sel.slice(-1), v.id])} />
          <div className="min-w-0 flex-1"><p className="truncate">{v.label || (v.source === "autosave" ? "Autosave" : "Version")} <span className="text-ink-3">#{v.id}</span></p><p className="text-xs text-ink-3">{new Date(v.created_at).toLocaleString()} · {v.word_count} words · {v.source.replace("_", " ")}</p></div>
          <button className="text-xs text-margin hover:underline" onClick={async () => { if (!confirm("Restore this version? Your current text will be saved as a version first.")) return; if (!(await beforeRestore())) { notice("action", { text: NOT_SAVED }); return; } onRestore(await api(`/essays/${essayId}/versions/${v.id}/restore`, { method: "POST" })); reload(); }}>Restore</button>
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
      <div className="grid grid-cols-2 gap-3">
        <Field label="Category"><Select value={f.category} onChange={set("category")}>{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
        <Field label="Status"><Select value={f.status} onChange={set("status")}>{["not_started", "drafting", "revising", "final", "submitted"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}</Select></Field>
        <Field label="Word limit"><Input type="number" value={f.word_limit} onChange={set("word_limit")} /></Field>
        <Field label="Deadline"><Input type="date" value={f.deadline || ""} onChange={set("deadline")} /></Field>
      </div>
      <Field label="Institution"><Input value={f.institution} onChange={set("institution")} /></Field>
      <Field label="Prompt"><Textarea rows={3} value={f.prompt} onChange={set("prompt")} /></Field>
      <Field label="Intended major"><Input value={f.intended_major} onChange={set("intended_major")} /></Field>
      <Field label="Context for reviewer"><Textarea rows={2} value={f.context} onChange={set("context")} /></Field>
      <Field label="Verified research notes"><Textarea rows={3} value={f.research_notes} onChange={set("research_notes")} /></Field>
      <Field label="Application project"><Select value={f.project_id ?? ""} onChange={set("project_id")}><option value="">None</option>{(projects || []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</Select></Field>
      {msg && <p className="text-sm text-ink-2">{msg}</p>}
      <div className="flex justify-between"><Button onClick={save}>Save details</Button><Button variant="danger" onClick={async () => { if (confirm("Delete this essay and all its versions and reviews? This cannot be undone.")) { await api(`/essays/${essay.id}`, { method: "DELETE" }); onDeleted(); } }}>Delete</Button></div>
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
