"use client";
import Link from "next/link";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Card, PageHeader, Spinner, Stat } from "@/components/ui";

type Spent = { spent_usd: number; limit_usd: number; calls: number; last_day: { share_used: number; calls: number; back_in_hours: number | null } | null };

/** What the hosted model has used, against the limit that comes first: the allowance for 24 hours, or this month's amount. */
function Budget({ b }: { b: Spent }) {
  const d = b.last_day;
  const share = d ? d.share_used : Math.min(1, b.spent_usd / Math.max(b.limit_usd, 0.01));
  return (
    <div className="mt-3">
      <p className="flex justify-between"><span>{d ? `${Math.round(share * 100)}% of the allowance for 24 hours` : `$${b.spent_usd.toFixed(2)} of $${b.limit_usd.toFixed(2)} this month`}</span><span className="text-ink-3">{(d ?? b).calls.toLocaleString()} calls</span></p>
      <div role="meter" aria-label={d ? "Share of the AI's allowance used in the last 24 hours" : "Share of this month's AI budget used"} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(share * 100)} className="mt-1.5 h-2 overflow-hidden rounded-sm bg-paper-2">
        <div className="h-full" style={{ width: `${share * 100}%`, background: share > 0.85 ? "#ff6fae" : "#5fe8b5" }} />
      </div>
      <p className="mt-1.5 text-xs text-ink-3">{d ? `The last 24 hours count. ${d.back_in_hours ? `There is room for a review again in about ${d.back_in_hours} ${d.back_in_hours === 1 ? "hour" : "hours"}.` : "At the limit, reviews pause until enough of it is a day old."}` : "At the limit, reviews pause until next month."} Nothing more is sent.</p>
    </div>
  );
}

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
          <Card className="p-5 text-sm"><p className="font-display text-xl">AI model</p>
            <p className="mt-2"><Badge tone={o.ai.ok ? "green" : "red"}>{o.ai.ok ? `${o.ai.label || "Ollama"} ${o.ai.version}` : "Unavailable"}</Badge></p>
            {o.ai.ok ? <><p className="mt-2">Active model: <span className="font-mono">{o.active_model}</span></p>{o.ai.budget ? null : <p className="text-ink-2">Loaded: {o.ai.loaded.map((l: any) => l.name).join(", ") || "none (loads on first request)"}</p>}</> : <p className="mt-2 text-margin">{o.ai.error}</p>}
            {o.ai.budget && <Budget b={o.ai.budget} />}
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
