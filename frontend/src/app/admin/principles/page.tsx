"use client";
import { Pencil, Plus } from "lucide-react";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import { Suspense } from "react";
import { useFetch } from "@/components/auth";
import { Browse, Find, Groups } from "@/components/browse";
import { Select } from "@/components/pick";
import { sure } from "@/components/questions";
import { AppShell } from "@/components/shell";
import { Button, ErrorNote, Field, Input, PageHeader, Spinner, Textarea } from "@/components/ui";
import { api, PARTS } from "@/lib/api";

const CONF = ["established_principle", "expert_opinion", "research_finding", "anecdotal_advice", "stylistic_preference", "contested"];
const STATES: Record<string, string> = { approved: "In use", draft: "Waiting for you", archived: "Put away" };
const empty = { name: "", category: "general", description: "", problem: "", guidance: "", good_example: "", weak_example: "", source_id: null, source_ref: "", source_label: "", related_ids: [], confidence: "stylistic_preference", status: "draft" };
const from = (c: any) => c.origin === "essays" ? c.source_label : c.origin === "manual" && !c.source_id ? "Written for MARGIN" : `${c.source_label || "A source"}${c.source_ref ? `, ${c.source_ref}` : ""}`;

/** One principle, to be read. */
function Read({ c, onEdit, onState }: { c: any; onEdit: () => void; onState: (s: string) => void }) {
  return (
    <article>
      <p className="text-sm text-ink-3">{PARTS[c.category] || "Everything else"}</p>
      <h2 className="mt-1 font-display text-3xl font-bold leading-tight">{c.name}</h2>
      {(c.problem || c.description) && <p className="mt-4 text-lg leading-relaxed text-ink-2">{c.problem || c.description}</p>}
      {c.guidance && <p className="mt-4 font-serif text-xl leading-relaxed">{c.guidance}</p>}
      {(c.weak_example || c.good_example) && <div className="mt-6 grid gap-5 sm:grid-cols-2">
        {c.weak_example && <p className="font-serif text-lg leading-relaxed text-ink-2"><span className="mb-1 block font-sans text-sm font-semibold text-margin">Weaker</span>{c.weak_example}</p>}
        {c.good_example && <p className="font-serif text-lg leading-relaxed"><span className="mb-1 block font-sans text-sm font-semibold text-sage">Stronger</span>{c.good_example}</p>}</div>}
      <p className="mt-6 text-base text-ink-3">{from(c)}</p>
      {c.evidence && <details className="mt-2 text-base"><summary className="focus-ring cursor-pointer rounded font-semibold text-hi">The passage it came from</summary><p className="mt-2 font-serif italic leading-relaxed text-ink-2">{c.evidence}</p><p className="mt-1 text-sm text-ink-3">Only you can see this.</p></details>}
      <div className="mt-7 flex flex-wrap gap-3">
        {c.status !== "approved" && <Button onClick={() => onState("approved")}>Use it in reviews</Button>}
        <Button variant="outline" onClick={onEdit}><Pencil size={20} /> Edit</Button>
        {c.status === "approved" && <Button variant="ghost" onClick={() => onState("archived")}>Stop using it</Button>}
      </div>
    </article>);
}

