"use client";
import { Zap } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { FillBar } from "@/components/motion";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, ErrorNote, PageHeader, Spinner, WideTable } from "@/components/ui";
import { api } from "@/lib/api";

function Used({ name, value, max, children }: { name: string; value: number; max: number; children: React.ReactNode }) {
  return <div><p className="flex flex-wrap justify-between gap-x-4 text-lg"><span className="font-semibold">{name}</span><span className="tabular-nums text-ink-2">{children}</span></p><FillBar className="mt-2 !h-3" value={value} max={max || 1} color={value / (max || 1) > 0.9 ? "bg-margin" : "bg-sage"} /></div>;
}

export default function Models() {
  const { data, reload, error } = useFetch<any>("/admin/models");
  const [msg, setMsg] = React.useState<string | null>(null), [err, setErr] = React.useState<string | null>(null), [busy, setBusy] = React.useState<string | null>(null);
  const run = async (key: string, fn: () => Promise<string | void>) => { setBusy(key); setErr(null); setMsg(null); try { setMsg((await fn()) || null); reload(); } catch (e: any) { setErr(e.message); } setBusy(null); };
  if (!data) return <AppShell admin><Spinner error={error} /></AppShell>;
  const h = data.health, budget = h.budget, day = budget?.last_day, rests = day?.back_in_hours, company = data.hosted ? h.label : "Ollama";
  return (
    <AppShell admin>
      <PageHeader title="AI model">{data.hosted ? `Reviews are written by an open model on ${company}’s servers. When its allowance is used up, MARGIN tells the student and waits. It never spends more than the limit.`
        : "Reviews are written by an open model on this machine. When it isn’t running, MARGIN says so. It never moves to a paid service by itself."}</PageHeader>
      <Card className="surface mb-10 p-6 md:p-8">
        <Badge tone={rests ? "ochre" : h.ok ? "green" : "red"} className="!text-base">{rests ? "Taking a break" : data.hosted ? `${company} ${h.ok ? "is connected" : "can’t be reached"}` : h.ok ? `Ollama ${h.version} running` : "Ollama isn’t running"}</Badge>
        <h2 className="mt-4 break-words font-display text-3xl font-bold leading-tight md:text-4xl">{data.active_model.split("/").pop()}</h2>
        <p className="mt-1 text-lg text-ink-2">It writes the reviews. {data.embedding_model.split("/").pop()} finds the right pages in your books.</p>
        {!h.ok && <p className="mt-3 text-lg text-margin">{h.error}{!data.hosted && <> Install it from ollama.com, then run <code>ollama serve</code>.</>}</p>}
        {budget && <div className="mt-7 grid gap-x-12 gap-y-6 md:grid-cols-2">
          {day && <Used name="In the last 24 hours" value={day.share_used} max={1}>{Math.round(day.share_used * 100)}% of the allowance</Used>}
          <Used name="This month, at list prices" value={budget.spent_usd} max={budget.limit_usd}>${budget.spent_usd.toFixed(2)} of ${budget.limit_usd.toFixed(2)}</Used></div>}
        {!!rests && <p className="mt-5 text-lg text-ink-2">There is room for a review again in about {rests} {rests === 1 ? "hour" : "hours"}.</p>}
        <div className="mt-7 flex flex-wrap items-center gap-4"><Button variant="outline" disabled={!!busy} onClick={() => run("test", async () => { const r = await api<any>("/admin/models/test", { method: "POST" }); return `It answered in ${(r.duration_ms / 1000).toFixed(1)} seconds.`; })}>{busy === "test" ? <><Spinner /> Asking it</> : <><Zap size={21} /> Try it now</>}</Button>
          {msg && <p role="status" className="animate-rise text-lg font-semibold text-sage">{msg}</p>}</div>
        {err && <div className="mt-4"><ErrorNote error={err} /></div>}
      </Card>
      {(!data.hosted || data.catalog.length > 1) && <>
        <h2 className="mb-4 font-display text-3xl font-bold">Models to choose from</h2>
        <WideTable label="Models to choose from">
          <thead><tr><th>Model</th><th>License</th>{!data.hosted && <th>Memory</th>}<th>Good to know</th><th><span className="sr-only">Choose</span></th></tr></thead>
          <tbody>{data.catalog.map((m: any) => (
            <tr key={m.name}>
              <td className="py-4 font-mono">{m.name}{m.name === data.active_model && <Badge tone="ink" className="ml-2">active</Badge>}</td>
              <td className="py-4">{m.license}</td>{!data.hosted && <td className="py-4">{m.approx_ram_gb} GB</td>}<td className="min-w-64 max-w-md py-4 text-ink-2">{m.notes}</td>
              <td className="py-4 text-right">{m.installed ? (m.name !== data.active_model && <Button size="sm" onClick={() => run(m.name, () => api("/admin/models/active", { method: "PUT", json: { model: m.name } }).then(() => {}))}>Use</Button>) : data.hosted ? <span className="text-ink-3">Not offered</span> :
                <Button size="sm" variant="outline" disabled={!!busy} onClick={() => run(m.name, () => api("/admin/models/pull", { method: "POST", json: { model: m.name } }).then(() => {}))}>{busy === m.name ? <><Spinner /> Downloading</> : "Download"}</Button>}</td>
            </tr>))}</tbody></WideTable></>}
      <p className="mt-6 text-base text-ink-3">{data.hosted ? "The company, its key and the limits are set on the server." : "How much a model may read and write at once is set on the server."} The file docs/MODELS.md explains how.</p>
    </AppShell>
  );
}
