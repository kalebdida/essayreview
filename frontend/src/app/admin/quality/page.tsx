"use client";
import { Star } from "lucide-react";
import { useFetch } from "@/components/auth";
import { useSome } from "@/components/browse";
import { AppShell } from "@/components/shell";
import { Card, Empty, PageHeader, Spinner, WideTable } from "@/components/ui";
import { cn, fmtDate } from "@/lib/api";

const pct = (n: number | null | undefined) => (n == null ? "" : `${Math.round(n * 100)}%`);

export default function Quality() {
  const { data, error } = useFetch<any>("/admin/quality"), { data: usage } = useFetch<any>("/admin/usage"), said = useSome<any>(data?.feedback.recent ?? [], 5);
  if (!data) return <AppShell admin><Spinner error={error} /></AppShell>;
  const f = data.feedback, modes = Object.entries<number>(usage?.reviews_by_mode ?? {});
  return (
    <AppShell admin>
      <PageHeader title="Review quality">A review that reads well isn&rsquo;t always a good one. So MARGIN counts whether every quote really stands in the essay, how long it takes, and what students say.</PageHeader>
      <h2 className="mb-4 font-display text-3xl font-bold">The last 300 reviews</h2>
      {data.by_model.length === 0 ? <Empty title="No reviews yet">The numbers appear here after the first one.</Empty> : (
        <WideTable label="Reviews by model">
          <thead><tr><th>Model</th><th>Finished</th><th>Failed</th><th>Usual time</th><th>Quotes that are real</th><th>Made-up notes thrown out</th></tr></thead>
          <tbody>{data.by_model.map((m: any) => <tr key={m.model}><td className="py-4 font-semibold">{(m.model || "unknown").split("/").pop()}</td><td className="tabular-nums">{m.completed}</td><td className="tabular-nums">{m.failed}</td><td className="tabular-nums">{m.median_seconds != null && `${m.median_seconds} seconds`}</td><td className="tabular-nums">{pct(m.quote_accuracy)}</td><td className="tabular-nums">{m.fabricated_items_dropped}</td></tr>)}</tbody></WideTable>)}
      {modes.length > 0 && <p className="mt-4 text-lg text-ink-2">Chosen in the last 30 days: {modes.map(([k, v]) => `${k} ${v}`).join(", ")}.</p>}
      <div className="mt-10 grid items-start gap-6 lg:grid-cols-2">
        <Card className="surface p-6 md:p-7"><h2 className="font-display text-2xl font-bold">What students say</h2>
          {!f.count ? <p className="mt-2 text-lg text-ink-2">Nobody has rated a review yet. The stars are at the end of each one.</p> : <><p className="mt-1 text-lg text-ink-2">{f.count} {f.count === 1 ? "rating" : "ratings"}, {f.avg_rating} of 5 on average</p>
            <ul className="mt-4">{said.some.map((r, i) => <li key={i} className="border-t border-rule/50 py-3.5 first:border-t-0"><span className="flex items-center gap-1" role="img" aria-label={`${r.rating} of 5 stars`}>{[1, 2, 3, 4, 5].map((n) => <Star key={n} size={20} className={cn(n <= r.rating ? "fill-hi text-hi" : "text-ink-3")} />)}<span className="ml-3 text-base text-ink-3">{fmtDate(r.created_at)}</span></span>{r.comment && <p className="mt-1 text-lg">{r.comment}</p>}</li>)}</ul>{said.more}</>}</Card>
        <Card className="surface p-6 md:p-7"><h2 className="font-display text-2xl font-bold">Tests with invented essays</h2><p className="mt-1 text-lg text-ink-2">Eight essays whose faults are known. The score says how many of them a model finds, and how well.</p>
          {data.eval_runs.length === 0 ? <p className="mt-4 text-base text-ink-3">None recorded on this server. <code>python -m eval.run_eval</code> adds one.</p> : <ul className="mt-4">{data.eval_runs.map((r: any, i: number) => <li key={i} className="border-t border-rule/50 py-3.5 first:border-t-0">
            <p className="flex justify-between gap-4 text-lg"><span className="min-w-0 truncate font-semibold">{(r.model || "").split("/").pop()}</span><span className="shrink-0 tabular-nums">{r.overall != null ? pct(r.overall) : `${r.passed} of ${r.total}`}</span></p>
            <p className="text-base text-ink-3">{[r.completed != null && `${r.completed} of ${r.fixtures} essays`, r.quote_accuracy != null && `${pct(r.quote_accuracy)} of the quotes real`, r.label, r.date].filter(Boolean).join(", ")}</p></li>)}</ul>}</Card>
      </div>
    </AppShell>
  );
}
