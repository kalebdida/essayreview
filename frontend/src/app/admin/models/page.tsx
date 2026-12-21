"use client";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, ErrorNote, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";

export default function Models() {
  const { data, reload } = useFetch<any>("/admin/models");
  const [msg, setMsg] = React.useState<string | null>(null);
  const [err, setErr] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState<string | null>(null);
  const run = async (key: string, fn: () => Promise<any>) => { setBusy(key); setErr(null); setMsg(null); try { const r = await fn(); if (r) setMsg(typeof r === "string" ? r : JSON.stringify(r)); reload(); } catch (e: any) { setErr(e.message); } setBusy(null); };
  if (!data) return <AppShell admin><Spinner /></AppShell>;
  return (
    <AppShell admin>
      <PageHeader eyebrow="Administration" title="Local AI & models">MARGIN only uses locally hosted open-weight models through Ollama. If the runtime is down, reviews fail with a clear message — they never fall back to a paid cloud API.</PageHeader>
      <Card className="mb-6 p-5 text-sm">
        <div className="flex flex-wrap items-center gap-3"><Badge tone={data.health.ok ? "green" : "red"}>{data.health.ok ? `Ollama ${data.health.version} running` : "Ollama unavailable"}</Badge>
          <span>Active review model: <span className="font-mono">{data.active_model}</span></span><span>Embeddings: <span className="font-mono">{data.embedding_model}</span></span></div>
        {!data.health.ok && <p className="mt-2 text-margin">{data.health.error} Install from ollama.com, then run <code>ollama serve</code>.</p>}
        <Button size="sm" variant="outline" className="mt-3" disabled={!!busy} onClick={() => run("test", async () => { const r = await api<any>("/admin/models/test", { method: "POST" }); return `OK in ${(r.duration_ms / 1000).toFixed(1)}s${r.tokens_per_second ? ` · ${r.tokens_per_second} tokens/s` : ""} · output ${r.output}`; })}>{busy === "test" ? <Spinner /> : "Run inference test"}</Button>
      </Card>
      <ErrorNote error={err} />{msg && <p className="mb-4 rounded-lg bg-sage-soft px-3 py-2 text-sm text-sage">{msg}</p>}
      <h2 className="mb-3 font-display text-2xl">Model catalog</h2>
      <div className="overflow-x-auto rounded-2xl border border-rule bg-card"><table className="w-full text-sm">
        <thead className="text-left text-xs uppercase tracking-wider text-ink-3"><tr><th className="px-4 py-3">Model</th><th>License</th><th>RAM</th><th>Notes</th><th /></tr></thead>
        <tbody>{data.catalog.map((m: any) => (
          <tr key={m.name} className="border-t border-rule align-top">
            <td className="px-4 py-3 font-mono">{m.name}{m.name === data.active_model && <Badge tone="ink" className="ml-2">active</Badge>}</td>
            <td className="py-3">{m.license}</td><td className="py-3">~{m.approx_ram_gb} GB</td><td className="max-w-sm py-3 text-ink-2">{m.notes}</td>
            <td className="py-3 pr-4 text-right">{m.installed ? (m.name !== data.active_model && <Button size="sm" onClick={() => run(m.name, () => api("/admin/models/active", { method: "PUT", json: { model: m.name } }))}>Use</Button>) :
              <Button size="sm" variant="outline" disabled={!!busy} onClick={() => run(m.name, () => api("/admin/models/pull", { method: "POST", json: { model: m.name } }))}>{busy === m.name ? <><Spinner /> Downloading…</> : "Download"}</Button>}</td>
          </tr>))}</tbody></table></div>
      <h2 className="mb-3 mt-8 font-display text-2xl">Installed on this machine</h2>
      <ul className="space-y-1 text-sm">{data.installed.map((m: any) => <li key={m.name} className="font-mono">{m.name} <span className="text-ink-3">· {m.size_gb} GB · {m.details?.quantization_level}</span></li>)}</ul>
      <p className="mt-6 text-xs text-ink-3">Context size, timeouts and generation limits are set in backend/.env (MARGIN_LLM_NUM_CTX, MARGIN_LLM_TIMEOUT_SECONDS, MARGIN_LLM_MAX_OUTPUT_TOKENS). See docs/MODELS.md.</p>
    </AppShell>
  );
}
