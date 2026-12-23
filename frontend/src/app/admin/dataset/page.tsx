"use client";
import { Download, Plus } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { useSome } from "@/components/browse";
import { notice } from "@/components/notice";
import { Select } from "@/components/pick";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, ErrorNote, Field, Fold, PageHeader, Textarea } from "@/components/ui";
import { api, CATEGORY_LABELS, cn } from "@/lib/api";

const LABELS: Record<string, string> = { specificity: "Detail", reflection: "Reflection", authenticity: "Honesty", clarity: "Clarity", grammar: "Grammar", narrative_effectiveness: "Story", structural_effectiveness: "Structure" };
const FROM: Record<string, string> = { fictional: "Invented", permissioned: "With the writer’s permission", consented_user: "From a student who agreed" };

export default function Dataset() {
  const { data, reload } = useFetch<any[]>("/admin/dataset"), list = useSome(data ?? [], 8);
  const [item, setItem] = React.useState<any>(null), [labels, setLabels] = React.useState<Record<string, any>>({}), [reasoning, setReasoning] = React.useState("");
  const [nw, setNw] = React.useState({ text: "", category: "personal_statement", prompt: "", provenance: "fictional" }), [err, setErr] = React.useState<string | null>(null);
  const open = async (id: number) => { const it = await api<any>(`/admin/dataset/${id}`); setItem(it); const mine = it.annotations[0]; setLabels(mine?.labels || {}); setReasoning(mine?.reasoning || ""); };
  const exportAll = async () => { const d = await api("/admin/dataset-export"); const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(d, null, 2)])); a.download = "margin-dataset.json"; a.click(); };
  return (
    <AppShell admin wide>
      <PageHeader title="Judged by people" actions={!!data?.length && <><Button variant="outline" onClick={async () => { const r = await api("/admin/dataset/split", { method: "POST" }); notice("action", { good: true, text: Object.entries(r).map(([k, v]) => `${k}: ${v}`).join(", ") }); reload(); }}>Sort into test and training</Button><Button variant="outline" onClick={exportAll}><Download size={21} /> Download</Button></>}>
        Essays that people grade by hand, so that MARGIN&rsquo;s reviews can be measured against them. Several people can grade the same one. A student&rsquo;s essay never gets here by itself.
      </PageHeader>
      <div className="grid items-start gap-8 lg:grid-cols-[1fr_1.2fr] lg:gap-10">
        <div>
          <Card className="p-6"><Fold key={String(data?.length === 0)} title="Add an essay" text="Invented, or used with permission." open={data?.length === 0}><div className="space-y-4">
            <Textarea rows={6} aria-label="The essay" placeholder="The essay" value={nw.text} onChange={(e) => setNw({ ...nw, text: e.target.value })} />
            <div className="grid gap-3 sm:grid-cols-2"><Select aria-label="Where the text is from" value={nw.provenance} onChange={(e) => setNw({ ...nw, provenance: e.target.value })}>{Object.entries(FROM).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select>
              <Select aria-label="What kind of essay" value={nw.category} onChange={(e) => setNw({ ...nw, category: e.target.value })}><option value="personal_statement">Personal statement</option><option value="supplemental">Supplemental</option></Select></div>
            <ErrorNote error={err} />
            <Button onClick={async () => { try { await api("/admin/dataset", { method: "POST", json: nw }); setNw({ ...nw, text: "" }); setErr(null); reload(); } catch (e: any) { setErr(e.message); } }}><Plus size={21} /> Add it</Button></div></Fold></Card>
          <ul className="mt-5">{list.some.map((d) => (
            <li key={d.id} className="border-t border-rule/50 first:border-t-0"><button type="button" aria-current={item?.id === d.id || undefined} onClick={() => open(d.id)} className={cn("focus-ring block w-full rounded-xl px-4 py-4 text-left transition-[background-color,padding] duration-300 hover:bg-paper-2/70 hover:pl-6", item?.id === d.id && "bg-paper-2 pl-6")}>
              <span className="line-clamp-2 font-serif text-xl leading-snug">{d.excerpt}</span><span className="mt-1.5 block text-base text-ink-3">{[FROM[d.provenance] ?? d.provenance, d.annotations === 1 ? "graded once" : `graded ${d.annotations} times`, d.disagreements.length > 0 && "not everybody agrees"].filter(Boolean).join(", ")}</span></button></li>))}</ul>{list.more}
        </div>
        {item ? (
          <Card className="space-y-6 p-6 md:p-8">
            <p className="whitespace-pre-wrap font-serif text-xl leading-relaxed">{item.text}</p>
            <h2 className="font-display text-2xl font-bold">Your grades, from 1 to 5</h2>
            <div className="grid gap-4 sm:grid-cols-2">{Object.entries(LABELS).map(([l, name]) => <Field key={l} label={name}><Select value={labels[l] ?? ""} onChange={(e) => setLabels({ ...labels, [l]: e.target.value ? Number(e.target.value) : undefined })}><option value="">No grade</option>{[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</Select></Field>)}</div>
            <Field label="What is weak, and why"><Textarea rows={4} value={reasoning} onChange={(e) => setReasoning(e.target.value)} /></Field>
            <Button onClick={async () => { await api(`/admin/dataset/${item.id}/annotation`, { method: "PUT", json: { labels, reasoning } }); open(item.id); reload(); }}>Save my grades</Button>
            {item.disagreements.length > 0 && <div className="rounded-2xl bg-margin-soft/50 p-5 text-lg"><p className="font-semibold">Where people disagree</p>{item.disagreements.map((d: any) => <p key={d.label}>{LABELS[d.label] ?? d.label}: {d.values.join(", ")}</p>)}</div>}
            <p className="flex flex-wrap items-center gap-2 text-base text-ink-3">Graded by {item.annotations.length} {item.annotations.length === 1 ? "person" : "people"}{item.split && item.split !== "unassigned" && <Badge>{item.split}</Badge>}</p>
          </Card>) : !!data?.length && <p className="hidden px-2 py-6 text-lg text-ink-3 lg:block">Choose one on the left to read and grade it here.</p>}
      </div>
    </AppShell>
  );
}
