"use client";
import { Link2, Plus, RefreshCw, Upload } from "lucide-react";
import Link from "@/components/link";
import * as React from "react";
import { useFetch, usePoll } from "@/components/auth";
import { Groups, useSome } from "@/components/browse";
import { AppShell } from "@/components/shell";
import { Select } from "@/components/pick";
import { Badge, Button, Card, Empty, ErrorNote, Field, Input, PageHeader, Spinner, Textarea, WideTable } from "@/components/ui";
import { MetaFields, RIGHTS, sourceTone as tone } from "@/components/knowledge-meta";
import { api } from "@/lib/api";

const blank = { title: "", author: "", publication: "", publication_date: "", source_url: "", rights: "user_created", categories: "", tags: "", visibility: "shared", notes: "" };

export default function Knowledge() {
  const { data, reload } = useFetch<any[]>("/knowledge/sources");
  const { data: caps } = useFetch<any>("/knowledge/capabilities");
  const [mode, setMode] = React.useState<"file" | "url">("file");
  const [m, setM] = React.useState<any>(blank);
  const [file, setFile] = React.useState<File | null>(null);
  const [ocr, setOcr] = React.useState(false);
  const [perm, setPerm] = React.useState(false);
  const [err, setErr] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false), [adding, setAdding] = React.useState(false), form = adding || data?.length === 0;
  const set = (k: string, v: any) => setM({ ...m, [k]: v });
  const few = useSome(data ?? [], 12);
  usePoll(reload, !!data?.some((s) => ["pending", "processing"].includes(s.status)), 2000);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(null); setBusy(true);
    try {
      if (mode === "file") {
        if (!file) throw new Error("Choose a file.");
        const fd = new FormData(); fd.append("file", file); Object.entries(m).forEach(([k, v]) => fd.append(k, String(v))); fd.append("use_ocr", String(ocr));
        await api("/knowledge/sources", { method: "POST", body: fd });
      } else {
        await api("/knowledge/sources/url", { method: "POST", json: { ...m, url: m.source_url, permission_confirmed: perm } });
      }
      setM(blank); setFile(null); setPerm(false); setAdding(false); reload();
    } catch (x: any) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <AppShell admin>
      <PageHeader title="Knowledge base" actions={!form && <Button onClick={() => setAdding(true)}><Plus size={22} /> Add one by hand</Button>}>
        Everything that MARGIN looks things up in. Most of it comes in by itself when you <Link href="/admin/supply" className="font-semibold text-hi underline-offset-4 hover:underline">send files</Link>.
      </PageHeader>
      {form && <Card className="mb-10 animate-rise p-6 md:p-7">
        <Groups label="Where it comes from" className="mb-5" value={mode} onChange={(k) => setMode(k as "file" | "url")} groups={[{ key: "file", label: "A file", count: "" }, { key: "url", label: "An article on the web", count: "" }]} />
        <form onSubmit={submit} className="space-y-5">
          {mode === "file" ? (
            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-rule px-6 py-10 text-center hover:border-ink-3"
              onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) { setFile(f); if (!m.title) set("title", f.name.replace(/\.[^.]+$/, "")); } }}>
              <Upload className="text-ink-3" /><p className="mt-2 font-medium">{file ? file.name : "Drop a file or click to choose"}</p>
              <p className="text-xs text-ink-3">{caps ? `${caps.allowed_extensions.join(", ")}, up to ${caps.max_upload_mb} MB` : ""}</p>
              <input type="file" className="hidden" accept={caps?.allowed_extensions.join(",")} onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFile(f); if (!m.title) set("title", f.name.replace(/\.[^.]+$/, "")); } }} />
            </label>
          ) : <p className="flex items-center gap-2 text-sm text-ink-2"><Link2 size={20} /> Fetches one public HTML article page. Respects robots.txt; no crawling; paywalled or login-protected pages are refused.</p>}
          <MetaFields m={m} set={set} />
          {mode === "file" && <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={ocr} onChange={(e) => setOcr(e.target.checked)} disabled={!caps?.ocr_available} /> Use local OCR for scanned pages {caps && !caps.ocr_available && <span className="text-ink-3">(tesseract not installed)</span>}</label>}
          {mode === "url" && <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={perm} onChange={(e) => setPerm(e.target.checked)} /> I confirm I have permission to use this article in MARGIN (purchase or public availability alone does not grant permission for a commercial product).</label>}
          <p className="text-xs text-ink-3">Choose usage rights honestly. Private research is never shown to students; reference-only sources inform reviews but their excerpts are hidden.</p>
          <ErrorNote error={err} />
          <div className="flex flex-wrap gap-3"><Button type="submit" disabled={busy}>{busy ? "Uploading…" : "Add to knowledge base"}</Button>{!!data?.length && <Button type="button" variant="ghost" onClick={() => setAdding(false)}>Cancel</Button>}</div>
        </form>
      </Card>}
      {!data ? <Spinner /> : !data.length ? <Empty title="No sources yet">Your first upload will appear here with live processing status.</Empty> : (
        <WideTable label="Sources">
          <thead><tr><th>Source</th><th>Status</th><th>Passages</th></tr></thead>
          <tbody>{few.some.map((s) => (
            <tr key={s.id} className="align-top">
              <td className="py-4"><Link href={`/admin/knowledge/${s.id}`} className="focus-ring rounded text-lg font-semibold leading-snug hover:text-hi">{s.title}</Link><p className="text-base text-ink-3">{[s.author || s.filename, s.page_count && `${s.page_count} pages`].filter(Boolean).join(", ")}. {RIGHTS[s.rights]}.</p>
                {s.warnings?.length > 0 && <p className="mt-1 text-base text-ochre">{s.warnings.length === 1 ? "1 note" : `${s.warnings.length} notes`} on how it was read</p>}{s.error && <p className="mt-1 text-base text-margin">{s.error}</p>}</td>
              <td className="py-3"><Badge tone={tone(s.status)}>{s.status}</Badge>{["pending", "processing"].includes(s.status) && <div className="mt-1 w-28"><div className="h-1 rounded-full bg-paper-2"><div className="h-1 rounded-full bg-margin transition-all" style={{ width: `${s.progress}%` }} /></div><p className="mt-0.5 text-xs text-ink-3">{s.stage}</p></div>}{s.ocr_used && <Badge className="ml-1">OCR</Badge>}</td>
              <td className="py-4 tabular-nums">{s.chunk_count.toLocaleString()}</td>
            </tr>))}</tbody></WideTable>)}
      {few.more}
      {!!data?.length && <p className="mt-8 flex flex-wrap items-center gap-x-4 text-base text-ink-3">Answers from the library look wrong or old? <Button variant="ghost" onClick={async () => { await api("/knowledge/reindex", { method: "POST" }); reload(); }}><RefreshCw size={20} /> Index everything again</Button></p>}
    </AppShell>
  );
}
