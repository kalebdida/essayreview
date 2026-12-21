"use client";
import Link from "next/link";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Card, PageHeader, Spinner, Stat } from "@/components/ui";

export default function AdminHome() {
  const { data: o } = useFetch<any>("/admin/overview");
  const { data: kb } = useFetch<any>("/knowledge/stats");
  return (
    <AppShell admin>
      <PageHeader eyebrow="Administration" title="Control center" />
      {!o ? <Spinner /> : (<div className="space-y-8">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <Card className="p-5"><Stat label="Users" value={o.users} /></Card>
          <Card className="p-5"><Stat label="Essays" value={o.essays} /></Card>
          <Card className="p-5"><Stat label="Reviews · 7 days" value={o.reviews_last_7_days} hint={o.avg_review_seconds ? `avg ${o.avg_review_seconds}s` : undefined} /></Card>
          <Card className="p-5"><Stat label="Errors · 7 days" value={o.errors_last_7_days} hint={<Link href="/admin/errors" className="underline">view</Link>} /></Card>
        </div>
        <div className="stagger grid gap-4 lg:grid-cols-3">
          <Card className="p-5 text-sm"><p className="font-display text-xl">Local AI</p>
            <p className="mt-2"><Badge tone={o.ai.ok ? "green" : "red"}>{o.ai.ok ? `Ollama ${o.ai.version}` : "Unavailable"}</Badge></p>
            {o.ai.ok ? <><p className="mt-2">Active model: <span className="font-mono">{o.active_model}</span></p><p className="text-ink-2">Loaded: {o.ai.loaded.map((l: any) => l.name).join(", ") || "none (loads on first request)"}</p></> : <p className="mt-2 text-margin">{o.ai.error}</p>}
            <Link href="/admin/models" className="mt-3 inline-block text-margin underline">Manage models</Link></Card>
          <Card className="p-5 text-sm"><p className="font-display text-xl">Host</p>
            <p className="mt-2">{o.system.cpu_count} CPUs · {o.system.cpu_pct}% busy</p><p>{o.system.memory_total_gb} GB RAM · {o.system.memory_used_pct}% used</p></Card>
          <Card className="p-5 text-sm"><p className="font-display text-xl">Knowledge base</p>
            {kb && <><p className="mt-2">{kb.sources} sources · {kb.chunks} chunks · {kb.vectors} vectors</p><p className="text-ink-2">{Object.entries(kb.by_status).map(([k, v]) => `${k}: ${v}`).join(" · ")}</p></>}
            <Link href="/admin/knowledge" className="mt-3 inline-block text-margin underline">Manage sources</Link></Card>
        </div>
        <Card className="p-5 text-sm"><p className="font-display text-xl">Reviews by status</p><p className="mt-2 text-ink-2">{Object.entries(o.reviews_by_status).map(([k, v]) => `${k}: ${v}`).join(" · ") || "No reviews yet."}</p></Card>
      </div>)}
    </AppShell>
  );
}
