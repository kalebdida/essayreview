"use client";
import { AnimatePresence, motion } from "framer-motion";
import { BookOpen, Download, FileCheck2, RotateCcw, Trash2 } from "lucide-react";
import Link from "@/components/link";
import * as React from "react";
import { INKS } from "@/components/ask-books";
import { useFetch, usePoll } from "@/components/auth";
import { useSome } from "@/components/browse";
import { FillBar } from "@/components/motion";
import { AppShell } from "@/components/shell";
import { Button, Card, Empty, ErrorNote, PageHeader, Spinner } from "@/components/ui";
import { api, CATEGORY_LABELS, cn } from "@/lib/api";
import { sure } from "@/components/questions";
import { useCalm } from "@/lib/calm";

type Kind = "reading" | "essays";
type Sent = { key: number; name: string; state: "queued" | "sending" | "done" | "problem"; notes: string[] };
type Source = { id: number; title: string; author: string; filename: string; pages: number | null; partial: boolean; warnings: string[]; lessons: number; drafts: number; state: "waiting" | "working" | "done" | "failed"; percent: number; message: string };
type EssayRow = { id: number; title: string; filename: string; words: number; category: string; published: boolean; techniques: number; state: "waiting" | "done" | "failed"; message: string };
type Inbox = { sources: Source[]; essays: EssayRow[]; essay_lessons: { name: string; label: string }[]; min_essays: number; ai_waiting: boolean; limits: { max_mb: number; extensions: string[]; ocr: boolean }; passages: number; library_parts: number };

const FIRST = 12; // essays shown before "Show all"
let nextKey = 1;

function DropPanel({ kind, title, children, color, icon: Icon, accept, onFiles }: { kind: Kind; title: string; children: React.ReactNode; color: string; icon: any; accept: string; onFiles: (f: File[]) => void }) {
  const [over, setOver] = React.useState(false);
  const input = React.useRef<HTMLInputElement>(null);
  return (
    <motion.div animate={{ scale: over ? 1.015 : 1, rotate: over ? -0.4 : 0 }} transition={{ type: "spring", stiffness: 320, damping: 22 }}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setOver(false); }}
      onDrop={(e) => { e.preventDefault(); setOver(false); onFiles(Array.from(e.dataTransfer.files)); }}
      className="flex flex-col rounded-3xl border-2 border-dashed bg-card/80 p-6 transition-colors md:p-8" style={{ borderColor: over ? color : "#2c3672", background: over ? `${color}1f` : undefined }}>
      <motion.span animate={{ y: over ? -6 : 0 }} className="flex h-12 w-12 items-center justify-center rounded-2xl" style={{ background: color, color: "#0e1433" }}><Icon size={26} strokeWidth={2.2} /></motion.span>
      <h2 className="mt-5 font-display text-2xl font-bold">{title}</h2>
      <div className="mt-2 flex-1 text-base leading-relaxed text-ink-2">{children}</div>
      <Button type="button" className="mt-6 self-start" style={{ background: color }} onClick={() => input.current?.click()}>{over ? "Let go to send" : "Choose files"}</Button>
      <input ref={input} type="file" multiple accept={accept} className="sr-only" tabIndex={-1} aria-label={title} data-testid={`drop-${kind}`}
        onChange={(e) => { onFiles(Array.from(e.target.files || [])); e.target.value = ""; }} />
    </motion.div>
  );
}

/** A book on the shelf. Its spine fills with highlighter from the bottom as it is read. */
function Spine({ s, on, onClick, i }: { s: Source; on: boolean; onClick: () => void; i: number }) {
  const reduce = useCalm();
  const ink = s.state === "failed" ? "#5b628f" : INKS[s.id % INKS.length];
  const height = 168 + ((s.id * 37) % 5) * 13, width = Math.min(74, 40 + Math.round(Math.sqrt(s.pages || 20)));
  const label = <span className="absolute inset-0 flex items-center justify-center overflow-hidden px-1 py-3 [writing-mode:vertical-rl]"><span className="line-clamp-2 max-h-full rotate-180 text-center font-display text-base font-bold leading-tight">{s.title}</span></span>;
  return (
    <motion.button layout onClick={onClick} aria-pressed={on} initial={reduce ? false : { y: -60, opacity: 0, rotate: 5 }} animate={{ y: on ? -14 : 0, opacity: 1, rotate: 0 }}
      whileHover={{ y: -14 }} exit={{ y: 40, opacity: 0 }} transition={{ type: "spring", stiffness: 260, damping: 20, delay: reduce ? 0 : Math.min(i, 12) * 0.04 }}
      className="focus-ring relative shrink-0 overflow-hidden rounded-t-md rounded-b-sm border-x border-t" style={{ height, width, borderColor: ink, background: "#151c45", color: ink }}>
      {label}<span className="sr-only">{s.message}</span>
      <motion.span aria-hidden className="absolute inset-x-0 bottom-0 overflow-hidden" style={{ background: ink, color: "#0e1433" }} initial={false} animate={{ height: `${s.percent}%` }} transition={{ duration: 0.9, ease: [0.2, 0.8, 0.2, 1] }}>
        <span className="absolute inset-x-0 bottom-0 block" style={{ height }}>{label}</span>
      </motion.span>
    </motion.button>
  );
}

