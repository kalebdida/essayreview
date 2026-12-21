"use client";
import { FileUp } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { Suspense } from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Button, Card, ErrorNote, Field, Input, PageHeader, Select, Textarea } from "@/components/ui";
import { api, CATEGORY_LABELS, cn, countWords } from "@/lib/api";

function NewEssay() {
  const router = useRouter();
  const params = useSearchParams();
  const { data: projects } = useFetch<any[]>("/projects");
  const [type, setType] = React.useState<"personal_statement" | "supplemental">((params.get("type") as any) || "personal_statement");
  const [f, setF] = React.useState({ title: "", category: "personal_statement", institution: "", prompt: "", word_limit: "650", intended_major: "", context: "", research_notes: "", draft: "", project_id: params.get("project") || "", deadline: "" });
  const [html, setHtml] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  React.useEffect(() => { setF((x) => ({ ...x, category: type === "personal_statement" ? "personal_statement" : x.category === "personal_statement" ? "why_college" : x.category, word_limit: type === "personal_statement" ? "650" : x.word_limit === "650" ? "250" : x.word_limit })); }, [type]);

  const upload = async (file: File) => {
    const fd = new FormData(); fd.append("file", file);
    try {
      const r = await api<any>("/essays/upload-text", { method: "POST", body: fd });
      setHtml(r.content_html);
      setF((x) => ({ ...x, draft: r.content_html.replace(/<\/p>/g, "\n\n").replace(/<[^>]+>/g, "").trim(), title: x.title || file.name.replace(/\.[^.]+$/, "") }));
      if (r.warnings?.length) setError(r.warnings.join(" "));
    } catch (e: any) { setError(e.message); }
  };
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const content_html = html && f.draft === html.replace(/<\/p>/g, "\n\n").replace(/<[^>]+>/g, "").trim() ? html : f.draft.split(/\n\s*\n/).filter((p) => p.trim()).map((p) => `<p>${esc(p.trim())}</p>`).join("");
    try {
      const essay = await api<any>("/essays", { method: "POST", json: {
        title: f.title || (type === "supplemental" ? `${f.institution || "Supplemental"} — ${CATEGORY_LABELS[f.category]}` : "Personal statement"),
        essay_type: type, category: f.category, institution: f.institution, prompt: f.prompt, word_limit: f.word_limit ? Number(f.word_limit) : null,
        intended_major: f.intended_major, context: f.context, research_notes: f.research_notes, content_html, project_id: f.project_id ? Number(f.project_id) : null, deadline: f.deadline || null } });
      router.push(`/essays/${essay.id}`);
    } catch (err: any) { setError(err.message); setBusy(false); }
  };
  const wc = countWords(f.draft);
  return (
    <AppShell>
      <PageHeader eyebrow="New essay" title="What are you writing?" />
      <div className="mb-8 grid gap-4 sm:grid-cols-2">
        {([["personal_statement", "Personal statement", "Your main application essay — a reflective piece about who you are and how you think."], ["supplemental", "Supplemental essay", "A school-specific prompt: why us, why this major, community, short answers and more."]] as const).map(([k, t, d]) => (
          <button key={k} type="button" onClick={() => setType(k)} className={cn("rounded-2xl border p-5 text-left transition", type === k ? "border-ink bg-card shadow-sm" : "border-rule hover:border-ink-3")}>
            <p className="font-display text-xl">{t}</p><p className="mt-1 text-sm text-ink-2">{d}</p>
          </button>))}
      </div>
      <form onSubmit={submit} className="grid gap-8 lg:grid-cols-[1fr_1.3fr]">
        <Card className="space-y-5 p-6">
          <Field label="Title"><Input value={f.title} onChange={set("title")} placeholder={type === "supplemental" ? "e.g. Example University — Why us" : "e.g. The rice essay"} /></Field>
          {type === "supplemental" && (<>
            <Field label="Category"><Select value={f.category} onChange={set("category")}>{Object.entries(CATEGORY_LABELS).filter(([k]) => k !== "personal_statement").map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
            <Field label="University or institution"><Input value={f.institution} onChange={set("institution")} /></Field>
            <Field label="Exact prompt" hint="Paste it word-for-word; MARGIN decomposes it into requirements."><Textarea rows={4} required value={f.prompt} onChange={set("prompt")} /></Field>
            {["why_major", "why_college", "academic", "intellectual"].includes(f.category) && <Field label="Intended major"><Input value={f.intended_major} onChange={set("intended_major")} /></Field>}
            <Field label="Verified research notes (optional)" hint="Facts about the institution you've checked on its official pages, with links. MARGIN treats these as the only institutional facts and flags anything else for verification.">
              <Textarea rows={4} value={f.research_notes} onChange={set("research_notes")} /></Field>
          </>)}
          {type === "personal_statement" && <Field label="Prompt (optional)"><Textarea rows={3} value={f.prompt} onChange={set("prompt")} placeholder="e.g. a Common App prompt, pasted exactly" /></Field>}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Word limit"><Input type="number" min={1} value={f.word_limit} onChange={set("word_limit")} /></Field>
            <Field label="Deadline (optional)"><Input type="date" value={f.deadline} onChange={set("deadline")} /></Field>
          </div>
          {projects && projects.length > 0 && <Field label="Application project"><Select value={f.project_id} onChange={set("project_id")}><option value="">None</option>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</Select></Field>}
          <Field label="Context for the reviewer (optional)" hint="Anything a reader should know: what you're trying to convey, constraints, worries."><Textarea rows={3} value={f.context} onChange={set("context")} /></Field>
        </Card>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-[.12em] text-ink-2">Draft</span>
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-rule bg-card px-3 py-1.5 text-sm hover:border-ink-3">
              <FileUp size={14} /> Upload .docx / .txt / .md / .pdf
              <input type="file" accept=".docx,.txt,.md,.pdf" className="hidden" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
            </label>
          </div>
          <Textarea rows={20} className="prose-essay !text-lg" value={f.draft} onChange={(e) => { setF({ ...f, draft: e.target.value }); }} placeholder="Paste your draft here, or start with a blank page and write in the editor." />
          <p className={cn("text-right text-sm tabular-nums", f.word_limit && wc > Number(f.word_limit) ? "text-margin" : "text-ink-3")}>{wc}{f.word_limit ? ` / ${f.word_limit}` : ""} words</p>
          <ErrorNote error={error} />
          <Button type="submit" size="lg" className="w-full" disabled={busy}>{busy ? "Creating…" : "Open in workspace"}</Button>
        </div>
      </form>
    </AppShell>
  );
}
export default function Page() { return <Suspense><NewEssay /></Suspense>; }
