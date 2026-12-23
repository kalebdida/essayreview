"use client";
import { Trash2 } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { AskBooks } from "@/components/ask-books";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Empty, PageHeader, Spinner } from "@/components/ui";
import { api, CATEGORY_LABELS, cn } from "@/lib/api";

export default function Library() {
  const [tab, setTab] = React.useState<"principles" | "examples" | "saved">("principles");
  const { data: cards } = useFetch<any[]>("/principles");
  const { data: examples } = useFetch<any[]>("/examples");
  const { data: saved, reload: reloadSaved } = useFetch<any[]>("/saved");
  const cats: Record<string, any[]> = {}; (cards || []).forEach((c) => (cats[c.category] ||= []).push(c));
  return (
    <AppShell>
      <PageHeader eyebrow="Library" title="Ask the books">Everything MARGIN has read about writing essays. Ask a question: the books that know the answer turn to you, with the page it stands on.</PageHeader>
      <AskBooks />
      <div className="mb-6 flex flex-wrap gap-1 text-sm">{([["principles", "Lessons"], ["examples", "Example essays"], ["saved", "Saved"]] as const).map(([k, l]) => (
        <button key={k} onClick={() => setTab(k)} className={cn("rounded-full px-4 py-1.5", tab === k ? "bg-hi text-paper" : "text-ink-2 hover:bg-paper-2")}>{l}</button>))}</div>
      {tab === "principles" && (!cards ? <Spinner /> : !cards.length ? <Empty title="No lessons yet" /> : Object.entries(cats).map(([c, list]) => (
        <section key={c} className="mb-8"><h2 className="mb-3 font-display text-xl capitalize">{c.replace(/_/g, " ")}</h2>
          <div className="stagger grid gap-3 md:grid-cols-2">{list.map((p) => (
            <Link key={p.id} href={`/library/principles/${p.id}`} className="rounded-2xl border border-rule bg-card p-5 lift">
              <p className="font-display text-lg">{p.name}</p><p className="mt-1 line-clamp-2 text-sm text-ink-2">{p.description}</p>
              <p className="mt-3 text-xs text-ink-3">{p.confidence.replace(/_/g, " ")} · {p.source_label}</p></Link>))}</div></section>)))}
      {tab === "examples" && (!examples ? <Spinner /> : !examples.length ? <Empty title="No example essays published yet">The library will grow as permissioned, annotated examples are added. Examples are for learning, never copying.</Empty> : (
        <div className="stagger grid gap-4 md:grid-cols-2">{examples.map((e) => (
          <Link key={e.id} href={`/library/examples/${e.id}`} className="rounded-2xl border border-rule bg-card p-5 lift">
            <Badge>{CATEGORY_LABELS[e.category] || e.category}</Badge><p className="mt-2 font-display text-xl">{e.title}</p><p className="mt-2 line-clamp-3 font-serif text-ink-2">{e.excerpt}</p></Link>))}</div>))}
      {tab === "saved" && (!saved ? <Spinner /> : !saved.length ? <Empty title="Nothing saved yet" /> : (
        <ul className="space-y-2">{saved.map((s) => <li key={s.id} className="flex items-center justify-between rounded-xl border border-rule bg-card px-4 py-3"><Link href={s.link} className="hover:underline"><Badge className="mr-2">{s.kind}</Badge>{s.title}</Link><button aria-label="Remove" onClick={async () => { await api(`/saved/${s.id}`, { method: "DELETE" }); reloadSaved(); }}><Trash2 size={15} className="text-ink-3 hover:text-margin" /></button></li>)}</ul>))}
    </AppShell>
  );
}