function Edit({ start, sources, onDone, onDeleted }: { start: any; sources: any[]; onDone: (saved?: any) => void; onDeleted: () => void }) {
  const [edit, setEdit] = React.useState<any>(start), [err, setErr] = React.useState<string | null>(null);
  const set = (k: string) => (e: any) => setEdit({ ...edit, [k]: e.target.value });
  const save = async () => {
    setErr(null);
    try { onDone(await api(edit.id ? `/principles/${edit.id}` : "/principles", { method: edit.id ? "PUT" : "POST", json: { ...edit, source_id: edit.source_id ? Number(edit.source_id) : null } })); } catch (e: any) { setErr(e.message); }
  };
  return (
    <div className="space-y-5">
      <Field label="Name"><Input value={edit.name} onChange={set("name")} /></Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Part of the essay"><Select value={edit.category} onChange={set("category")}>{Object.entries(PARTS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
        <Field label="State"><Select value={edit.status} onChange={set("status")}>{Object.entries(STATES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
      </div>
      <Field label="What usually goes wrong"><Textarea rows={2} value={edit.problem} onChange={set("problem")} /></Field>
      <Field label="What to do instead"><Textarea rows={4} value={edit.guidance} onChange={set("guidance")} /></Field>
      <Field label="In one sentence"><Textarea rows={2} value={edit.description} onChange={set("description")} /></Field>
      <div className="grid gap-4 sm:grid-cols-2"><Field label="Weaker example"><Textarea rows={3} value={edit.weak_example} onChange={set("weak_example")} /></Field><Field label="Stronger example"><Textarea rows={3} value={edit.good_example} onChange={set("good_example")} /></Field></div>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="From"><Select value={edit.source_id ?? ""} onChange={set("source_id")}><option value="">No file</option>{sources.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}</Select></Field>
        <Field label="Page or chapter"><Input value={edit.source_ref} onChange={set("source_ref")} placeholder="Ch. 3, p. 41" /></Field>
        <Field label="Source as students see it"><Input value={edit.source_label} onChange={set("source_label")} /></Field>
        <Field label="How sure it is"><Select value={edit.confidence} onChange={set("confidence")}>{CONF.map((c) => <option key={c} value={c}>{c.replace(/_/g, " ")}</option>)}</Select></Field>
      </div>
      <ErrorNote error={err} />
      <div className="flex flex-wrap justify-between gap-3"><div className="flex gap-3"><Button onClick={save}>Save</Button><Button variant="ghost" onClick={() => onDone()}>Cancel</Button></div>
        {edit.id && <Button variant="danger" onClick={async () => { if (await sure("Delete this principle?", "Delete")) { await api(`/principles/${edit.id}`, { method: "DELETE" }); onDeleted(); } }}>Delete</Button>}</div>
    </div>);
}

function Principles() {
  const params = useSearchParams(), { data, reload } = useFetch<any[]>("/principles"), { data: sources } = useFetch<any[]>("/knowledge/sources");
  const [status, setStatus] = React.useState(params.get("status") || ""), [source, setSource] = React.useState(params.get("source") || "");
  const [part, setPart] = React.useState(""), [q, setQ] = React.useState(""), late = React.useDeferredValue(q.trim().toLowerCase());
  const [open, setOpen] = React.useState<number | "new" | null>(null), [editing, setEditing] = React.useState(false);
  const all = React.useMemo(() => data || [], [data]), count = (s: string) => all.filter((c) => c.status === s).length;
  const state = status || (count("draft") ? "draft" : "approved"); // what waits for the owner comes first
  const found = React.useMemo(() => all.filter((c) => c.status === state && (!source || String(c.source_id) === source) && late.split(/\s+/).every((w) => `${c.name} ${c.problem} ${c.description} ${c.guidance} ${c.source_label}`.toLowerCase().includes(w))), [all, state, source, late]);
  const of = (c: any) => (PARTS[c.category] ? c.category : "general"), rows = part ? found.filter((c) => of(c) === part) : found;
  const now = open === "new" ? empty : all.find((c) => c.id === open);
  const show = React.useCallback((c: any) => { setEditing(false); setOpen(c?.id ?? null); }, []);
  return (
    <AppShell admin wide>
      <div className="mx-auto max-w-[1360px]">
        <PageHeader title="Principles" actions={<Button onClick={() => { setOpen("new"); setEditing(true); }}><Plus size={22} /> New principle</Button>}>The advice behind every review. Most of it was read from your books; what is in use reaches the students.</PageHeader>
        {!data ? <Spinner /> : (<>
          <div className="grid gap-4 md:grid-cols-[1.4fr_1fr]"><Find value={q} onChange={setQ} placeholder="Search all principles" />
            <Select aria-label="Source" className="!h-13" value={source} onChange={(e) => setSource(e.target.value)}><option value="">From every source</option>{(sources || []).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}</Select></div>
          <Groups label="State" className="mt-4" value={state} onChange={(k) => { setStatus(k); setPart(""); show(null); }} groups={Object.entries(STATES).map(([key, label]) => ({ key, label, count: count(key) }))} />
          <Groups label="Part of the essay" className="mb-6 mt-1 border-t border-rule/50 pt-2" value={part} onChange={(k) => { setPart(k); show(null); }}
            groups={[{ key: "", label: "Everything", count: found.length }, ...Object.entries(PARTS).map(([key, label]) => ({ key, label, count: found.filter((c) => of(c) === key).length })).filter((g) => g.count)]} />
          <Browse rows={rows} id={(c) => c.id} open={open} onOpen={show} name="Principle" turn={`${state} ${part} ${source} ${late}`} nothing="No principle like this."
            row={(c) => <><span className="block font-serif text-xl leading-snug">{c.name}</span><span className="mt-1 block text-sm text-ink-3">{from(c)}</span></>}
            panel={now && (editing ? <Edit key={String(open)} start={{ ...now }} sources={sources || []} onDeleted={() => { show(null); reload(); }} onDone={(s) => { setEditing(false); if (s) { reload(); setOpen(s.id); if (s.status) setStatus(s.status); } else if (open === "new") setOpen(null); }} />
              : <Read c={now} onEdit={() => setEditing(true)} onState={async (s) => { await api(`/principles/${now.id}`, { method: "PUT", json: { ...now, status: s } }); show(null); reload(); }} />)} />
        </>)}
      </div>
    </AppShell>
  );
}
export default function Page() { return <Suspense><Principles /></Suspense>; }
