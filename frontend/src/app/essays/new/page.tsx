"use client";
import { AnimatePresence, motion } from "framer-motion";
import { FileUp } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { Suspense } from "react";
import { useFetch } from "@/components/auth";
import Link from "@/components/link";
import { AppShell } from "@/components/shell";
import { type Choice, Choices, Select } from "@/components/pick";
import { useWide } from "@/components/sheet";
import { Button, ErrorNote, Field, Fold, Input, PageHeader, Textarea } from "@/components/ui";
import { api, CATEGORY_LABELS, cn, countWords } from "@/lib/api";
import { paragraphsOf } from "@/lib/pasted";
import { DateField } from "@/components/date";

type Kind = "personal_statement" | "supplemental";
const KINDS: Choice<Kind>[] = [{ value: "personal_statement", label: "Personal statement", text: "Your main application essay: who you are and how you think." },
  { value: "supplemental", label: "Supplemental essay", text: "An answer to one college’s own question: why us, why this major, community, short answers." }];

function NewEssay() {
  const router = useRouter();
  const params = useSearchParams();
  const { data: projects } = useFetch<any[]>("/projects");
  const [type, setType] = React.useState<Kind>((params.get("type") as any) || "personal_statement"), wide = useWide();
  const [f, setF] = React.useState({ title: "", category: "personal_statement", institution: "", prompt: "", word_limit: "650", intended_major: "", context: "", research_notes: "", draft: "", project_id: params.get("project") || "", deadline: "" });
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  React.useEffect(() => { setF((x) => ({ ...x, category: type === "personal_statement" ? "personal_statement" : x.category === "personal_statement" ? "why_college" : x.category, word_limit: type === "personal_statement" ? "650" : x.word_limit === "650" ? "250" : x.word_limit })); }, [type]);

  const upload = async (file: File) => {
    const fd = new FormData(); fd.append("file", file);
    try {
      const r = await api<any>("/essays/upload-text", { method: "POST", body: fd });
      const read = new DOMParser().parseFromString(r.content_html, "text/html"); // the text itself, not its HTML: an apostrophe comes as &#x27;
      setF((x) => ({ ...x, draft: Array.from(read.querySelectorAll("p"), (p) => p.textContent).join("\n\n"), title: x.title || file.name.replace(/\.[^.]+$/, "") }));
      if (r.warnings?.length) setError(r.warnings.join(" "));
    } catch (e: any) { setError(e.message); }
  };
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const content_html = paragraphsOf(f.draft).map((p) => `<p>${esc(p)}</p>`).join("");
    try {
      const essay = await api<any>("/essays", { method: "POST", json: {
        title: f.title || (type === "supplemental" ? `${f.institution || "Supplemental"}: ${CATEGORY_LABELS[f.category]}` : "Personal statement"),
        essay_type: type, category: f.category, institution: f.institution, prompt: f.prompt, word_limit: f.word_limit ? Number(f.word_limit) : null,
        intended_major: f.intended_major, context: f.context, research_notes: f.research_notes, content_html, project_id: f.project_id ? Number(f.project_id) : null, deadline: f.deadline || null } });
      router.push(`/essays/${essay.id}`, { transitionTypes: ["forward"] });
    } catch (err: any) { setError(err.message); setBusy(false); }
  };
  const wc = countWords(f.draft), major = ["why_major", "why_college", "academic", "intellectual"].includes(f.category);
  return (
    <AppShell>
      <PageHeader title="What are you writing?">Paste what you have. Nothing written yet? <Link href="/write" className="font-semibold text-hi underline underline-offset-4">Let MARGIN ask you questions</Link> until there’s a draft.</PageHeader>
      <Choices label="What are you writing?" value={type} onChange={setType} items={KINDS} className="-mt-4 mb-8 md:grid-cols-2 md:gap-x-14 md:[&>*]:border-t-0" />
      <form onSubmit={submit} className="grid gap-x-12 gap-y-6 lg:grid-cols-[1.35fr_1fr]">
        <AnimatePresence initial={false}>{type === "supplemental" && (
          <motion.div key="school" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1, transitionEnd: { overflow: "visible" } }} exit={{ height: 0, opacity: 0, overflow: "hidden" }} transition={{ duration: 0.36, ease: [0.2, 0.8, 0.2, 1] }} style={{ overflow: "hidden" }} className="lg:col-span-2">
            <div className="grid gap-5 md:grid-cols-2">
              <Field label="Category"><Select value={f.category} onChange={set("category")}>{Object.entries(CATEGORY_LABELS).filter(([k]) => k !== "personal_statement").map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
              <Field label="University or institution"><Input value={f.institution} onChange={set("institution")} /></Field>
              <Field label="Exact prompt" hint="Paste it word for word. MARGIN checks your draft against everything it asks for." className={major ? "" : "md:col-span-2"}><Textarea rows={4} required value={f.prompt} onChange={set("prompt")} /></Field>
              {major && <Field label="Intended major"><Input value={f.intended_major} onChange={set("intended_major")} /></Field>}
            </div>
          </motion.div>)}</AnimatePresence>
        <div className="space-y-4">
          <div className="flex min-h-10 flex-wrap items-center justify-between gap-x-4 gap-y-1">
            <h2 className="font-display text-xl font-bold">Your draft</h2>
            <label className="focus-ring -mr-2 inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-xl px-2 text-base font-semibold text-hi transition hover:bg-hi-soft">
              <FileUp size={22} /> Open a file
              <input type="file" accept=".docx,.txt,.md,.pdf" className="sr-only" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
            </label>
          </div>
          <Textarea aria-label="Your draft" rows={wide ? 20 : 11} className="prose-essay !border-0 !bg-card/85 !px-5 !py-4 !text-[1.08rem]" value={f.draft} onChange={(e) => { setF({ ...f, draft: e.target.value }); }} placeholder="Paste your draft here, or leave this empty and write in the editor. Word, PDF and text files can be opened too." />
          <p className={cn("text-right text-sm tabular-nums transition-colors", f.word_limit && wc > Number(f.word_limit) ? "text-margin" : "text-ink-3")}>{wc}{f.word_limit ? ` of ${f.word_limit}` : ""} words</p>
          <ErrorNote error={error} />
        </div>
        <Fold open={wide} title="More about it" text="Title, word limit, deadline and what the reviewer should know. All optional.">
          <div className="space-y-5">
            <Field label="Title"><Input value={f.title} onChange={set("title")} placeholder={type === "supplemental" ? "e.g. Why us, Example University" : "e.g. The rice essay"} /></Field>
            <div className="grid grid-cols-2 gap-4">
              <Field label="Word limit"><Input type="number" inputMode="numeric" min={1} value={f.word_limit} onChange={set("word_limit")} /></Field>
              <Field label="Deadline"><DateField value={f.deadline} onChange={set("deadline")} /></Field>
            </div>
            {type === "personal_statement" && <Field label="Prompt"><Textarea rows={3} value={f.prompt} onChange={set("prompt")} placeholder="e.g. a Common App prompt, pasted exactly" /></Field>}
            {projects && projects.length > 0 && <Field label="Application project"><Select value={f.project_id} onChange={set("project_id")}><option value="">None</option>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</Select></Field>}
            <Field label="What should the reviewer know?" hint="What you want to say with it, and what worries you."><Textarea rows={3} value={f.context} onChange={set("context")} /></Field>
            {type === "supplemental" && <Field label="What you checked about the college" hint="Facts from its own pages, with links. MARGIN takes these as true and asks you to check every other claim about the college."><Textarea rows={4} value={f.research_notes} onChange={set("research_notes")} /></Field>}
          </div>
        </Fold>
        <Button type="submit" size="lg" className="h-14 w-full text-lg" disabled={busy}>{busy ? "Opening…" : "Open in workspace"}</Button>
      </form>
    </AppShell>
  );
}
export default function Page() { return <Suspense><NewEssay /></Suspense>; }
