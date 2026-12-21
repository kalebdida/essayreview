"use client";
import { Search, Trash2 } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Card, Empty, Input, PageHeader, Spinner } from "@/components/ui";
import { api, CATEGORY_LABELS, cn } from "@/lib/api";

export default function Library() {
  const [tab, setTab] = React.useState<"principles" | "examples" | "search" | "saved">("principles");
  const { data: cards } = useFetch<any[]>("/principles");
  const { data: examples } = useFetch<any[]>("/examples");
  const { data: saved, reload: reloadSaved } = useFetch<any[]>("/saved");
  const [q, setQ] = React.useState(""); const [results, setResults] = React.useState<any[] | null>(null); const [searching, setSearching] = React.useState(false);
  const search = async (e: React.FormEvent) => { e.preventDefault(); setSearching(true); try { setResults(await api(`/knowledge/search?q=${encodeURIComponent(q)}`)); } finally { setSearching(false); } };
  const cats: Record<string, any[]> = {}; (cards || []).forEach((c) => (cats[c.category] ||= []).push(c));
  return (
    <AppShell>
      <PageHeader eyebrow="Library" title="Writing knowledge">Principle Cards, annotated example essays, and search across the curated knowledge base.</PageHeader>
      <div className="mb-6 flex flex-wrap gap-1 text-sm">{([["principles", "Principle Cards"], ["examples", "Example essays"], ["search", "Search sources"], ["saved", "Saved"]] as const).map(([k, l]) => (
        <button key={k} onClick={() => setTab(k)} className={cn("rounded-full px-4 py-1.5", tab === k ? "bg-ink text-paper" : "text-ink-2 hover:bg-paper-2")}>{l}</button>))}</div>
      {tab === "principles" && (!cards ? <Spinner /> : !cards.length ? <Empty title="No approved Principle Cards yet" /> : Object.entries(cats).map(([c, list]) => (
        <section key={c} className="mb-8"><h2 className="mb-3 font-display text-xl capitalize">{c.replace(/_/g, " ")}</h2>
          <div className="grid gap-3 md:grid-cols-2">{list.map((p) => (
            <Link key={p.id} href={`/library/principles/${p.id}`} className="rounded-2xl border border-rule bg-card p-5 hover:border-ink-3">
              <p className="font-display text-lg">{p.name}</p><p className="mt-1 line-clamp-2 text-sm text-ink-2">{p.description}</p>
              <p className="mt-3 text-xs text-ink-3">{p.confidence.replace(/_/g, " ")} · {p.source_label}</p></Link>))}</div></section>)))}
      {tab === "examples" && (!examples ? <Spinner /> : !examples.length ? <Empty title="No example essays published yet">The library will grow as permissioned, annotated examples are added. Examples are for learning, never copying.</Empty> : (
        <div className="grid gap-4 md:grid-cols-2">{examples.map((e) => (
          <Link key={e.id} href={`/library/examples/${e.id}`} className="rounded-2xl border border-rule bg-card p-5 hover:border-ink-3">
            <Badge>{CATEGORY_LABELS[e.category] || e.category}</Badge><p className="mt-2 font-display text-xl">{e.title}</p><p className="mt-2 line-clamp-3 font-serif text-ink-2">{e.excerpt}</p></Link>))}</div>))}
      {tab === "search" && (<div>
        <form onSubmit={search} className="relative mb-6"><Search size={15} className="absolute left-3 top-3 text-ink-3" /><Input className="pl-9" placeholder="e.g. how to end a personal essay without moralising" value={q} onChange={(e) => setQ(e.target.value)} /></form>
        {searching ? <Spinner /> : results && (results.length === 0 ? <Empty title="No matching sources">The knowledge base may still be empty.</Empty> : (
          <div className="space-y-3">{results.map((r) => (
            <Card key={r.chunk_id} className="p-5 text-sm"><p className="font-medium">{r.title}{r.author && <span className="text-ink-2"> — {r.author}</span>}</p>
              <p className="text-xs text-ink-3">{r.section}{r.page_start ? ` · p. ${r.page_start}` : ""} · {r.rights.replace(/_/g, " ")} · {r.match}</p>
              {r.text ? <p className="mt-2 font-serif text-[15px] text-ink-2">{r.text.slice(0, 600)}{r.text.length > 600 ? "…" : ""}</p> : <p className="mt-2 text-xs italic text-ink-3">Reference-only source: excerpt not displayed.</p>}</Card>))}</div>))}
      </div>)}
      {tab === "saved" && (!saved ? <Spinner /> : !saved.length ? <Empty title="Nothing saved yet" /> : (
        <ul className="space-y-2">{saved.map((s) => <li key={s.id} className="flex items-center justify-between rounded-xl border border-rule bg-card px-4 py-3"><Link href={s.link} className="hover:underline"><Badge className="mr-2">{s.kind}</Badge>{s.title}</Link><button aria-label="Remove" onClick={async () => { await api(`/saved/${s.id}`, { method: "DELETE" }); reloadSaved(); }}><Trash2 size={15} className="text-ink-3 hover:text-margin" /></button></li>)}</ul>))}
    </AppShell>
  );
}
