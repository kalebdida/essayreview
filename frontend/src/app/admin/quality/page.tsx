"use client";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Card, Empty, PageHeader, Spinner } from "@/components/ui";

export default function Quality() {
  const { data } = useFetch<any>("/admin/quality");
  const { data: usage } = useFetch<any>("/admin/usage");
  if (!data) return <AppShell admin><Spinner /></AppShell>;
  return (
    <AppShell admin>
      <PageHeader eyebrow="Administration" title="Review quality">Fluent output isn&rsquo;t proof of good reviewing. Track grounding accuracy, failures, latency, student ratings and offline evaluation runs.</PageHeader>
      <h2 className="mb-3 font-display text-2xl">By model (last 300 reviews)</h2>
      {data.by_model.length === 0 ? <Empty title="No reviews yet" /> : (
        <div className="overflow-x-auto rounded-2xl border border-rule bg-card"><table className="w-full text-sm">
          <thead className="text-left text-xs text-ink-3"><tr><th className="px-4 py-3">Model</th><th>Completed</th><th>Failed</th><th>Median time</th><th>Quote accuracy</th><th>Fabricated items dropped</th></tr></thead>
          <tbody>{data.by_model.map((m: any) => <tr key={m.model} className="border-t border-rule"><td className="px-4 py-3 font-mono">{m.model}</td><td>{m.completed}</td><td>{m.failed}</td><td>{m.median_seconds ?? "—"}s</td><td>{m.quote_accuracy != null ? `${Math.round(m.quote_accuracy * 100)}%` : "—"}</td><td>{m.fabricated_items_dropped}</td></tr>)}</tbody></table></div>)}
      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <Card className="p-5"><h3 className="font-display text-xl">Student feedback</h3><p className="mt-1 text-sm text-ink-2">{data.feedback.count} ratings{data.feedback.avg_rating ? ` · average ${data.feedback.avg_rating}/5` : ""}</p>
          <ul className="mt-3 space-y-2 text-sm">{data.feedback.recent.map((f: any, i: number) => <li key={i} className="border-t border-rule pt-2">{"★".repeat(f.rating)}{"☆".repeat(5 - f.rating)} <span className="text-ink-3">review #{f.review_id}</span>{f.comment && <p className="text-ink-2">{f.comment}</p>}</li>)}</ul></Card>
        <Card className="p-5"><h3 className="font-display text-xl">Evaluation runs</h3><p className="mt-1 text-xs text-ink-3">Run <code>python -m eval.run_eval --model qwen3:4b</code> in backend/ to add results.</p>
          {data.eval_runs.length === 0 ? <p className="mt-3 text-sm text-ink-3">No evaluation runs recorded yet.</p> : <ul className="mt-3 space-y-2 text-sm">{data.eval_runs.map((r: any, i: number) => <li key={i} className="border-t border-rule pt-2"><span className="font-mono">{r.model}</span>{r.label ? ` (${r.label})` : ""} · {r.overall != null ? `overall ${Math.round(r.overall * 100)}% on ${r.completed}/${r.fixtures} essays` : `${r.passed}/${r.total} checks passed`} · quote accuracy {Math.round((r.quote_accuracy || 0) * 100)}%{r.mean_seconds ? ` · ~${Math.round(r.mean_seconds / 60)} min per review` : ""} · {r.date}</li>)}</ul>}</Card>
      </div>
      {usage && <Card className="mt-6 p-5 text-sm"><h3 className="font-display text-xl">Reviews by mode (30 days)</h3><p className="mt-2 text-ink-2">{Object.entries(usage.reviews_by_mode).map(([k, v]) => `${k.replace(/_/g, " ")}: ${v}`).join(" · ") || "None"}</p></Card>}
    </AppShell>
  );
}
