"use client";
import Link from "@/components/link";
import { useFetch } from "@/components/auth";
import { AnimatedNumber, FillBar } from "@/components/motion";
import { AppShell } from "@/components/shell";
import { Badge, Card, PageHeader, Spinner, Stat } from "@/components/ui";

type Spent = { spent_usd: number; limit_usd: number; calls: number; last_day: { share_used: number; calls: number; back_in_hours: number | null } | null };

/** What the hosted model has used, against the limit that comes first: the allowance for 24 hours, or this month's amount. */
function Budget({ b }: { b: Spent }) {
  const d = b.last_day;
  const share = d ? d.share_used : Math.min(1, b.spent_usd / Math.max(b.limit_usd, 0.01));
  return (
    <div className="mt-3">
      <p className="flex justify-between gap-4"><span>{d ? `${Math.round(share * 100)}% of the allowance for 24 hours` : `$${b.spent_usd.toFixed(2)} of $${b.limit_usd.toFixed(2)} this month`}</span><span className="whitespace-nowrap text-ink-3">{(d ?? b).calls.toLocaleString()} calls</span></p>
      <div role="meter" aria-label={d ? "Share of the AI's allowance used in the last 24 hours" : "Share of this month's AI budget used"} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(share * 100)} className="mt-2 h-3 overflow-hidden rounded-sm bg-paper-2">
        <div className="h-full" style={{ width: `${share * 100}%`, background: share > 0.85 ? "#ff6fae" : "#5fe8b5" }} />
      </div>
      <p className="mt-2 text-base text-ink-3">{d ? `The last 24 hours count. ${d.back_in_hours ? `There is room for a review again in about ${d.back_in_hours} ${d.back_in_hours === 1 ? "hour" : "hours"}.` : "At the limit, reviews pause until enough of it is a day old."}` : "At the limit, reviews pause until next month."} Nothing more is sent.</p>
    </div>
  );
}

const STATUS: Record<string, string> = { completed: "finished", failed: "didn’t work", cancelled: "stopped", queued: "waiting", running: "being written" };

export default function AdminHome() {
  const { data: o } = useFetch<any>("/admin/overview");
  const { data: kb } = useFetch<any>("/knowledge/stats");
  const paused = o && (o.ai.budget?.last_day?.back_in_hours || (!o.ai.ok && !!o.ai.budget)), share = o && o.server.memory_mb / o.server.memory_of_mb;
  return (
    <AppShell admin>
      <PageHeader title="Control center" />
      {!o ? <Spinner /> : (<div className="space-y-8">
        <div className="stagger grid grid-cols-2 gap-4 md:grid-cols-4">
          {[["People", o.users, "/admin/users", "who has joined"], ["Essays", o.essays, "/admin/users", "in all accounts"], ["Reviews this week", o.reviews_last_7_days, "/admin/quality", o.avg_review_seconds ? `${o.avg_review_seconds} seconds on average` : "none yet"], ["Errors this week", o.errors_last_7_days, "/admin/errors", o.errors_last_7_days ? "have a look" : "all quiet"]].map(([label, n, href, hint]) => (
            <Link key={label} href={href} className="lift pane rounded-2xl border border-rule/60 p-5"><Stat label={label} value={<AnimatedNumber value={n} />} hint={hint} /></Link>))}
        </div>
        <div className="stagger grid gap-4 lg:grid-cols-3">
          <Card className="surface p-6 text-lg md:p-7"><div className="flex items-center justify-between gap-3"><h2 className="font-display text-2xl font-bold">The AI</h2><Badge tone={paused ? "ochre" : o.ai.ok ? "green" : "red"}>{paused ? "Taking a break" : o.ai.ok ? "Working" : "Not reachable"}</Badge></div>
            {o.ai.ok ? <p className="mt-3 text-ink-2">{o.ai.label || "Ollama"} {o.ai.version} runs <span className="break-words font-semibold text-ink">{o.active_model.split("/").pop()}</span>.</p> : <p className={`mt-3 ${paused ? "text-ink-2" : "text-margin"}`}>{o.ai.error}</p>}
            {o.ai.budget && <Budget b={o.ai.budget} />}
            <Link href="/admin/models" className="focus-ring mt-2 inline-flex min-h-11 items-center rounded font-semibold text-hi hover:underline">Settings of the AI</Link></Card>
          <Card className="surface p-6 text-lg md:p-7"><h2 className="font-display text-2xl font-bold">MARGIN&rsquo;s server</h2>
            <p className="mt-3 text-ink-2">Uses {o.server.memory_mb.toLocaleString()} of its {o.server.memory_of_mb.toLocaleString()} MB of memory.</p>
            <FillBar className="mt-3 !h-3" value={share} color={share > 0.9 ? "bg-margin" : "bg-sage"} />
            <p className="mt-3 text-base text-ink-3">{share > 0.9 ? "That is tight. If pages become slow, a bigger server helps." : "That is fine."}</p></Card>
          <Card className="surface p-6 text-lg md:p-7"><h2 className="font-display text-2xl font-bold">The library</h2>
            {kb && <p className="mt-3 text-ink-2">{kb.sources} books and texts, cut into {kb.chunks.toLocaleString()} passages that MARGIN can look up.{kb.by_status.pending ? ` ${kb.by_status.pending} of them wait to be read in full.` : ""}</p>}
            <Link href="/admin/knowledge" className="focus-ring mt-2 inline-flex min-h-11 items-center rounded font-semibold text-hi hover:underline">Open the library</Link></Card>
        </div>
        <p className="text-lg text-ink-2">{Object.entries(o.reviews_by_status).length ? `All reviews so far: ${Object.entries(o.reviews_by_status).map(([k, v]) => `${v} ${STATUS[k] || k}`).join(", ")}.` : "No reviews yet."}</p>
      </div>)}
    </AppShell>
  );
}