function SourcePanel({ s, reload, close }: { s: Source; reload: () => void; close: () => void }) {
  const [err, setErr] = React.useState<string | null>(null);
  const act = async (f: () => Promise<any>) => { setErr(null); try { await f(); reload(); } catch (e: any) { setErr(e.message); } };
  return (
    <motion.div key={s.id} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.25 }}>
      <Card className="mt-4 p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0"><h3 className="font-display text-2xl font-bold">{s.title}</h3>
            <p className="text-base text-ink-3">{[s.author, s.pages && `${s.pages} pages`, s.filename].filter(Boolean).join(", ")}</p></div>
          <div className="flex gap-2">
            {(s.state === "failed" || s.state === "done") && <Button size="sm" variant="outline" onClick={() => act(() => api(`/supply/sources/${s.id}/read`, { method: "POST" }))}><RotateCcw size={18} /> {s.state === "failed" ? "Try again" : "Read again"}</Button>}
            <Button size="sm" variant="danger" onClick={async () => { if (await sure(`Remove “${s.title}”?`, "Remove", "Everything MARGIN learned from it goes with it.")) act(async () => { await api(`/knowledge/sources/${s.id}`, { method: "DELETE" }); close(); }); }}><Trash2 size={18} /> Remove</Button>
          </div>
        </div>
        <p className={cn("mt-3 text-lg", s.state === "failed" ? "text-margin" : "text-ink-2")}>{s.message}</p>
        {s.partial && s.warnings.map((w) => <p key={w} className="mt-1 text-base text-ochre">{w}</p>)}
        <p className="mt-4 flex flex-wrap gap-x-6 gap-y-1 text-lg">
          <Link className="font-semibold text-hi underline-offset-4 hover:underline" href={`/admin/principles?source=${s.id}`}>{s.lessons} {s.lessons === 1 ? "principle" : "principles"} in use{s.drafts > 0 && `, ${s.drafts} held back`}</Link>
          <Link className="text-ink-2 underline-offset-4 hover:underline" href={`/admin/knowledge/${s.id}`}>Rights and details</Link></p>
        <ErrorNote error={err} />
      </Card>
    </motion.div>
  );
}

