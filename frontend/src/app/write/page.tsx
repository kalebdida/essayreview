"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, FileText, Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { type Row, Slipped } from "@/components/guide/on-desk";
import { type Task, TaskForm } from "@/components/guide/task";
import { bringAlong } from "@/components/guide/try";
import Link from "@/components/link";
import { sure } from "@/components/questions";
import { Sheet } from "@/components/sheet";
import { AppShell } from "@/components/shell";
import { Button, ErrorNote, Spinner, useTab } from "@/components/ui";
import { api } from "@/lib/api";

type Kind = { id: string; name: string; line: string; limit: number };
const PENS = ["#ffe14d", "#ff6fae", "#7cc4ff", "#5fe8b5", "#ffa34d", "#b9a6ff"];

export default function Write() {
  const { data, reload } = useFetch<{ kinds: Kind[]; guides: Row[] }>("/guides"), router = useRouter();
  const [kind, setKind] = React.useState<Kind | null>(null), [busy, setBusy] = React.useState(false), [error, setError] = React.useState<string | null>(null);
  useTab("Write");
  const begin = async (k: Kind, t: Task) => {
    setBusy(true); setError(null);
    try { const g = await api<{ id: number }>("/guides", { method: "POST", json: { kind: k.id, ...t } }); if (k === main) await bringAlong(g.id); router.push(`/write/${g.id}`, { transitionTypes: ["forward"] }); }
    catch (e: any) { setError(e.message); setBusy(false); }
  };
  const close = React.useCallback(() => setKind(null), []);
  const main = data?.kinds[0], open = data?.guides ?? [];
  return (
    <AppShell>
      <div className="grid items-center gap-x-14 gap-y-8 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <div className="animate-rise">
          <h1 className="font-display text-[2.6rem] font-bold leading-[1.03] tracking-[-.025em] md:text-[4rem]">From a blank page to <span className="hl-under">your own draft</span></h1>
          <p className="mt-5 max-w-[48ch] text-xl leading-relaxed text-ink-2">MARGIN asks, you answer in a line or two. Your answers become slips of paper, the slips become parts, and the parts become an essay. Every word in it is yours.</p>
          <div className="mt-7 flex flex-wrap items-center gap-3">
            {main && <Button size="lg" disabled={busy} onClick={() => begin(main, { institution: "", prompt: "", word_limit: main.limit })}>{busy && !kind ? "One moment" : <>Start my personal statement <ArrowRight size={24} /></>}</Button>}
            <Button asChild variant="outline" size="lg"><Link href="/essays/new"><FileText size={23} /> I already have a draft</Link></Button></div>
          {!kind && <ErrorNote error={error} />}
        </div>
        <Falling />
      </div>
      {!data ? <div className="mt-14"><Spinner /></div> : (<>
        {open.length > 0 && (
          <section className="mt-16">
            <h2 className="font-display text-3xl font-bold">Go on where you stopped</h2>
            <div className="stagger mt-6 grid items-start gap-x-8 gap-y-7 sm:grid-cols-2 lg:grid-cols-3">{open.map((r) => (
              <div key={r.id} className="group relative">
                <Link href={`/write/${r.id}`} className="block"><Slipped r={r} /></Link>
                <button type="button" aria-label={`Delete: ${r.subject || r.name}`} onClick={async () => { if (await sure("Delete this for good?", "Delete it", "Your answers and slips go with it. An essay that you’ve made from it stays.")) { await api(`/guides/${r.id}`, { method: "DELETE" }); reload(); } }}
                  className="focus-ring absolute right-2 top-2 rounded-full p-2.5 text-[#4a5078] transition-opacity hover:bg-[#ffd3e6] focus-visible:opacity-100 md:opacity-0 md:group-hover:opacity-100"><Trash2 size={19} /></button>
              </div>))}</div>
          </section>)}
        <section className="mt-16">
          <h2 className="font-display text-3xl font-bold">Or answer another question</h2>
          <p className="mt-2 text-lg text-ink-2">Every kind has its own questions, because every kind wants something else from you.</p>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{data.kinds.slice(1).map((x, i) => (
            <button key={x.id} type="button" onClick={() => { setError(null); setKind(x); }} style={{ "--pen": PENS[i % PENS.length] } as React.CSSProperties} className="surface lift pane focus-ring flex min-h-40 flex-col rounded-2xl border border-rule/60 p-6 text-left">
              <span className="font-display text-2xl font-bold leading-tight">{x.name}</span>
              <span className="mt-2 text-lg leading-snug text-ink-2">{x.line}</span></button>))}</div>
        </section></>)}
      <Sheet open={!!kind} close={close} label={kind?.name ?? ""} high>
        {kind && <div className="overflow-y-auto px-6 pb-7 pt-4 md:pt-7">
          <p className="mb-1 font-display text-3xl font-bold leading-tight">{kind.name}</p>
          <p className="mb-5 text-lg leading-snug text-ink-2">{kind.line}</p>
          <TaskForm kind={kind.id} start={{ institution: "", prompt: "", word_limit: kind.limit }} label="Start" busy={busy} onDone={(t) => begin(kind, t)} /><ErrorNote error={error} /></div>}
      </Sheet>
    </AppShell>);
}

const SHOWN: [string, string, string][] = [
  ["What can your hands do without you?", "Tie my sister’s laces while she’s running.", "-3deg"],
  ["Which sentence can you still hear?", "“You’re early. Sit.”", "2.4deg"],
  ["What are you bad at and do anyway?", "Singing in the stairwell. It echoes, so I sound like four bad singers.", "-1.4deg"],
];
/** What will happen, in small: a question, and an answer that falls onto the water as a slip of paper. */
function Falling() {
  const [n, setN] = React.useState(0);
  React.useEffect(() => { const t = setTimeout(() => setN(n + 1), n === 0 ? 500 : 2600); return () => clearTimeout(t); }, [n]);
  const seen = [n, n - 1, n - 2].filter((x) => x > 0);
  return (
    <div aria-hidden className="relative mx-auto h-72 w-full max-w-md max-lg:hidden">
      <AnimatePresence>{seen.map((x, i) => { const [q, a, r] = SHOWN[x % SHOWN.length]; return (
        <motion.div key={x} className="absolute inset-x-4 top-4" initial={{ y: -90, opacity: 0, rotate: 8 }} animate={{ y: i * 78, scale: 1 - i * 0.07, opacity: 1 - i * 0.28, rotate: 0 }} exit={{ y: 230, opacity: 0, scale: 0.7 }} transition={{ type: "spring", stiffness: 120, damping: 17 }} style={{ zIndex: 5 - i }}>
          <div className="slip px-6 pb-7 pt-4" style={{ "--lie": r } as React.CSSProperties}><span className="q block text-sm font-medium">{q}</span><span className="mt-1 block text-xl leading-snug">{a}</span></div></motion.div>); })}</AnimatePresence>
    </div>);
}
