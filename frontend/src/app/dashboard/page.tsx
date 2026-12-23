"use client";
import { AlertTriangle, ArrowRight, CheckCircle2, Plus } from "lucide-react";
import Link from "next/link";
import { useAuth, useFetch } from "@/components/auth";
import { useAi } from "@/components/ai";
import { AnimatedNumber } from "@/components/motion";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, Empty, PageHeader, Spinner, Stat } from "@/components/ui";

import { CATEGORY_LABELS, fmtDate, READINESS } from "@/lib/api";

export default function Dashboard() {
  const { data, loading } = useFetch<any>("/me/dashboard");
  const ai = useAi();
  const { user } = useAuth();
  return (
    <AppShell>
      <PageHeader eyebrow="Workspace" title="Your desk" actions={<Button asChild><Link href="/essays/new"><Plus size={16} /> New essay</Link></Button>} />
      {loading || !data ? <Spinner /> : (
        <div className="space-y-8">
          <Card className={`flex items-start gap-3 p-4 ${data.ai.ok ? "" : "border-margin/40 bg-margin-soft/40"}`}>
            {data.ai.ok ? <CheckCircle2 className="mt-0.5 shrink-0 text-sage" size={18} /> : <AlertTriangle className="mt-0.5 shrink-0 text-margin" size={18} />}
            <div className="text-sm">
              <p className="font-semibold">{data.ai.ok ? "The AI model is ready" : data.ai.waiting ? "Reviews aren't switched on yet" : "Reviews are unavailable right now"}</p>
              <p className="text-ink-2">{!data.ai.ok ? data.ai.message + (/keep editing/.test(data.ai.message) ? "" : data.ai.waiting ? " You can already write and edit." : " You can still write and edit.") : ai?.hosted ? `Reviews are written by an open-weight model on ${ai.by}'s servers.` : ai ? "Reviews run on our own open-weight model. Notes start to appear within seconds; a full review takes a couple of minutes." : null}{data.ai.waiting && user?.role === "admin" && <> <Link className="font-semibold text-hi underline-offset-4 hover:underline" href="/admin/models">See what&rsquo;s missing</Link></>}</p>
            </div>
          </Card>
          <div className="stagger grid grid-cols-2 gap-4 md:grid-cols-4">
            <Card className="lift p-5"><Stat label="Reviews left" value={<AnimatedNumber value={data.usage.remaining} />} hint={`of ${data.usage.limit} per ${data.usage.window_days} days in the free beta`} /></Card>
            <Card className="lift p-5"><Stat label="Pending suggestions" value={<AnimatedNumber value={data.pending_suggestions} />} hint="across your essays" /></Card>
            <Card className="lift p-5"><Stat label="Academy" value={<><AnimatedNumber value={data.academy.completed} /><span className="text-ink-3">/{data.academy.total}</span></>} hint="modules completed" /></Card>
            <Card className="lift p-5"><Stat label="Saved resources" value={<AnimatedNumber value={data.saved_count} />} hint={<Link className="underline" href="/library">open library</Link>} /></Card>
          </div>
          <div className="grid gap-8 lg:grid-cols-[1.4fr_1fr]">
            <section>
              <h2 className="mb-3 font-display text-2xl font-bold">Recent drafts</h2>
              {data.essays.length === 0 ? <Empty title="No essays yet" action={<Button asChild><Link href="/essays/new">Start your first essay</Link></Button>}>Paste a draft or upload a document to begin. If you want to see first what comes back, <Link href="/example" className="font-semibold text-hi underline-offset-4 hover:underline">read an example review</Link>.</Empty> : (
                <div className="stagger divide-y divide-rule/70 overflow-hidden rounded-2xl border border-rule/70 bg-card/80">
                  {data.essays.map((e: any) => (
                    <Link key={e.id} href={`/essays/${e.id}`} className="group flex items-center justify-between gap-4 px-5 py-4 transition hover:bg-paper-2/60">
                      <div className="min-w-0"><p className="truncate font-serif text-lg transition group-hover:translate-x-1 group-hover:text-hi">{e.title}</p><p className="text-xs text-ink-3">{CATEGORY_LABELS[e.category]} · edited {fmtDate(e.updated_at)}</p></div>
                      <span className={`shrink-0 text-sm tabular-nums ${e.word_limit && e.word_count > e.word_limit ? "text-margin" : "text-ink-2"}`}>{e.word_count}{e.word_limit ? ` / ${e.word_limit}` : ""} words</span>
                    </Link>
                  ))}
                </div>)}
            </section>
            <section className="space-y-8">
              <div>
                <h2 className="mb-3 font-display text-2xl font-bold">Recent reviews</h2>
                {data.reviews.length === 0 ? <p className="text-sm text-ink-3">No reviews yet.</p> : (
                  <ul className="stagger space-y-2">{data.reviews.map((r: any) => (
                    <li key={r.id}><Link href={`/reviews/${r.id}`} className="flex items-center justify-between gap-3 lift rounded-xl border border-rule/70 bg-card/80 px-4 py-3 text-sm">
                      <span className="min-w-0"><span className="block truncate font-serif text-base">{r.essay_title}</span>
                        <span className="block text-xs text-ink-3 first-letter:uppercase">{r.mode.replace(/_/g, " ")}, {fmtDate(r.created_at)}</span></span>
                      {r.readiness ? <span className={`group inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${READINESS[r.readiness].tone}`}>{READINESS[r.readiness].label}</span> : <Badge>{r.status}</Badge>}
                    </Link></li>))}</ul>)}
              </div>
              <div>
                <h2 className="mb-3 font-display text-2xl font-bold">Deadlines</h2>
                {data.upcoming_deadlines.length === 0 ? <p className="text-sm text-ink-3">Add deadlines to essays in your <Link href="/projects" className="underline">applications</Link>.</p> : (
                  <ul className="space-y-1.5 text-sm">{data.upcoming_deadlines.map((d: any) => (
                    <li key={d.id} className="flex justify-between"><Link href={`/essays/${d.id}`} className="hover:underline">{d.institution ? `${d.institution} — ` : ""}{d.title}</Link><span className="tabular-nums text-ink-2">{d.deadline}</span></li>))}</ul>)}
              </div>
              <div className="space-y-3">{[["/library", "Library", "Ask the books", "bg-ochre"], ["/academy", "Writing Academy", "Continue learning", "bg-hi"]].map(([href, where, what, color]) => (
                <Link key={href} href={href} className={`group flex items-center justify-between rounded-2xl p-5 text-paper lift ${color}`}>
                  <span><span className="block text-xs text-paper/75">{where}</span><span className="font-display text-xl font-bold">{what}</span></span>
                  <ArrowRight className="transition group-hover:translate-x-1" />
                </Link>))}</div>
            </section>
          </div>
        </div>)}
    </AppShell>
  );
}
