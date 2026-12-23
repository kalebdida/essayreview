"use client";
import { Sparkles, Trash2 } from "lucide-react";
import Link from "@/components/link";
import { useParams, useRouter } from "next/navigation";
import * as React from "react";
import { useFetch, usePoll } from "@/components/auth";
import { MetaFields, sourceTone } from "@/components/knowledge-meta";
import { useSome } from "@/components/browse";
import { AppShell, Back } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Badge, Button, Card, ErrorNote, PageHeader, Spinner } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";
import { sure } from "@/components/questions";

export default function SourceDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: s, reload, error } = useFetch<any>(`/knowledge/sources/${id}`);
  const [offset, setOffset] = React.useState(0);
  const { data: chunks } = useFetch<any>(`/knowledge/sources/${id}/chunks?offset=${offset}&limit=20`, [s?.chunk_count]);
  const [m, setM] = React.useState<any>(null);
  const [msg, setMsg] = React.useState<string | null>(null);
  React.useEffect(() => { if (s) setM((typed: any) => typed ?? { ...s, categories: s.categories.join(", "), tags: s.tags.join(", ") }); }, [s]);
  const heads = useSome<any>(s?.outline ?? [], 14);
  usePoll(reload, !!s && (["pending", "processing"].includes(s.status) || s.read_status === "pending"));
  if (error && !s) return <NotHere admin error={error} to="/admin/knowledge">All sources</NotHere>;
  if (!s || !m) return <AppShell admin><Spinner /></AppShell>;
  const split = (v: string) => v.split(",").map((x) => x.trim()).filter(Boolean);
  return (
    <AppShell admin>
      <Back href="/admin/knowledge">Knowledge base</Back>
      <PageHeader title={s.title} actions={<>
        <Button variant="outline" onClick={async () => { await api(`/knowledge/sources/${id}/reprocess`, { method: "POST" }); reload(); }}>Read the file again</Button>
        <Button variant="outline" onClick={async () => { await api(`/knowledge/sources/${id}/reprocess?use_ocr=true`, { method: "POST" }); reload(); }}>Read it as pictures</Button>
        <Button variant="danger" aria-label="Delete this source" onClick={async () => { if (await sure("Delete this source?", "Delete", "Everything MARGIN learned from it goes with it.")) { await api(`/knowledge/sources/${id}`, { method: "DELETE" }); router.push("/admin/knowledge"); } }}><Trash2 size={19} /></Button>
      </>}>
        <p>{[s.author, s.page_count && `${s.page_count} pages`, `${s.chunk_count.toLocaleString()} passages`, s.ocr_used && "read from pictures", s.processed_at && fmtDate(s.processed_at)].filter(Boolean).join(", ")}</p>
        {s.status !== "ready" && <p className="mt-2 flex flex-wrap items-center gap-3"><Badge tone={sourceTone(s.status)}>{s.status}</Badge>{s.stage}</p>}
      </PageHeader>
      {s.error && <ErrorNote error={s.error} />}
      {s.warnings?.length > 0 && <Card className="mb-6 border-ochre/40 bg-ochre-soft/40 p-4 text-base"><p className="font-semibold">How it was read</p><ul className="mt-1 list-disc pl-5">{s.warnings.map((w: string, i: number) => <li key={i}>{w}</li>)}</ul></Card>}
      <div className="grid gap-8 lg:grid-cols-[1.2fr_1fr]">
        <div className="space-y-6">
          <Card className="p-6"><h2 className="mb-4 font-display text-2xl font-bold">About it</h2><MetaFields m={m} set={(k, v) => setM({ ...m, [k]: v })} />
            <Button className="mt-4" onClick={async () => { await api(`/knowledge/sources/${id}`, { method: "PATCH", json: { ...m, categories: split(m.categories), tags: split(m.tags), outline: undefined, warnings: undefined } }); setMsg("Saved."); reload(); }}>Save</Button>
            {msg && <span className="ml-3 text-base text-sage">{msg}</span>}</Card>
          <Card className="p-6">
            <div className="mb-3 flex items-center justify-between"><h2 className="font-display text-2xl font-bold">Its passages</h2><span className="text-base text-ink-3">{chunks?.total ? `${offset + 1} to ${Math.min(offset + 20, chunks.total)} of ${chunks.total.toLocaleString()}` : ""}</span></div>
            {chunks?.chunks.map((c: any) => (
              <div key={c.id} className="border-t border-rule py-3 text-base"><p className="text-base text-ink-3">{[c.section, c.page_start && (c.page_end !== c.page_start ? `pages ${c.page_start} to ${c.page_end}` : `page ${c.page_start}`)].filter(Boolean).join(", ") || `Passage ${c.idx + 1}`}</p><p className="mt-1 whitespace-pre-wrap font-serif text-lg text-ink-2">{c.text}</p></div>))}
            <div className="mt-3 flex gap-2"><Button size="sm" variant="outline" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 20))}>Previous</Button><Button size="sm" variant="outline" disabled={!chunks || offset + 20 >= chunks.total} onClick={() => setOffset(offset + 20)}>Next</Button></div>
          </Card>
        </div>
        <div className="space-y-6">
          <Card className="p-6"><h2 className="font-display text-2xl font-bold">Its chapters</h2>
            {s.outline?.length ? <><ul className="mt-3 space-y-1.5 text-lg">{heads.some.map((o: any, i: number) => <li key={i} className="flex justify-between gap-4" style={{ paddingLeft: (o.level - 1) * 16 }}><span>{o.title}</span>{o.page && <span className="shrink-0 tabular-nums text-ink-3">{o.page}</span>}</li>)}</ul>{heads.more}</> : <p className="mt-2 text-lg text-ink-3">It has no headings that MARGIN could see.</p>}</Card>
          <Card className="p-6"><h2 className="font-display text-2xl font-bold">What MARGIN learned from it</h2>
            <p className="mt-2 text-lg text-ink-2">{s.read_status === "pending" ? s.read_note || `Being read: passage ${s.read_pos} of ${s.chunk_count}.` : s.read_note || "MARGIN can read it from start to finish and write its advice down as principles."}</p>
            <Button className="mt-3" disabled={s.read_status === "pending" || !["ready", "partial"].includes(s.status)} onClick={async () => { await api(`/supply/sources/${id}/read`, { method: "POST" }); reload(); }}><Sparkles size={19} /> {s.read_status === "off" ? "Read it" : "Read it again"}</Button>
            <Button variant="ghost" asChild><Link href={`/admin/principles?source=${id}`}>See its principles</Link></Button></Card>
        </div>
      </div>
    </AppShell>
  );
}