export default function Supply() {
  const { data, error, reload } = useFetch<Inbox>("/supply");
  const [sent, setSent] = React.useState<Sent[]>([]);
  const [mayShow, setMayShow] = React.useState(false);
  const [open, setOpen] = React.useState<number | null>(null);
  const [all, setAll] = React.useState(false);
  const queue = React.useRef<{ key: number; file: File; kind: Kind; mayShow: boolean }[]>([]);
  const running = React.useRef(false);
  const busy = !!data && (data.sources.some((s) => s.state === "working" || s.state === "waiting") || data.essays.some((e) => e.state === "waiting"));
  usePoll(reload, busy);

  const patch = (key: number, p: Partial<Sent>) => setSent((l) => l.map((x) => (x.key === key ? { ...x, ...p } : x)));
  const drain = async () => {
    if (running.current) return;
    running.current = true;
    for (let j = queue.current.shift(); j; j = queue.current.shift()) {
      patch(j.key, { state: "sending" });
      try {
        const fd = new FormData(); fd.append("file", j.file); fd.append("kind", j.kind); fd.append("may_show", String(j.mayShow));
        const { results } = await api<{ results: { file: string; ok: boolean; essays?: number; message: string }[] }>("/supply", { method: "POST", body: fd });
        const one = results.length === 1;
        const notes = results.filter((r) => r.message).map((r) => (one ? r.message : `${r.file}: ${r.message}`));
        const essays = results.reduce((n, r) => n + (r.essays || 0), 0);
        if (j.kind === "essays" && essays) notes.unshift(`${essays} ${essays === 1 ? "essay" : "essays"} added.`);
        else if (!one) notes.unshift(`${results.filter((r) => r.ok).length} of ${results.length} files added.`);
        patch(j.key, { state: results.some((r) => r.ok) ? "done" : "problem", notes });
      } catch (e: any) { patch(j.key, { state: "problem", notes: [e.message] }); }
      reload();
    }
    running.current = false;
  };
  const send = (kind: Kind) => (files: File[]) => {
    const max = (data?.limits.max_mb || 100) * 1024 * 1024;
    const items = files.map((file) => ({ key: nextKey++, file, kind, mayShow }));
    setSent((l) => [...items.map((i) => ({ key: i.key, name: i.file.name, state: i.file.size > max ? "problem" as const : "queued" as const, notes: i.file.size > max ? [`Larger than ${data?.limits.max_mb} MB.`] : [] })), ...l].slice(0, 60));
    queue.current.push(...items.filter((i) => i.file.size <= max));
    drain();
  };
  const chosen = data?.sources.find((s) => s.id === open);
  const failed = data?.sources.filter((s) => s.state === "failed") || [];
  const accept = data?.limits.extensions.join(",") || "";
  const shared = useSome(data?.essay_lessons ?? [], 6), studied = data?.essays.filter((e) => e.state === "done").length || 0;

  return (
    <AppShell admin>
      <PageHeader title="Send files">Drop them as they are. MARGIN opens each file, works out what it is, reads it to the end and starts using what it learns in reviews.</PageHeader>
      <ErrorNote error={error} />
      <div className="grid gap-5 md:grid-cols-2">
        <DropPanel kind="reading" title="Books and articles" color="#ffe14d" icon={BookOpen} accept={accept} onFiles={send("reading")}>
          PDF, EPUB, Word, saved web pages, plain text, photos of pages, or a ZIP of many. Up to {data?.limits.max_mb ?? 100} MB each.
          {data && !data.limits.ocr && <span className="mt-2 block text-ochre">Scanned pages can&rsquo;t be read on this server because text recognition isn&rsquo;t installed.</span>}
        </DropPanel>
        <DropPanel kind="essays" title="Accepted essays" color="#5fe8b5" icon={FileCheck2} accept={accept} onFiles={send("essays")}>
          One per file, or many in one file under headings like &ldquo;Essay 1&rdquo;. Names in labels, emails and phone numbers are removed.
          <label className="mt-4 flex cursor-pointer items-start gap-2.5 text-ink"><input type="checkbox" className="mt-1 h-4 w-4 accent-[#5fe8b5]" checked={mayShow} onChange={(e) => setMayShow(e.target.checked)} />
            <span>Each writer has agreed that students may read their essay here.<span className="block text-sm text-ink-3">Leave this off and the essays stay private: MARGIN learns from how they&rsquo;re built, and no student ever sees them.</span></span></label>
        </DropPanel>
      </div>

      <AnimatePresence initial={false}>
        {sent.length > 0 && (
          <motion.ul initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} className="mt-5 overflow-hidden rounded-2xl border border-rule/70 bg-card/80" aria-live="polite">
            {sent.map((s) => (
              <motion.li layout key={s.key} initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} className="border-b border-rule/60 px-5 py-3 text-base last:border-0">
                <div className="flex items-center justify-between gap-4"><span className="truncate font-medium">{s.name}</span>
                  <span className={cn("flex shrink-0 items-center gap-2 text-sm font-semibold", s.state === "done" ? "text-sage" : s.state === "problem" ? "text-margin" : "text-ink-3")}>
                    {s.state === "sending" && <Spinner />}{{ queued: "In line", sending: "Sending", done: "Received", problem: "Not added" }[s.state]}</span></div>
                {s.notes.map((n, i) => <p key={i} className="mt-0.5 text-sm text-ink-2">{n}</p>)}
              </motion.li>))}
          </motion.ul>)}
      </AnimatePresence>

      <section className="mt-14">
        <h2 className="font-display text-2xl font-bold">Your shelf{!!data?.sources.length && <span className="ml-2.5 tabular-nums text-ink-3">{data.sources.length}</span>}</h2>
        {!data ? <div className="mt-4"><Spinner /></div> : !data.sources.length ? <div className="mt-4"><Empty title="Nothing here yet">Each book or article you send stands here and fills with color as it&rsquo;s read.</Empty></div> : (<>
          <p className="mt-1 text-base text-ink-2">{data.ai_waiting && busy ? "Everything here is stored in full. MARGIN starts reading as soon as its AI is connected." : busy ? "Color shows how far each one has been read. Reading pauses whenever a student is waiting for a review." : "Everything here has been read."} Choose one to see what came out of it.</p>
          <div className="mt-6 overflow-x-auto pt-5"><div className="flex min-w-max items-end gap-1.5 border-b-[10px] border-rule px-3"><AnimatePresence>{data.sources.map((s, i) => <Spine key={s.id} s={s} i={i} on={open === s.id} onClick={() => setOpen(open === s.id ? null : s.id)} />)}</AnimatePresence></div></div>
          <AnimatePresence mode="wait">{chosen && <SourcePanel s={chosen} reload={reload} close={() => setOpen(null)} />}</AnimatePresence>
          {failed.filter((s) => s.id !== open).map((s) => <button key={s.id} onClick={() => setOpen(s.id)} className="focus-ring mt-3 block w-full rounded-xl border border-margin/40 bg-margin-soft px-4 py-3 text-left text-base"><span className="font-semibold text-margin">{s.title}</span> <span className="text-ink-2">{s.message}</span></button>)}
        </>)}
      </section>

      <section className="mt-14">
        <h2 className="font-display text-2xl font-bold">Accepted essays{!!data?.essays.length && <span className="ml-2.5 tabular-nums text-ink-3">{data.essays.length}</span>}</h2>
        {!data ? null : !data.essays.length ? <p className="mt-2 max-w-xl text-base text-ink-2">None yet. Once at least {data.min_essays} of them use the same technique, it becomes a principle for reviews, with the real count beside it.</p> : (
          <div className="mt-4 grid gap-6 lg:grid-cols-[1.3fr_1fr]">
            <div className="min-w-0"><ul className="divide-y divide-rule/60 overflow-hidden rounded-2xl border border-rule/70 bg-card/80 text-lg">
              {data.essays.slice(0, all ? undefined : FIRST).map((e) => (
                <li key={e.id} className="flex items-center justify-between gap-4 px-5 py-3">
                  <div className="min-w-0"><p className="truncate font-semibold">{e.title}</p><p className="truncate text-base text-ink-3">{[`${e.words} words`, e.category !== "other" && CATEGORY_LABELS[e.category]?.toLowerCase(), `from ${e.filename}`].filter(Boolean).join(", ")}</p>{e.message && <p className="text-base text-ochre">{e.message}</p>}</div>
                  <div className="flex shrink-0 items-center gap-3 text-base font-semibold">
                    {e.state === "waiting" ? <span className="text-ink-3">Waiting to be read</span> : e.state === "failed" ? <button className="text-margin underline" onClick={async () => { await api(`/supply/essays/${e.id}/study`, { method: "POST" }); reload(); }}>Try again</button> : e.techniques > 0 && <span className="text-sage">{e.techniques} {e.techniques === 1 ? "technique" : "techniques"}</span>}
                    <span className={e.published ? "text-hi" : "text-ink-3"}>{e.published ? "Students can read it" : "Private"}</span></div>
                </li>))}
            </ul>
              {data.essays.length > FIRST && <Button size="sm" variant="outline" className="mt-3" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show all ${data.essays.length} essays`}</Button>}</div>
            <Card className="h-fit p-6 md:p-7"><h3 className="font-display text-2xl font-bold">What they have in common</h3>
              {data.essay_lessons.length ? <ul className="mt-4 space-y-4">{shared.some.map((l) => { const [n, of] = (l.label.match(/\d+/g) ?? []).map(Number); return <li key={l.name}><p className="flex justify-between gap-4 text-lg leading-snug"><span className="font-semibold">{l.name}</span>{of > 0 && <span className="shrink-0 tabular-nums text-ink-3">{n} of {of}</span>}</p>{of > 0 && <FillBar className="mt-1.5 !h-2.5" value={n / of} color="bg-sage" />}</li>; })}</ul>
                : <p className="mt-2 text-base text-ink-2">{studied} read so far. A technique appears here once {data.min_essays} essays share it.</p>}
              {shared.more}<Link href="/admin/examples" className="mt-5 inline-block text-lg font-semibold text-hi underline-offset-4 hover:underline">Open the essays</Link></Card>
          </div>)}
      </section>

      {!!data?.library_parts && (
        <motion.section initial={{ opacity: 0, y: 18 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ duration: 0.5 }} className="mt-14 rounded-3xl border border-rule/70 bg-card/80 p-6 md:p-8">
          <h2 className="font-display text-2xl font-bold">Take it all with you</h2>
          <p className="mt-2 max-w-2xl text-base leading-relaxed text-ink-2">Save your books, articles, accepted essays and every principle MARGIN found in them. Drop the saved file into either box above on another server and nothing has to be read again.</p>
          <p className="mt-2 max-w-2xl text-base leading-relaxed text-ink-3">It contains the original texts, so keep it private.</p>
          <div className="mt-5 flex flex-wrap gap-2">
            {Array.from({ length: data.library_parts }, (_, i) => (
              <a key={i} href={`/api/supply/library?part=${i + 1}`} download className="focus-ring inline-flex items-center gap-2 rounded-full bg-hi px-5 py-2.5 text-base font-bold text-paper transition hover:-translate-y-0.5">
                <Download size={20} /> {data.library_parts > 1 ? `Save part ${i + 1} of ${data.library_parts}` : "Save everything"}</a>))}
          </div>
        </motion.section>)}
    </AppShell>
  );
}
