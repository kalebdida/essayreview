"use client";
import { Link2, RefreshCw, Upload } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, Empty, ErrorNote, Field, Input, PageHeader, Select, Spinner, Textarea } from "@/components/ui";
import { MetaFields, RIGHTS, sourceTone as tone } from "@/components/knowledge-meta";
import { api, cn } from "@/lib/api";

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
  const [busy, setBusy] = React.useState(false);
  const set = (k: string, v: any) => setM({ ...m, [k]: v });
  React.useEffect(() => { if (data?.some((s) => ["pending", "processing"].includes(s.status))) { const t = setTimeout(reload, 1500); return () => clearTimeout(t); } }, [data, reload]);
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
      setM(blank); setFile(null); setPerm(false); reload();
    } catch (x: any) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <AppShell admin>
      <PageHeader eyebrow="Administration" title="Knowledge base" actions={<Button variant="outline" onClick={async () => { await api("/knowledge/reindex", { method: "POST" }); reload(); }}><RefreshCw size={14} /> Re-index all</Button>}>
        Upload writing guides, articles and excerpts you have the right to use. Text is extracted, chunked, embedded locally and indexed automatically.
      </PageHeader>
      <Card className="mb-10 p-6">
        <div className="mb-5 flex gap-1 text-sm">{(["file", "url"] as const).map((k) => <button key={k} onClick={() => setMode(k)} className={cn("rounded-full px-4 py-1.5", mode === k ? "bg-ink text-paper" : "hover:bg-paper-2")}>{k === "file" ? "Upload file" : "Article URL"}</button>)}</div>
        <form onSubmit={submit} className="space-y-5">
          {mode === "file" ? (
            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-rule px-6 py-10 text-center hover:border-ink-3"
              onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) { setFile(f); if (!m.title) set("title", f.name.replace(/\.[^.]+$/, "")); } }}>
              <Upload className="text-ink-3" /><p className="mt-2 font-medium">{file ? file.name : "Drop a file or click to choose"}</p>
              <p className="text-xs text-ink-3">{caps ? `${caps.allowed_extensions.join(", ")} · up to ${caps.max_upload_mb} MB` : ""}</p>
              <input type="file" className="hidden" accept={caps?.allowed_extensions.join(",")} onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFile(f); if (!m.title) set("title", f.name.replace(/\.[^.]+$/, "")); } }} />
            </label>
          ) : <p className="flex items-center gap-2 text-sm text-ink-2"><Link2 size={15} /> Fetches one public HTML article page. Respects robots.txt; no crawling; paywalled or login-protected pages are refused.</p>}
          <MetaFields m={m} set={set} />
          {mode === "file" && <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={ocr} onChange={(e) => setOcr(e.target.checked)} disabled={!caps?.ocr_available} /> Use local OCR for scanned pages {caps && !caps.ocr_available && <span className="text-ink-3">(tesseract not installed)</span>}</label>}
          {mode === "url" && <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={perm} onChange={(e) => setPerm(e.target.checked)} /> I confirm I have permission to use this article in MARGIN (purchase or public availability alone does not grant permission for a commercial product).</label>}
          <p className="text-xs text-ink-3">Choose usage rights honestly. Private research is never shown to students; reference-only sources inform reviews but their excerpts are hidden.</p>
          <ErrorNote error={err} />
          <Button type="submit" disabled={busy}>{busy ? "Uploading…" : "Add to knowledge base"}</Button>
        </form>
      </Card>
      {!data ? <Spinner /> : !data.length ? <Empty title="No sources yet">Your first upload will appear here with live processing status.</Empty> : (
        <div className="overflow-x-auto rounded-2xl border border-rule bg-card"><table className="w-full text-sm">
          <thead className="text-left text-xs uppercase tracking-wider text-ink-3"><tr><th className="px-4 py-3">Source</th><th>Rights</th><th>Status</th><th>Pages</th><th>Chunks</th></tr></thead>
          <tbody>{data.map((s) => (
            <tr key={s.id} className="border-t border-rule align-top">
              <td className="px-4 py-3"><Link href={`/admin/knowledge/${s.id}`} className="font-medium hover:underline">{s.title}</Link><p className="text-xs text-ink-3">{s.author}{s.author && " · "}{s.filename}</p>
                {s.warnings?.length > 0 && <p className="mt-1 text-xs text-ochre">{s.warnings.length} warning(s)</p>}{s.error && <p className="mt-1 text-xs text-margin">{s.error}</p>}</td>
              <td className="py-3 text-xs">{RIGHTS[s.rights]}</td>
              <td className="py-3"><Badge tone={tone(s.status)}>{s.status}</Badge>{["pending", "processing"].includes(s.status) && <div className="mt-1 w-28"><div className="h-1 rounded-full bg-paper-2"><div className="h-1 rounded-full bg-margin transition-all" style={{ width: `${s.progress}%` }} /></div><p className="mt-0.5 text-[11px] text-ink-3">{s.stage}</p></div>}{s.ocr_used && <Badge className="ml-1">OCR</Badge>}</td>
              <td className="py-3">{s.page_count ?? "—"}</td><td className="py-3">{s.chunk_count}</td>
            </tr>))}</tbody></table></div>)}
    </AppShell>
  );
}
