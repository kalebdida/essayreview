"use client";
import { ArrowLeft, Sparkles, Trash2 } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { MetaFields, sourceTone } from "@/components/knowledge-meta";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, ErrorNote, PageHeader, Spinner } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";

export default function SourceDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: s, reload } = useFetch<any>(`/knowledge/sources/${id}`);
  const [offset, setOffset] = React.useState(0);
  const { data: chunks } = useFetch<any>(`/knowledge/sources/${id}/chunks?offset=${offset}&limit=20`, [s?.chunk_count]);
  const [m, setM] = React.useState<any>(null);
  const [msg, setMsg] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  React.useEffect(() => { if (s) setM({ ...s, categories: s.categories.join(", "), tags: s.tags.join(", ") }); }, [s]);
  React.useEffect(() => { if (s && ["pending", "processing"].includes(s.status)) { const t = setTimeout(reload, 1500); return () => clearTimeout(t); } }, [s, reload]);
  if (!s || !m) return <AppShell admin><Spinner /></AppShell>;
  const split = (v: string) => v.split(",").map((x) => x.trim()).filter(Boolean);
  return (
    <AppShell admin>
      <Link href="/admin/knowledge" className="mb-6 inline-flex items-center gap-1 text-sm text-ink-2"><ArrowLeft size={14} /> Knowledge base</Link>
      <PageHeader eyebrow={`Source #${s.id}`} title={s.title} actions={<>
        <Button variant="outline" onClick={async () => { await api(`/knowledge/sources/${id}/reprocess`, { method: "POST" }); reload(); }}>Reprocess</Button>
        <Button variant="outline" onClick={async () => { await api(`/knowledge/sources/${id}/reprocess?use_ocr=true`, { method: "POST" }); reload(); }}>Reprocess with OCR</Button>
        <Button variant="danger" onClick={async () => { if (confirm("Delete this source, its chunks and vectors?")) { await api(`/knowledge/sources/${id}`, { method: "DELETE" }); router.push("/admin/knowledge"); } }}><Trash2 size={14} /></Button>
      </>}>
        <div className="flex flex-wrap items-center gap-2 text-sm"><Badge tone={sourceTone(s.status)}>{s.status}</Badge><span>{s.stage}</span>
          <span className="text-ink-3">· {s.page_count ? `${s.page_count} pages · ` : ""}{s.char_count.toLocaleString()} chars · {s.chunk_count} chunks · {s.ocr_used ? "OCR used" : "no OCR"} · embedded with {s.embedding_model || "—"} · {fmtDate(s.processed_at)}</span></div>
      </PageHeader>
      {s.error && <ErrorNote error={s.error} />}
      {s.warnings?.length > 0 && <Card className="mb-6 border-ochre/40 bg-ochre-soft/40 p-4 text-sm"><p className="font-semibold">Extraction report</p><ul className="mt-1 list-disc pl-5">{s.warnings.map((w: string, i: number) => <li key={i}>{w}</li>)}</ul></Card>}
      <div className="grid gap-8 lg:grid-cols-[1.2fr_1fr]">
        <div className="space-y-6">
          <Card className="p-6"><h2 className="mb-4 font-display text-xl">Metadata</h2><MetaFields m={m} set={(k, v) => setM({ ...m, [k]: v })} />
            <Button className="mt-4" onClick={async () => { await api(`/knowledge/sources/${id}`, { method: "PATCH", json: { ...m, categories: split(m.categories), tags: split(m.tags), outline: undefined, warnings: undefined } }); setMsg("Saved."); reload(); }}>Save metadata</Button>
            {msg && <span className="ml-3 text-sm text-sage">{msg}</span>}</Card>
          <Card className="p-6">
            <div className="mb-3 flex items-center justify-between"><h2 className="font-display text-xl">Extracted chunks</h2><span className="text-xs text-ink-3">{chunks?.total ?? 0} total</span></div>
            {chunks?.chunks.map((c: any) => (
              <div key={c.id} className="border-t border-rule py-3 text-sm"><p className="text-xs text-ink-3">#{c.idx} · {c.section || "no section"}{c.page_start ? ` · p. ${c.page_start}${c.page_end !== c.page_start ? `–${c.page_end}` : ""}` : ""} · ~{c.tokens} tokens</p><p className="mt-1 whitespace-pre-wrap font-serif text-[15px] text-ink-2">{c.text}</p></div>))}
            <div className="mt-3 flex gap-2"><Button size="sm" variant="outline" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 20))}>Previous</Button><Button size="sm" variant="outline" disabled={!chunks || offset + 20 >= chunks.total} onClick={() => setOffset(offset + 20)}>Next</Button></div>
          </Card>
        </div>
        <div className="space-y-6">
          <Card className="p-6"><h2 className="font-display text-xl">Headings & sections</h2>
            {s.outline?.length ? <ul className="mt-3 space-y-1 text-sm">{s.outline.map((o: any, i: number) => <li key={i} style={{ paddingLeft: (o.level - 1) * 14 }}>{o.title}{o.page && <span className="text-ink-3"> · p. {o.page}</span>}</li>)}</ul> : <p className="mt-2 text-sm text-ink-3">No headings detected.</p>}</Card>
          <Card className="p-6"><h2 className="font-display text-xl">Draft Principle Cards</h2>
            <p className="mt-2 text-sm text-ink-2">The local model proposes cards from this source. Drafts stay unapproved — and unused in reviews — until you edit and approve them.</p>
            <Button className="mt-3" disabled={busy || !["ready", "partial"].includes(s.status)} onClick={async () => { setBusy(true); setMsg(null); try { const r = await api<any[]>(`/principles/suggest/${id}`, { method: "POST" }); setMsg(`${r.length} draft card(s) created.`); } catch (e: any) { setMsg(e.message); } setBusy(false); }}>
              {busy ? <><Spinner /> Drafting (can take minutes)…</> : <><Sparkles size={14} /> Suggest cards</>}</Button>
            <Link href="/admin/principles?status=draft" className="ml-3 text-sm text-margin underline">Review drafts</Link></Card>
        </div>
      </div>
    </AppShell>
  );
}
