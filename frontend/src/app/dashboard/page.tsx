"use client";
import { AlertTriangle, ArrowRight, Plus } from "lucide-react";
import * as React from "react";
import Link from "@/components/link";
import { useAuth, useFetch } from "@/components/auth";
import { Welcoming } from "@/components/install";
import { OnDesk } from "@/components/guide/on-desk";
import { InviteCard } from "@/components/invite";
import { AnimatedNumber } from "@/components/motion";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, Empty, PageHeader, Spinner, Stat } from "@/components/ui";

import { CATEGORY_LABELS, fmtDate, READINESS } from "@/lib/api";

export default function Dashboard() {
  const { data, loading } = useFetch<any>("/me/dashboard");
  const { user } = useAuth();
  return (
    <AppShell>
      <PageHeader title={user?.name ? `${user.name}’s desk` : "Your desk"} actions={<Button asChild className="max-lg:hidden"><Link href="/essays/new"><Plus size={21} /> New essay</Link></Button>} />
      {loading || !data ? <Spinner /> : (
        <div className="space-y-10">
          <Welcoming />
          {!data.ai.ok && <Card className="flex items-start gap-3 border-margin/40 bg-margin-soft/40 p-4">
            <AlertTriangle className="mt-0.5 shrink-0 text-margin" size={23} />
            <div className="text-sm">
              <p className="font-semibold">{data.ai.waiting ? "Reviews aren't switched on yet" : "Reviews are unavailable right now"}</p>
              <p className="text-ink-2">{data.ai.message + (/keep editing/.test(data.ai.message) ? "" : data.ai.waiting ? " You can already write and edit." : " You can still write and edit.")}{data.ai.waiting && user?.role === "admin" && <> <Link className="font-semibold text-hi underline-offset-4 hover:underline" href="/admin/models">See what&rsquo;s missing</Link></>}</p>
            </div>
          </Card>}
          <OnDesk rows={data.guides} before={data.essays.length > 0} />
          {user?.role === "admin" && <InviteCard />}
          <div className="stagger grid grid-cols-2 gap-4 md:grid-cols-4">{([["/essays", "Reviews left", <AnimatedNumber key="n" value={data.usage.remaining} />, `of ${data.usage.limit} in ${data.usage.window_days} days`, "#ffe14d"], ["/essays", "Suggestions to decide", <AnimatedNumber key="n" value={data.pending_suggestions} />, "in your essays", "#ff6fae"],
            ["/academy", "Lessons finished", <React.Fragment key="n"><AnimatedNumber value={data.academy.completed} /><span className="text-ink-3">/{data.academy.total}</span></React.Fragment>, "in the Academy", "#5fe8b5"], ["/library", "Saved for later", <AnimatedNumber key="n" value={data.saved_count} />, "in your library", "#7cc4ff"]] as [string, string, React.ReactNode, string, string][]).map(([href, label, value, hint, pen]) => (
            <Link key={label} href={href} style={{ "--pen": pen } as React.CSSProperties} className="surface lift pane focus-ring block rounded-2xl border border-rule/60 p-5 md:p-6"><Stat label={label} value={value} hint={hint} /></Link>))}
          </div>
          <div className="grid gap-10 lg:grid-cols-[1.4fr_1fr] [&>*]:min-w-0">
            <section>
              <h2 className="mb-3 font-display text-2xl font-bold">Recent drafts</h2>
              {data.essays.length === 0 ? <Empty title="No essays yet" action={<Button asChild><Link href="/essays/new">Start your first essay</Link></Button>}>Paste a draft or upload a document to begin. If you want to see first what comes back, <Link href="/example" className="font-semibold text-hi underline-offset-4 hover:underline">read an example review</Link>.</Empty> : (
                <div className="stagger divide-y divide-rule/70 overflow-hidden rounded-2xl border border-rule/70 bg-card/80">
                  {data.essays.map((e: any) => (
                    <Link key={e.id} href={`/essays/${e.id}`} className="group flex items-center justify-between gap-4 px-5 py-4 transition hover:bg-paper-2/60">
                      <div className="min-w-0"><p className="line-clamp-2 font-serif text-xl leading-snug transition group-hover:translate-x-1 group-hover:text-hi">{e.title}</p><p className="mt-0.5 text-sm text-ink-3">{CATEGORY_LABELS[e.category]}, edited {fmtDate(e.updated_at)}</p></div>
                      <span className={`shrink-0 text-sm tabular-nums ${e.word_limit && e.word_count > e.word_limit ? "text-margin" : "text-ink-2"}`}>{e.word_count}{e.word_limit ? ` / ${e.word_limit}` : ""} words</span>
                    </Link>
                  ))}
                </div>)}
            </section>
            <section className="space-y-8">
              <div>
                <h2 className="mb-3 font-display text-2xl font-bold">Recent reviews</h2>
                {data.reviews.length === 0 ? <p className="text-base text-ink-2">Here you’ll find what MARGIN said about your drafts.</p> : (
                  <ul className="stagger space-y-2">{data.reviews.map((r: any) => (
                    <li key={r.id}><Link href={`/reviews/${r.id}`} className="lift pane flex items-center justify-between gap-3 rounded-2xl border border-rule/60 px-5 py-4 text-base">
                      <span className="min-w-0"><span className="line-clamp-2 font-serif text-lg leading-snug">{r.essay_title}</span>
                        <span className="block text-sm text-ink-3 first-letter:uppercase">{r.mode.replace(/_/g, " ")}, {fmtDate(r.created_at)}</span></span>
                      {r.readiness ? <span className={`group inline-flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1 text-sm font-semibold ${READINESS[r.readiness].tone}`}>{READINESS[r.readiness].label}</span> : <Badge>{r.status}</Badge>}
                    </Link></li>))}</ul>)}
              </div>
              <div>
                <h2 className="mb-3 font-display text-2xl font-bold">Deadlines</h2>
                {data.upcoming_deadlines.length === 0 ? <p className="text-base text-ink-2">Add deadlines to essays in your <Link href="/projects" className="underline">applications</Link>.</p> : (
                  <ul className="space-y-1 text-base">{data.upcoming_deadlines.map((d: any) => (
                    <li key={d.id} className="flex min-h-10 items-center justify-between gap-4"><Link href={`/essays/${d.id}`} className="hover:underline">{d.institution ? `${d.institution}: ` : ""}{d.title}</Link><span className="tabular-nums text-ink-2">{d.deadline}</span></li>))}</ul>)}
              </div>
              <div className="space-y-3">{[["/library", "Library", "Ask the books", "bg-ochre"], ["/academy", "Writing Academy", "Continue learning", "bg-hi"]].map(([href, where, what, color]) => (
                <Link key={href} href={href} className={`group flex items-center justify-between rounded-2xl p-5 text-paper lift ${color}`}>
                  <span><span className="block text-base font-medium text-paper/80">{where}</span><span className="font-display text-2xl font-bold">{what}</span></span>
                  <ArrowRight size={28} className="transition duration-300 group-hover:translate-x-1.5" />
                </Link>))}</div>
            </section>
          </div>
        </div>)}
    </AppShell>
  );
}
