"use client";
import { Plus, Waypoints } from "lucide-react";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { Find, useSome } from "@/components/browse";
import Link from "@/components/link";
import { FillBar } from "@/components/motion";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Badge, Button, Card, Empty, ErrorNote, Fold, PageHeader, Spinner, WideTable } from "@/components/ui";
import { api, CATEGORY_LABELS, cn, fmtDate } from "@/lib/api";

const ALIKE: Record<string, [label: string, ink: string, bar: string]> = { high: ["A lot in common", "text-margin", "bg-margin"], moderate: ["Some things in common", "text-ochre", "bg-ochre"], low: ["Little in common", "text-sage", "bg-sage"] };
const word = (s: string) => s.replace(/_/g, " ").replace(" & ", " and ");

/** Essays that belong to no application yet. */
function Others({ all, onTake }: { all: any[]; onTake: (id: number) => void }) {
  const [q, setQ] = React.useState(""), { some, more } = useSome(all.filter((e) => e.title.toLowerCase().includes(q.trim().toLowerCase())), 8, q);
  return <>{all.length > 8 && <Find className="mb-3 max-w-xl" value={q} onChange={setQ} placeholder="Find an essay" />}
    <ul className="grid gap-x-8 md:grid-cols-2">{some.map((e) => <li key={e.id} className="border-t border-rule/50"><button type="button" onClick={() => onTake(e.id)} className="focus-ring group flex min-h-13 w-full items-center gap-3 rounded-xl px-2 py-2.5 text-left text-lg font-semibold transition-[padding,color] duration-300 hover:pl-4 hover:text-hi"><Plus size={22} className="shrink-0 text-hi transition-transform duration-300 group-hover:rotate-90" /><span className="min-w-0 truncate">{e.title}</span></button></li>)}</ul>{more}</>;
}

