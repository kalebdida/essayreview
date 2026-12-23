"use client";
import { Pencil, Plus } from "lucide-react";
import * as React from "react";
import { AnnotatedText } from "@/components/annotated-text";
import { useFetch } from "@/components/auth";
import { Browse, Find, Groups } from "@/components/browse";
import { Select } from "@/components/pick";
import { sure } from "@/components/questions";
import { AppShell } from "@/components/shell";
import { Button, ErrorNote, Field, Input, PageHeader, Spinner, Textarea } from "@/components/ui";
import { api, CATEGORY_LABELS } from "@/lib/api";

const empty = { title: "", text: "", category: "personal_statement", prompt: "", word_limit: null, institution: "", verification: "unverified", source: "", permission: "user_created", strengths: "", weaknesses: "", characteristics: "", principle_ids: [], published: false };
const MAY_SHOW: Record<string, string> = { user_created: "Written for MARGIN", permission_granted: "Its author allows it", public_domain: "Free for everyone", open_license: "Open license" };

/** One essay with the notes on it. A passage that is selected can get a note. */
function Read({ e, onEdit, onChange }: { e: any; onEdit: () => void; onChange: (e: any) => void }) {
  const [sel, setSel] = React.useState(""), [note, setNote] = React.useState(""), [kind, setKind] = React.useState("effective"), [err, setErr] = React.useState<string | null>(null);
  const add = async () => { setErr(null); try { onChange(await api(`/examples/${e.id}/annotations`, { method: "POST", json: { quote: sel, note, kind } })); setSel(""); setNote(""); } catch (x: any) { setErr(x.message); } };
  const words = e.text.split(/\s+/).length;
  return (
    <article>
      <p className="text-sm text-ink-3">{e.category !== "other" && CATEGORY_LABELS[e.category] ? `${CATEGORY_LABELS[e.category]}, ` : ""}{words} words. {e.published ? "Students can read it." : e.permission === "private_study" ? "Only you and MARGIN can read it." : "Not shown to students."}</p>
      <h2 className="mt-1 font-display text-3xl font-bold leading-tight">{e.title}</h2>
      {e.prompt && <p className="mt-3 text-base leading-relaxed text-ink-2">{e.prompt}</p>}
      <div className="mt-5 text-lg" onMouseUp={() => setSel(window.getSelection()?.toString().trim() || "")}><AnnotatedText text={e.text} annotations={e.annotations || []} /></div>
      {sel ? (
        <div className="sticky bottom-0 mt-4 animate-rise space-y-3 rounded-2xl bg-paper-2 p-5">
          <p className="line-clamp-2 font-serif text-lg italic">“{sel}”</p>
          <div className="grid gap-3 sm:grid-cols-[12rem_1fr]"><Select aria-label="Kind of note" className="!h-13" value={kind} onChange={(x) => setKind(x.target.value)}><option value="effective">This works</option><option value="ineffective">This doesn&rsquo;t</option><option value="neutral">A note</option></Select>
            <Input placeholder="Why?" value={note} onChange={(x) => setNote(x.target.value)} /></div>
          <Button size="sm" onClick={add}>Add the note</Button><ErrorNote error={err} />
        </div>) : <p className="mt-4 text-sm text-ink-3">Mark a passage with the mouse to write a note on it.</p>}
      {e.annotations?.length > 0 && <ul className="mt-6">{e.annotations.map((a: any) => (
        <li key={a.id} className="flex items-start justify-between gap-4 border-t border-rule/60 py-3 text-base"><span><span className={a.kind === "ineffective" ? "font-semibold text-margin" : "font-semibold text-sage"}>{a.kind === "ineffective" ? "Doesn’t work" : a.kind === "effective" ? "Works" : "Note"}</span> <span className="font-serif">“{a.quote.slice(0, 90)}{a.quote.length > 90 ? "…" : ""}”</span> {a.note}</span>
          <Button size="sm" variant="ghost" onClick={async () => { await api(`/examples/${e.id}/annotations/${a.id}`, { method: "DELETE" }); onChange(await api(`/examples/${e.id}`)); }}>Remove</Button></li>))}</ul>}
      <div className="mt-7"><Button variant="outline" onClick={onEdit}><Pencil size={20} /> Edit</Button></div>
    </article>);
}

