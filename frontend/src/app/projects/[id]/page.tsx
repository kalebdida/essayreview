"use client";
import { Map, Plus } from "lucide-react";
import Link from "@/components/link";
import { useParams, useRouter } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Badge, Button, Card, Empty, ErrorNote, PageHeader, Spinner, WideTable } from "@/components/ui";
import { api, CATEGORY_LABELS } from "@/lib/api";

export default function Project() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: p, reload, error } = useFetch<any>(`/projects/${id}`);
  const { data: all } = useFetch<any[]>("/essays");
  const [err, setErr] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  if (error && !p) return <NotHere error={error} to="/projects">My applications</NotHere>;
  if (!p) return <AppShell><Spinner /></AppShell>;
  const unassigned = (all || []).filter((e) => !e.project_id);
  const byInst: Record<string, any[]> = {};
  p.essays.forEach((e: any) => { (byInst[e.institution || "General / personal statement"] ||= []).push(e); });
  const map = p.map_result;
  return (
    <AppShell>
      <PageHeader eyebrow={p.cycle || "Application project"} title={p.name} actions={<>
        <Button variant="outline" asChild><Link href={`/essays/new?type=supplemental&project=${p.id}`}><Plus size={20} /> Add essay</Link></Button>
        <Button disabled={busy} onClick={async () => { setBusy(true); setErr(null); try { await api(`/projects/${id}/map`, { method: "POST" }); reload(); } catch (e: any) { setErr(e.message); } setBusy(false); }}><Map size={20} /> {map ? "Rebuild" : "Build"} essay map</Button>
      </>} />
      <ErrorNote error={err} />
      {p.essays.length === 0 ? <Empty title="No essays in this project">Add a new essay, or attach an existing one below.</Empty> : (
        <div className="space-y-6">{Object.entries(byInst).map(([inst, es]) => (
          <div key={inst}><h2 className="mb-2 font-display text-xl">{inst}</h2>
            <WideTable label={inst}>
              <thead className="text-left text-xs text-ink-3"><tr><th>Essay</th><th className="max-sm:hidden">Category</th><th>Words</th><th>Deadline</th><th className="max-sm:hidden">Status</th></tr></thead>
              <tbody>{es.map((e) => (
                <tr key={e.id} className="border-t border-rule"><td className="px-4 py-3"><Link className="font-serif text-base hover:underline" href={`/essays/${e.id}`}>{e.title}</Link><p className="text-xs text-ink-3 sm:hidden">{e.status.replace("_", " ")}</p>{e.prompt && <p className="line-clamp-1 max-w-md text-xs text-ink-3">{e.prompt}</p>}</td>
                  <td className="max-sm:hidden">{CATEGORY_LABELS[e.category]}</td><td className={e.word_limit && e.word_count > e.word_limit ? "text-margin" : ""}>{e.word_count}{e.word_limit ? `/${e.word_limit}` : ""}</td><td className="whitespace-nowrap">{e.deadline || "—"}</td>
                  <td className="max-sm:hidden"><Badge tone={e.status === "submitted" ? "ink" : e.status === "final" ? "green" : "neutral"}>{e.status.replace("_", " ")}</Badge></td></tr>))}</tbody></WideTable>
          </div>))}</div>)}
      {unassigned.length > 0 && (
        <details className="mt-6 text-sm"><summary className="cursor-pointer text-ink-2">Attach an existing essay ({unassigned.length})</summary>
          <ul className="mt-2 space-y-1">{unassigned.map((e) => <li key={e.id}><button className="hover:underline" onClick={async () => { await api(`/essays/${e.id}`, { method: "PATCH", json: { project_id: Number(id) } }); reload(); router.refresh(); }}>+ {e.title}</button></li>)}</ul></details>)}

      {map && (
        <section className="mt-12">
          <h2 className="font-display text-3xl">Application essay map</h2>
          <p className="mt-2 max-w-3xl text-sm text-ink-2">{map.method} Repetition isn&rsquo;t automatically a problem — a consistent thread can be a strength. Use this to decide deliberately how to spend limited space.</p>
          {map.notes.length > 0 && <Card className="mt-4 space-y-1 p-5 text-sm">{map.notes.map((n: string, i: number) => <p key={i}>• {n}</p>)}</Card>}
          <div className="mt-6 grid gap-4 md:grid-cols-2 lg:grid-cols-3">{map.essays.map((e: any) => (
            <Card key={e.id} className="p-5 text-sm"><p className="font-display text-lg">{e.title}</p><p className="text-xs text-ink-3">{e.institution} · {e.word_count} words</p>
              <p className="mt-3 text-xs font-semibold text-ink-3">Themes</p><div className="mt-1 flex flex-wrap gap-1">{e.themes.length ? e.themes.map((t: string) => <Badge key={t} tone="green">{t}</Badge>) : <span className="text-ink-3">—</span>}</div>
              <p className="mt-3 text-xs font-semibold text-ink-3">People & places</p><p className="text-ink-2">{e.names_places.join(", ") || "—"}</p>
            </Card>))}</div>
          <h3 className="mt-8 font-display text-xl">Overlap between essays</h3>
          <div className="mt-3 space-y-2">{map.pairs.map((pr: any, i: number) => (
            <Card key={i} className="p-4 text-sm"><div className="flex flex-wrap items-center justify-between gap-2"><span><span className="font-medium">{pr.a_title}</span> ↔ <span className="font-medium">{pr.b_title}</span></span>
              <Badge tone={pr.level === "high" ? "red" : pr.level === "moderate" ? "ochre" : "green"}>{pr.level} overlap · {Math.round(pr.vocabulary_overlap * 100)}% vocabulary</Badge></div>
              {pr.shared_names_places.length > 0 && <p className="mt-2 text-ink-2">Shared people/places: {pr.shared_names_places.join(", ")}</p>}
              {pr.shared_passages.length > 0 && <p className="mt-1 text-ink-2">Shared phrasing: {pr.shared_passages.map((s: string) => `“${s}”`).join(", ")}</p>}
            </Card>))}</div>
          {map.themes_not_present?.length > 0 && <p className="mt-4 text-xs text-ink-3">Theme areas not detected in this set: {map.themes_not_present.join(", ")}. You don&rsquo;t need to cover them all.</p>}
        </section>)}
    </AppShell>
  );
}