export default function Project() {
  const { id } = useParams<{ id: string }>(), { data: p, reload, error } = useFetch<any>(`/projects/${id}`), { data: all, reload: again } = useFetch<any[]>("/essays");
  const [err, setErr] = React.useState<string | null>(null), [busy, setBusy] = React.useState(false), map = p?.map_result, pairs = useSome<any>(map?.pairs ?? [], 6);
  if (error && !p) return <NotHere error={error} to="/projects">My applications</NotHere>;
  if (!p) return <AppShell><Spinner /></AppShell>;
  const free = (all || []).filter((e) => !e.project_id), groups: Record<string, any[]> = {};
  p.essays.forEach((e: any) => { (groups[e.institution || "For every college"] ||= []).push(e); });
  const compare = async () => { setBusy(true); setErr(null); try { await api(`/projects/${id}/map`, { method: "POST" }); reload(); } catch (e: any) { setErr(e.message); } setBusy(false); };
  return (
    <AppShell>
      <PageHeader title={p.name} actions={<>
        <Button variant="outline" asChild><Link href={`/essays/new?type=supplemental&project=${p.id}`}><Plus size={22} /> Add an essay</Link></Button>
        {p.essays.length > 1 && <Button disabled={busy} onClick={compare}><Waypoints size={22} /> {busy ? "Comparing them" : map ? "Compare them again" : "Compare the essays"}</Button>}
      </>}>{p.cycle}</PageHeader>
      <ErrorNote error={err} />
      {p.essays.length === 0 ? <Empty title="No essays here yet">Add a new one, or take one below that you already have.</Empty> : (
        <div className="space-y-10">{Object.entries(groups).map(([name, essays]) => (
          <section key={name}><h2 className="mb-3 font-display text-3xl font-bold">{name}</h2>
            <WideTable label={name}>
              <thead><tr><th>Essay</th><th className="max-sm:hidden">Kind</th><th>Words</th><th>Deadline</th><th className="max-sm:hidden">Status</th></tr></thead>
              <tbody>{essays.map((e) => (
                <tr key={e.id}><td className="py-4"><Link className="focus-ring rounded text-lg font-semibold leading-snug hover:text-hi" href={`/essays/${e.id}`}>{e.title}</Link><p className="text-base text-ink-3 sm:hidden">{word(e.status)}</p>{e.prompt && <p className="line-clamp-1 max-w-lg text-base text-ink-3">{e.prompt}</p>}</td>
                  <td className="max-sm:hidden">{CATEGORY_LABELS[e.category]}</td><td className={cn("whitespace-nowrap tabular-nums", e.word_limit && e.word_count > e.word_limit && "font-semibold text-margin")}>{e.word_count}{e.word_limit ? ` of ${e.word_limit}` : ""}</td><td className="whitespace-nowrap">{e.deadline ? fmtDate(e.deadline) : ""}</td>
                  <td className="max-sm:hidden"><Badge tone={e.status === "submitted" ? "ink" : e.status === "final" ? "green" : "neutral"}>{word(e.status)}</Badge></td></tr>))}</tbody></WideTable>
          </section>))}</div>)}
      {free.length > 0 && <Fold className="mt-10 border-t border-rule/50 pt-5" open={!p.essays.length} title="Take an essay you already have" text={`${free.length} ${free.length === 1 ? "essay belongs" : "essays belong"} to no application yet.`}>
        <Others all={free} onTake={async (e) => { await api(`/essays/${e}`, { method: "PATCH", json: { project_id: Number(id) } }); reload(); again(); }} /></Fold>}

      {map && (
        <section className="mt-16">
          <h2 className="font-display text-4xl font-bold md:text-5xl">What they tell together</h2>
          <p className="mt-3 max-w-[62ch] text-lg leading-relaxed text-ink-2">MARGIN compared the words, names and themes. Coming back to something can be a thread that holds an application together, or room that could show something else about you. That is yours to decide.</p>
          {map.notes.length > 0 && <ul className="sheet mt-6 max-w-3xl space-y-3 py-6 pl-10 pr-6 text-xl leading-relaxed md:pl-14">{map.notes.map((n: string) => <li key={n}>{n}</li>)}</ul>}
          <div className="stagger mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">{map.essays.map((e: any) => (
            <Link key={e.id} href={`/essays/${e.id}`} className="lift pane focus-ring block rounded-2xl border border-rule/60 p-6"><span className="block font-display text-2xl font-bold leading-tight">{e.title}</span><span className="mt-1 block text-base text-ink-3">{[e.institution, `${e.word_count} words`].filter(Boolean).join(", ")}</span>
              {e.themes.length > 0 && <span className="mt-4 block text-lg"><span className="text-ink-3">Tells of </span>{e.themes.map(word).join(", ")}</span>}
              {e.names_places.length > 0 && <span className="mt-1.5 block text-lg"><span className="text-ink-3">Names </span>{e.names_places.join(", ")}</span>}</Link>))}</div>
          {map.pairs.length > 0 && <><h3 className="mt-12 font-display text-3xl font-bold">Two by two</h3>
            <ul className="mt-3">{pairs.some.map((r) => { const [label, ink, bar] = ALIKE[r.level] ?? ALIKE.low; return (
              <li key={`${r.a}-${r.b}`} className="grid gap-x-10 gap-y-2 border-t border-rule/50 py-5 first:border-t-0 md:grid-cols-[1.5fr_1fr]"><div><p className="text-xl font-semibold leading-snug">{r.a_title} <span className="font-normal text-ink-3">and</span> {r.b_title}</p>
                {r.shared_names_places.length > 0 && <p className="mt-1 text-lg text-ink-2">Both name {r.shared_names_places.join(", ")}.</p>}
                {r.shared_passages.length > 0 && <p className="mt-1 text-lg text-ink-2">Both say {r.shared_passages.map((s: string) => `“${s}”`).join(", ")}.</p>}</div>
                <div><p className="flex justify-between gap-4 text-lg"><span className={cn("font-semibold", ink)}>{label}</span><span className="tabular-nums text-ink-3">{Math.round(r.vocabulary_overlap * 100)}% of the words</span></p><FillBar className="mt-2 !h-2.5" value={r.vocabulary_overlap} color={bar} /></div></li>); })}</ul>{pairs.more}</>}
          {map.themes_not_present?.length > 0 && <p className="mt-8 max-w-[70ch] text-base text-ink-3">Themes that come up in none of them: {map.themes_not_present.map(word).join(", ")}. You don&rsquo;t need them all.</p>}
        </section>)}
    </AppShell>
  );
}