function Edit({ start, onDone, onDeleted }: { start: any; onDone: (saved?: any) => void; onDeleted: () => void }) {
  const [edit, setEdit] = React.useState<any>(start), [err, setErr] = React.useState<string | null>(null);
  const set = (k: string) => (e: any) => setEdit({ ...edit, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const save = async () => {
    setErr(null);
    try { onDone(await api<any>(edit.id ? `/examples/${edit.id}` : "/examples", { method: edit.id ? "PUT" : "POST", json: { ...edit, word_limit: edit.word_limit ? Number(edit.word_limit) : null } })); } catch (e: any) { setErr(e.message); }
  };
  return (
    <div className="space-y-5">
      <Field label="Title"><Input value={edit.title} onChange={set("title")} /></Field>
      <Field label="Essay"><Textarea rows={12} className="!font-serif !text-lg" value={edit.text} onChange={set("text")} /></Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Kind"><Select value={edit.category} onChange={set("category")}>{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
        <Field label="Word limit"><Input type="number" value={edit.word_limit ?? ""} onChange={set("word_limit")} /></Field>
        <Field label="May it be shown?" hint="Only what may be shown can reach the students."><Select value={edit.permission} onChange={set("permission")}>{edit.permission === "private_study" && <option value="private_study">No, private study only</option>}{Object.entries(MAY_SHOW).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
        <Field label="Checked"><Select value={edit.verification} onChange={set("verification")}>{["unverified", "verified_author", "verified_source", "fictional"].map((p) => <option key={p} value={p}>{p.replace(/_/g, " ")}</option>)}</Select></Field>
      </div>
      <Field label="Prompt"><Textarea rows={2} value={edit.prompt} onChange={set("prompt")} /></Field>
      <Field label="What it does well"><Textarea rows={2} value={edit.strengths} onChange={set("strengths")} /></Field>
      <Field label="What it could do better"><Textarea rows={2} value={edit.weaknesses} onChange={set("weaknesses")} /></Field>
      <Field label="How it is built"><Textarea rows={2} value={edit.characteristics} onChange={set("characteristics")} /></Field>
      <div className="grid gap-4 sm:grid-cols-2"><Field label="College, if it is public"><Input value={edit.institution} onChange={set("institution")} /></Field><Field label="Where it comes from"><Input value={edit.source} onChange={set("source")} /></Field></div>
      <label className="flex items-center gap-3 text-lg"><input type="checkbox" checked={edit.published} onChange={set("published")} /> Show it to students</label>
      <ErrorNote error={err} />
      <div className="flex flex-wrap justify-between gap-3"><div className="flex gap-3"><Button onClick={save}>Save</Button><Button variant="ghost" onClick={() => onDone()}>Cancel</Button></div>
        {edit.id && <Button variant="danger" onClick={async () => { if (await sure("Delete this essay?", "Delete")) { await api(`/examples/${edit.id}`, { method: "DELETE" }); onDeleted(); } }}>Delete</Button>}</div>
    </div>);
}

export default function Examples() {
  const { data, reload } = useFetch<any[]>("/examples"), [now, setNow] = React.useState<any>(null), [editing, setEditing] = React.useState(false);
  const [q, setQ] = React.useState(""), late = React.useDeferredValue(q.trim().toLowerCase()), [group, setGroup] = React.useState("");
  const all = React.useMemo(() => data || [], [data]), seen = all.filter((e) => e.published), own = all.filter((e) => !e.published && e.permission !== "private_study"), study = all.filter((e) => e.permission === "private_study" && !e.published);
  const at = group || (seen.length ? "seen" : own.length ? "own" : "study"), rows = ({ seen, own, study } as Record<string, any[]>)[at].filter((e) => !late || `${e.title} ${e.excerpt} ${e.prompt} ${e.institution}`.toLowerCase().includes(late));
  const show = React.useCallback(async (e: any) => { setEditing(false); setNow(e ? await api(`/examples/${e.id}`) : null); }, []);
  return (
    <AppShell admin wide>
      <div className="mx-auto max-w-[1360px]">
        <PageHeader title="Example essays" actions={<Button onClick={() => { setNow({ ...empty }); setEditing(true); }}><Plus size={22} /> New example</Button>}>The accepted essays you sent taught MARGIN what works. They stay private: students only ever see essays that may be shown.</PageHeader>
        {!data ? <Spinner /> : (<>
          <Find value={q} onChange={setQ} placeholder="Search the first lines" className="max-w-2xl" />
          <Groups label="Which essays" className="mb-6 mt-4" value={at} onChange={(k) => { setGroup(k); show(null); }} groups={[{ key: "seen", label: "Shown to students", count: seen.length }, { key: "own", label: "Not shown yet", count: own.length }, { key: "study", label: "Studied in private", count: study.length }]} />
          <Browse rows={rows} id={(e) => e.id} open={now ? now.id ?? "new" : null} onOpen={show} name="Essay" turn={`${at} ${late}`} many={7}
            nothing={late ? "No essay starts like this." : at === "seen" ? "Students see no example essays yet. Add one that may be shown." : "Nothing here yet."}
            row={(e) => <><span className="line-clamp-2 font-serif text-xl leading-snug">{e.excerpt}</span><span className="mt-1.5 block text-base text-ink-3">{e.permission === "private_study" ? [e.category !== "other" && CATEGORY_LABELS[e.category], `${e.words} words`].filter(Boolean).join(", ") : e.title}</span></>}
            panel={now && (editing ? <Edit key={now.id ?? "new"} start={now} onDeleted={() => { setNow(null); reload(); }} onDone={(s) => { setEditing(false); if (s) { setNow(s); reload(); } else if (!now.id) setNow(null); }} /> : <Read e={now} onEdit={() => setEditing(true)} onChange={setNow} />)} />
        </>)}
      </div>
    </AppShell>
  );
}
