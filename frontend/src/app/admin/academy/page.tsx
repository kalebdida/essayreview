"use client";
import { Plus } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Button, Card, ErrorNote, Field, Input, PageHeader, Textarea } from "@/components/ui";
import { api, cn } from "@/lib/api";
import { sure } from "@/components/questions";

const lines = (a: any[]) => (a || []).map((x) => (typeof x === "string" ? x : JSON.stringify(x))).join("\n");

export default function AcademyAdmin() {
  const { data, reload } = useFetch<any[]>("/academy");
  const [edit, setEdit] = React.useState<any>(null);
  const [err, setErr] = React.useState<string | null>(null);
  const open = async (slug: string) => { const m = await api<any>(`/academy/${slug}`); setEdit({ ...m, quiz_json: JSON.stringify(m.quiz_full || [], null, 1), examples_json: JSON.stringify(m.examples || [], null, 1), mistakes_t: lines(m.mistakes), exercises_t: lines(m.exercises), reading_t: lines(m.reading), isNew: false }); };
  const save = async () => {
    setErr(null);
    try {
      const body = { slug: edit.slug, track: edit.track, title: edit.title, summary: edit.summary, body_md: edit.body_md, order: Number(edit.order) || 0, published: edit.published,
        quiz: JSON.parse(edit.quiz_json || "[]"), examples: JSON.parse(edit.examples_json || "[]"), mistakes: edit.mistakes_t.split("\n").filter(Boolean), exercises: edit.exercises_t.split("\n").filter(Boolean), reading: edit.reading_t.split("\n").filter(Boolean) };
      await api(edit.isNew ? "/academy" : `/academy/${edit.slug}`, { method: edit.isNew ? "POST" : "PUT", json: body }); reload(); setEdit({ ...edit, isNew: false });
    } catch (e: any) { setErr(e instanceof SyntaxError ? "Quiz/examples must be valid JSON." : e.message); }
  };
  const set = (k: string) => (e: any) => setEdit({ ...edit, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  return (
    <AppShell admin wide>
      <div className="mx-auto max-w-7xl">
        <PageHeader title="Academy content" actions={<Button onClick={() => setEdit({ slug: "", track: "Writing Techniques", title: "", summary: "", body_md: "", order: 99, published: false, quiz_json: "[]", examples_json: "[]", mistakes_t: "", exercises_t: "", reading_t: "", isNew: true })}><Plus size={15} /> New module</Button>} />
        <div className="grid gap-8 lg:grid-cols-[300px_1fr]">
          <div className="max-h-[75vh] space-y-1 overflow-y-auto">{(data || []).map((m) => <button key={m.slug} onClick={() => open(m.slug)} className={cn("block w-full rounded-lg px-3 py-2 text-left text-sm", edit?.slug === m.slug ? "bg-hi text-paper" : "hover:bg-paper-2")}><span className="block text-[11px] opacity-60">{m.track}</span>{m.title}{!m.published && " (draft)"}</button>)}</div>
          {edit && (
            <Card className="space-y-3 p-6">
              <div className="grid grid-cols-3 gap-3"><Field label="Slug"><Input value={edit.slug} onChange={set("slug")} disabled={!edit.isNew} /></Field><Field label="Track"><Input value={edit.track} onChange={set("track")} /></Field><Field label="Order"><Input type="number" value={edit.order} onChange={set("order")} /></Field></div>
              <Field label="Title"><Input value={edit.title} onChange={set("title")} /></Field>
              <Field label="Summary"><Input value={edit.summary} onChange={set("summary")} /></Field>
              <Field label="Lesson body (Markdown: ## headings, **bold**, - lists)"><Textarea rows={12} className="font-mono text-xs" value={edit.body_md} onChange={set("body_md")} /></Field>
              <div className="grid gap-3 md:grid-cols-2">
                <Field label="Common mistakes (one per line)"><Textarea rows={4} value={edit.mistakes_t} onChange={set("mistakes_t")} /></Field>
                <Field label="Exercises (one per line)"><Textarea rows={4} value={edit.exercises_t} onChange={set("exercises_t")} /></Field>
                <Field label='Examples JSON [{"weak","strong","note"}]'><Textarea rows={5} className="font-mono text-xs" value={edit.examples_json} onChange={set("examples_json")} /></Field>
                <Field label='Quiz JSON [{"q","options":[],"answer":0,"explanation"}]'><Textarea rows={5} className="font-mono text-xs" value={edit.quiz_json} onChange={set("quiz_json")} /></Field>
              </div>
              <Field label="Suggested reading (one per line; only verified sources)"><Textarea rows={3} value={edit.reading_t} onChange={set("reading_t")} /></Field>
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={edit.published} onChange={set("published")} /> Published</label>
              <ErrorNote error={err} />
              <div className="flex justify-between"><Button onClick={save}>Save module</Button>{!edit.isNew && <Button variant="danger" onClick={async () => { if (await sure("Delete this module?", "Delete")) { await api(`/academy/${edit.slug}`, { method: "DELETE" }); setEdit(null); reload(); } }}>Delete</Button>}</div>
            </Card>)}
        </div>
      </div>
    </AppShell>
  );
}
