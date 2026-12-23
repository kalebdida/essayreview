"use client";
import { ArrowLeft, Bookmark } from "lucide-react";
import Link from "@/components/link";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Badge, Button, Card, Spinner, useTab } from "@/components/ui";
import { api } from "@/lib/api";

export default function Principle() {
  const { id } = useParams<{ id: string }>();
  const { data: c, error } = useFetch<any>(`/principles/${id}`);
  useTab(c?.name);
  const [saved, setSaved] = React.useState(false);
  if (error && !c) return <NotHere error={error} to="/library">The library</NotHere>;
  if (!c) return <AppShell><Spinner /></AppShell>;
  return (
    <AppShell>
      <Link href="/library" className="mb-6 inline-flex items-center gap-1 text-sm text-ink-2"><ArrowLeft size={14} /> Library</Link>
      <div className="mx-auto max-w-3xl">
        <div className="flex gap-2"><Badge tone="red">{c.category.replace(/_/g, " ")}</Badge><Badge>{c.confidence.replace(/_/g, " ")}</Badge></div>
        <h1 className="mt-3 font-display text-5xl tracking-tight">{c.name}</h1>
        <p className="mt-4 font-serif text-xl text-ink-2">{c.description}</p>
        {c.problem && <><h2 className="mt-8 font-display text-xl">The common problem</h2><p className="mt-2">{c.problem}</p></>}
        {c.guidance && <><h2 className="mt-8 font-display text-xl">Practical guidance</h2><p className="mt-2">{c.guidance}</p></>}
        {(c.good_example || c.weak_example) && <div className="mt-8 grid gap-3 md:grid-cols-2">
          {c.weak_example && <Card className="border-l-4 border-l-margin p-4"><p className="text-xs font-semibold text-margin">Weaker</p><p className="mt-1 font-serif">{c.weak_example}</p></Card>}
          {c.good_example && <Card className="border-l-4 border-l-sage p-4"><p className="text-xs font-semibold text-sage">Stronger</p><p className="mt-1 font-serif">{c.good_example}</p></Card>}</div>}
        <p className="mt-8 text-sm text-ink-3">Source: {c.source_label || "—"}{c.source_ref ? `, ${c.source_ref}` : ""}</p>
        {c.related?.length > 0 && <><h2 className="mt-8 font-display text-xl">Related principles</h2><ul className="mt-2 space-y-1">{c.related.map((r: any) => <li key={r.id}><Link className="text-margin hover:underline" href={`/library/principles/${r.id}`}>{r.name}</Link></li>)}</ul></>}
        <Button variant="ghost" className="mt-8" onClick={async () => { await api("/saved", { method: "POST", json: { kind: "principle", ref_id: c.id } }); setSaved(true); }}><Bookmark size={15} /> {saved ? "Saved" : "Save"}</Button>
      </div>
    </AppShell>
  );
}
