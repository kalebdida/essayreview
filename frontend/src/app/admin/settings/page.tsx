"use client";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Button, Card, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";

export default function AdminSettings() {
  const { data: s, setData, error } = useFetch<any>("/admin/settings");
  const { data: flags, reload: rf } = useFetch<any[]>("/admin/flags");
  const { data: invites, reload: ri } = useFetch<any[]>("/admin/invites");
  const [msg, setMsg] = React.useState<string | null>(null);
  const [uses, setUses] = React.useState(5);
  if (!s) return <AppShell admin><Spinner error={error} /></AppShell>;
  return (
    <AppShell admin>
      <PageHeader eyebrow="Administration" title="Settings & flags" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="space-y-4 p-6">
          <h2 className="font-display text-xl">Quotas & queue</h2>
          <Field label="Reviews per user per 30 days" hint="Local inference uses real hardware. Never promise unlimited reviews."><Input type="number" value={s.reviews_per_30_days} onChange={(e) => setData({ ...s, reviews_per_30_days: Number(e.target.value) })} /></Field>
          <Field label="Concurrent reviews" hint="On a 16 GB CPU laptop, keep this at 1."><Input type="number" min={1} max={8} value={s.concurrency} onChange={(e) => setData({ ...s, concurrency: Number(e.target.value) })} /></Field>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={s.require_invite} onChange={(e) => setData({ ...s, require_invite: e.target.checked })} /> Require an invitation code to register</label>
          <Button onClick={async () => { setData(await api("/admin/settings", { method: "PUT", json: { reviews_per_30_days: s.reviews_per_30_days, concurrency: s.concurrency, require_invite: s.require_invite } })); setMsg("Saved."); }}>Save</Button>
          {msg && <span className="ml-3 text-sm text-sage">{msg}</span>}
          <p className="text-xs text-ink-3">Max essay length {s.max_essay_words} words · max upload {s.max_upload_mb} MB · context {s.llm_num_ctx} tokens · timeout {s.llm_timeout_seconds}s (set in backend/.env).</p>
        </Card>
        <Card className="space-y-3 p-6">
          <h2 className="font-display text-xl">Feature flags</h2>
          {(flags || []).map((f) => (
            <label key={f.key} className="flex items-start gap-3 border-t border-rule pt-3 text-sm first:border-0 first:pt-0">
              <input type="checkbox" className="mt-1" checked={f.enabled} onChange={async (e) => { await api(`/admin/flags/${f.key}`, { method: "PUT", json: { enabled: e.target.checked } }); rf(); }} />
              <span><span className="font-mono text-xs">{f.key}</span><br /><span className="text-ink-2">{f.description}</span></span>
            </label>))}
        </Card>
        <Card className="space-y-3 p-6 lg:col-span-2">
          <h2 className="font-display text-xl">Invitation codes</h2>
          <div className="flex items-end gap-2"><Field label="Uses"><Input type="number" className="w-24" value={uses} onChange={(e) => setUses(Number(e.target.value))} /></Field><Button onClick={async () => { await api("/admin/invites", { method: "POST", json: { uses } }); ri(); }}>Generate</Button></div>
          <ul className="space-y-1 text-sm">{(invites || []).map((i) => <li key={i.id} className="flex items-center gap-3"><code className="rounded bg-paper-2 px-2 py-0.5">{i.code}</code><span className="text-ink-3">{i.uses_left} uses left</span><button className="text-xs text-margin" onClick={async () => { await api(`/admin/invites/${i.id}`, { method: "DELETE" }); ri(); }}>revoke</button></li>)}</ul>
        </Card>
      </div>
    </AppShell>
  );
}
