"use client";
import { Plus } from "lucide-react";
import * as React from "react";
import { AnnotatedText } from "@/components/annotated-text";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Select } from "@/components/pick";
import { Badge, Button, Card, ErrorNote, Field, Input, PageHeader, Textarea } from "@/components/ui";
import { api, CATEGORY_LABELS, cn } from "@/lib/api";
import { sure } from "@/components/questions";

const empty = { title: "", text: "", category: "personal_statement", prompt: "", word_limit: null, institution: "", verification: "unverified", source: "", permission: "user_created", strengths: "", weaknesses: "", characteristics: "", principle_ids: [], published: false };

export default function Examples() {
  const { data, reload } = useFetch<any[]>("/examples");
  const [edit, setEdit] = React.useState<any>(null);
  const [err, setErr] = React.useState<string | null>(null);
  const [sel, setSel] = React.useState(""); const [note, setNote] = React.useState(""); const [kind, setKind] = React.useState("effective");
  const open = async (id: number) => setEdit(await api(`/examples/${id}`));
  const save = async () => {
    setErr(null);
    try { const r = await api<any>(edit.id ? `/examples/${edit.id}` : "/examples", { method: edit.id ? "PUT" : "POST", json: { ...edit, word_limit: edit.word_limit ? Number(edit.word_limit) : null } }); setEdit(r); reload(); } catch (e: any) { setErr(e.message); }
  };
  const set = (k: string) => (e: any) => setEdit({ ...edit, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  return (
    <AppShell admin wide>
      <div className="mx-auto max-w-7xl">
        <PageHeader title="Example essays" actions={<Button onClick={() => setEdit({ ...empty })}><Plus size={15} /> New example</Button>}>Add essays only where you have permission. Highlight passages and explain why they work or don&rsquo;t.</PageHeader>
        <div className="grid gap-8 lg:grid-cols-[280px_1fr]">
          <div className="space-y-2">{(data || []).map((e) => (
            <button key={e.id} onClick={() => open(e.id)} className={cn("focus-ring block w-full rounded-xl p-3 text-left text-sm transition-colors", edit?.id === e.id ? "bg-paper-2" : "bg-card hover:bg-paper-2/60")}>
              <span className="font-medium">{e.title}</span><div className="mt-1 flex gap-1"><Badge tone={e.published ? "green" : "neutral"}>{e.published ? "published" : "draft"}</Badge><Badge>{e.permission.replace(/_/g, " ")}</Badge></div></button>))}</div>
          {edit && (
            <div className="grid gap-6 xl:grid-cols-2">
              <Card className="space-y-3 p-5">
                <Field label="Title"><Input value={edit.title} onChange={set("title")} /></Field>
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Category"><Select value={edit.category} onChange={set("category")}>{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
                  <Field label="Word limit"><Input type="number" value={edit.word_limit ?? ""} onChange={set("word_limit")} /></Field>
                  <Field label="Permission"><Select value={edit.permission} onChange={set("permission")}>{["user_created", "permission_granted", "public_domain", "open_license"].map((p) => <option key={p} value={p}>{p.replace(/_/g, " ")}</option>)}</Select></Field>
                  <Field label="Verification"><Select value={edit.verification} onChange={set("verification")}>{["unverified", "verified_author", "verified_source", "fictional"].map((p) => <option key={p} value={p}>{p.replace(/_/g, " ")}</option>)}</Select></Field>
                </div>
                <Field label="Original prompt"><Textarea rows={2} value={edit.prompt} onChange={set("prompt")} /></Field>
                <Field label="Institution (only if public and relevant)"><Input value={edit.institution} onChange={set("institution")} /></Field>
                <Field label="Essay text"><Textarea rows={10} className="font-serif" value={edit.text} onChange={set("text")} /></Field>
                <Field label="Strengths"><Textarea rows={2} value={edit.strengths} onChange={set("strengths")} /></Field>
                <Field label="Weaknesses"><Textarea rows={2} value={edit.weaknesses} onChange={set("weaknesses")} /></Field>
                <Field label="Narrative & structural characteristics"><Textarea rows={2} value={edit.characteristics} onChange={set("characteristics")} /></Field>
                <Field label="Source / attribution"><Input value={edit.source} onChange={set("source")} /></Field>
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={edit.published} onChange={set("published")} /> Published to students</label>
                <ErrorNote error={err} />
                <div className="flex justify-between"><Button onClick={save}>Save</Button>{edit.id && <Button variant="danger" onClick={async () => { if (await sure("Delete this essay?", "Delete")) { await api(`/examples/${edit.id}`, { method: "DELETE" }); setEdit(null); reload(); } }}>Delete</Button>}</div>
              </Card>
              {edit.id && (
                <Card className="space-y-4 p-5">
                  <h3 className="font-display text-xl">Annotations</h3>
                  <p className="text-xs text-ink-3">Select text in the essay below, then describe why it is effective or ineffective.</p>
                  <div onMouseUp={() => setSel(window.getSelection()?.toString() || "")} className="max-h-[50vh] overflow-y-auto rounded-xl bg-paper/60 p-4"><AnnotatedText text={edit.text} annotations={edit.annotations || []} /></div>
                  {sel && <p className="rounded-lg bg-paper-2 p-2 font-serif text-sm italic">“{sel}”</p>}
                  <Select aria-label="Kind of note" value={kind} onChange={(e) => setKind(e.target.value)}><option value="effective">Effective</option><option value="ineffective">Ineffective</option><option value="neutral">Note</option></Select>
                  <Textarea rows={2} placeholder="Why?" value={note} onChange={(e) => setNote(e.target.value)} />
                  <Button size="sm" disabled={!sel} onClick={async () => { try { setEdit(await api(`/examples/${edit.id}/annotations`, { method: "POST", json: { quote: sel, note, kind } })); setSel(""); setNote(""); } catch (e: any) { setErr(e.message); } }}>Add annotation</Button>
                  <ul className="space-y-2 text-sm">{(edit.annotations || []).map((a: any) => <li key={a.id} className="flex justify-between gap-2 border-t border-rule pt-2"><span><Badge tone={a.kind === "ineffective" ? "red" : "green"}>{a.kind}</Badge> “{a.quote.slice(0, 60)}” — {a.note}</span><button className="text-xs text-margin" onClick={async () => { await api(`/examples/${edit.id}/annotations/${a.id}`, { method: "DELETE" }); open(edit.id); }}>remove</button></li>)}</ul>
                </Card>)}
            </div>)}
        </div>
      </div>
    </AppShell>
  );
}
