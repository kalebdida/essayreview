"use client";
import { Download } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Select } from "@/components/pick";
import { Badge, Button, Card, ErrorNote, Field, PageHeader, Textarea } from "@/components/ui";
import { api, cn } from "@/lib/api";
import { notice } from "@/components/notice";

const LABELS = ["specificity", "reflection", "authenticity", "clarity", "grammar", "narrative_effectiveness", "structural_effectiveness"];

export default function Dataset() {
  const { data, reload } = useFetch<any[]>("/admin/dataset");
  const [item, setItem] = React.useState<any>(null);
  const [labels, setLabels] = React.useState<Record<string, any>>({});
  const [reasoning, setReasoning] = React.useState("");
  const [nw, setNw] = React.useState({ text: "", category: "personal_statement", prompt: "", provenance: "fictional" });
  const [err, setErr] = React.useState<string | null>(null);
  const open = async (id: number) => { const it = await api<any>(`/admin/dataset/${id}`); setItem(it); const mine = it.annotations[0]; setLabels(mine?.labels || {}); setReasoning(mine?.reasoning || ""); };
  const exportAll = async () => { const d = await api("/admin/dataset-export"); const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(d, null, 2)])); a.download = "margin-dataset.json"; a.click(); };
  return (
    <AppShell admin wide>
      <div className="mx-auto max-w-7xl">
        <PageHeader title="Annotation dataset" actions={<><Button variant="outline" onClick={async () => { const r = await api("/admin/dataset/split", { method: "POST" }); notice("action", { good: true, text: Object.entries(r).map(([k, v]) => `${k}: ${v}`).join(", ") }); reload(); }}>Assign splits</Button><Button variant="outline" onClick={exportAll}><Download size={14} /> Export</Button></>}>
          Curate fictional or permissioned essays and record human judgments. Multiple reviewers per item are supported and disagreements are surfaced — subjective labels are not treated as ground truth. Student essays are never added automatically.
        </PageHeader>
        <div className="grid gap-8 lg:grid-cols-[1fr_1.2fr]">
          <div className="space-y-4">
            <Card className="space-y-3 p-5">
              <p className="font-semibold">Add item</p>
              <Textarea rows={5} placeholder="Essay text (fictional or with documented permission)" value={nw.text} onChange={(e) => setNw({ ...nw, text: e.target.value })} />
              <div className="grid grid-cols-2 gap-2"><Select aria-label="Where the text is from" value={nw.provenance} onChange={(e) => setNw({ ...nw, provenance: e.target.value })}><option value="fictional">Fictional</option><option value="permissioned">Permissioned</option><option value="consented_user">Consented user</option></Select>
                <Select aria-label="Category" value={nw.category} onChange={(e) => setNw({ ...nw, category: e.target.value })}><option value="personal_statement">Personal statement</option><option value="supplemental">Supplemental</option></Select></div>
              <ErrorNote error={err} />
              <Button size="sm" onClick={async () => { try { await api("/admin/dataset", { method: "POST", json: nw }); setNw({ ...nw, text: "" }); reload(); } catch (e: any) { setErr(e.message); } }}>Add</Button>
            </Card>
            <ul className="space-y-1.5">{(data || []).map((d) => (
              <li key={d.id}><button onClick={() => open(d.id)} className={cn("focus-ring block w-full rounded-lg px-3 py-2 text-left text-sm transition-colors", item?.id === d.id ? "bg-paper-2" : "bg-card hover:bg-paper-2/60")}>
                <span className="line-clamp-1">{d.excerpt}</span><span className="mt-1 flex gap-1"><Badge>{d.provenance}</Badge><Badge>{d.split}</Badge><Badge tone="green">{d.annotations} annotations</Badge>{d.disagreements.length > 0 && <Badge tone="red">{d.disagreements.length} disagreements</Badge>}</span></button></li>))}</ul>
          </div>
          {item && (
            <Card className="space-y-4 p-6">
              <p className="whitespace-pre-wrap font-serif text-[15px] leading-relaxed">{item.text}</p>
              <p className="text-xs font-semibold text-ink-3">Your labels (1–5)</p>
              <div className="grid grid-cols-2 gap-3">{LABELS.map((l) => <Field key={l} label={l.replace(/_/g, " ")}><Select value={labels[l] ?? ""} onChange={(e) => setLabels({ ...labels, [l]: e.target.value ? Number(e.target.value) : undefined })}><option value="">—</option>{[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</Select></Field>)}</div>
              <Field label="Identified weaknesses / reasoning"><Textarea rows={3} value={reasoning} onChange={(e) => setReasoning(e.target.value)} /></Field>
              <Button onClick={async () => { await api(`/admin/dataset/${item.id}/annotation`, { method: "PUT", json: { labels, reasoning } }); open(item.id); reload(); }}>Save my annotation</Button>
              {item.disagreements.length > 0 && <div className="rounded-lg bg-margin-soft/50 p-3 text-sm"><p className="font-semibold">Reviewer disagreements</p>{item.disagreements.map((d: any) => <p key={d.label}>{d.label}: {d.values.join(", ")}</p>)}</div>}
              <p className="text-xs text-ink-3">{item.annotations.length} reviewer(s) have annotated this item.</p>
            </Card>)}
        </div>
      </div>
    </AppShell>
  );
}
