"use client";
import { Plus } from "lucide-react";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import { Suspense } from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Select } from "@/components/pick";
import { Badge, Button, Card, ErrorNote, Field, Input, PageHeader, Spinner, Textarea } from "@/components/ui";
import { api, cn } from "@/lib/api";
import { sure } from "@/components/questions";

const CONF = ["established_principle", "expert_opinion", "research_finding", "anecdotal_advice", "stylistic_preference", "contested"];
const CATS = ["opening", "narrative", "specificity", "reflection", "authenticity", "character", "voice", "structure", "ending", "technical", "prompt_fulfillment", "institutional_fit", "concision", "subject", "process", "general"];
const ORIGIN: Record<string, string> = { manual: "written by a person", auto: "read automatically", essays: "counted across accepted essays" };
const empty = { name: "", category: "general", description: "", problem: "", guidance: "", good_example: "", weak_example: "", source_id: null, source_ref: "", source_label: "", related_ids: [], confidence: "stylistic_preference", status: "draft" };

function Principles() {
  const params = useSearchParams();
  const [status, setStatus] = React.useState(params.get("status") || "");
  const [q, setQ] = React.useState("");
  const [source, setSource] = React.useState(params.get("source") || "");
  const { data, reload } = useFetch<any[]>(`/principles?status=${status}&q=${encodeURIComponent(q)}${source ? `&source=${source}` : ""}`);
  const { data: sources } = useFetch<any[]>("/knowledge/sources");
  const [edit, setEdit] = React.useState<any>(null);
  const [err, setErr] = React.useState<string | null>(null);
  const save = async () => {
    setErr(null);
    try { await api(edit.id ? `/principles/${edit.id}` : "/principles", { method: edit.id ? "PUT" : "POST", json: { ...edit, source_id: edit.source_id ? Number(edit.source_id) : null } }); setEdit(null); reload(); } catch (e: any) { setErr(e.message); }
  };
  const set = (k: string) => (e: any) => setEdit({ ...edit, [k]: e.target.value });
  return (
    <AppShell admin>
      <PageHeader title="Principle Cards" actions={<Button onClick={() => setEdit({ ...empty })}><Plus size={15} /> New card</Button>}>The advice reviews draw on. Cards marked &ldquo;read automatically&rdquo; came from files you sent. Only approved cards are used in reviews and shown to students.</PageHeader>
      <div className="mb-5 flex flex-wrap gap-2"><Input className="max-w-xs" placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} />
        {["", "draft", "approved", "archived"].map((s) => <button key={s} onClick={() => setStatus(s)} className={cn("rounded-full px-3 py-1 text-sm", status === s ? "bg-hi text-paper" : "hover:bg-paper-2")}>{s || "all"}</button>)}
        <Select aria-label="Source" className="max-w-xs" value={source} onChange={(e) => setSource(e.target.value)}><option value="">Every source</option>{(sources || []).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}</Select></div>
      <div className="grid gap-8 lg:grid-cols-[1fr_1.1fr]">
        <div className="space-y-2">{!data ? <Spinner /> : data.map((c) => (
          <button key={c.id} onClick={() => setEdit({ ...c })} className={cn("focus-ring block w-full rounded-xl p-4 text-left transition-colors", edit?.id === c.id ? "bg-paper-2" : "bg-card hover:bg-paper-2/60")}>
            <div className="flex items-center justify-between gap-2"><span className="font-medium">{c.name}</span><Badge tone={c.status === "approved" ? "green" : c.status === "draft" ? "ochre" : "neutral"}>{c.status}</Badge></div>
            <p className="mt-1 text-xs text-ink-3">{c.category} · {c.confidence.replace(/_/g, " ")} · {ORIGIN[c.origin] || c.origin}</p></button>))}</div>
        {edit && (
          <Card className="space-y-3 p-6 lg:sticky lg:top-6 lg:self-start">
            <Field label="Principle name"><Input value={edit.name} onChange={set("name")} /></Field>
            <div className="grid grid-cols-3 gap-3">
              <Field label="Category"><Select value={edit.category} onChange={set("category")}>{CATS.map((c) => <option key={c}>{c}</option>)}</Select></Field>
              <Field label="Confidence"><Select value={edit.confidence} onChange={set("confidence")}>{CONF.map((c) => <option key={c} value={c}>{c.replace(/_/g, " ")}</option>)}</Select></Field>
              <Field label="Status"><Select value={edit.status} onChange={set("status")}>{["draft", "approved", "archived"].map((c) => <option key={c}>{c}</option>)}</Select></Field>
            </div>
            <Field label="Description"><Textarea rows={2} value={edit.description} onChange={set("description")} /></Field>
            <Field label="Common problem"><Textarea rows={2} value={edit.problem} onChange={set("problem")} /></Field>
            <Field label="Practical guidance"><Textarea rows={3} value={edit.guidance} onChange={set("guidance")} /></Field>
            <div className="grid grid-cols-2 gap-3"><Field label="Weak example"><Textarea rows={2} value={edit.weak_example} onChange={set("weak_example")} /></Field><Field label="Good example"><Textarea rows={2} value={edit.good_example} onChange={set("good_example")} /></Field></div>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Linked source"><Select value={edit.source_id ?? ""} onChange={set("source_id")}><option value="">None</option>{(sources || []).map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}</Select></Field>
              <Field label="Page / section"><Input value={edit.source_ref} onChange={set("source_ref")} placeholder="Ch. 3, p. 41" /></Field></div>
            {edit.evidence && <p className="rounded-xl bg-paper-2/60 p-3 text-sm text-ink-2"><span className="block text-xs font-semibold text-ink-3">Passage it came from (never shown to students)</span><span className="font-serif italic">{edit.evidence}</span></p>}
            <Field label="Source label"><Input value={edit.source_label} onChange={set("source_label")} /></Field>
            <Field label="Related principles" hint="Click to toggle">
              <div className="flex flex-wrap gap-1">{(data || []).filter((c) => c.id !== edit.id).map((c) => (
                <button type="button" key={c.id} onClick={() => setEdit({ ...edit, related_ids: edit.related_ids.includes(c.id) ? edit.related_ids.filter((x: number) => x !== c.id) : [...edit.related_ids, c.id] })}
                  className={cn("rounded-full border px-2 py-0.5 text-xs", edit.related_ids.includes(c.id) ? "border-hi bg-hi text-paper" : "border-rule")}>{c.name}</button>))}</div></Field>
            <ErrorNote error={err} />
            <div className="flex justify-between"><div className="flex gap-2"><Button onClick={save}>Save</Button><Button variant="ghost" onClick={() => setEdit(null)}>Close</Button></div>
              {edit.id && <Button variant="danger" onClick={async () => { if (await sure("Delete this card?", "Delete")) { await api(`/principles/${edit.id}`, { method: "DELETE" }); setEdit(null); reload(); } }}>Delete</Button>}</div>
          </Card>)}
      </div>
    </AppShell>
  );
}
export default function Page() { return <Suspense><Principles /></Suspense>; }
