"use client";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Button, Card, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";

const SWITCH: Record<string, [name: string, about: string]> = {
  registration_open: ["New people can join", "Off: only those who have an account can sign in."],
  rag: ["Reviews use your books", "What stands in the library, and the principles MARGIN took from it."],
  auto_cards: ["Use new principles at once", "Off: what MARGIN reads in a book waits for your yes under Principles."],
  example_library: ["Students see example essays", "Only the ones that may be shown."],
  application_map: ["Compare the essays of one application", "Students see what their essays tell together, and what they repeat."],
  writing_profile: ["Writing profiles", "A student can let MARGIN remember their habits. It asks them first."],
};

function Switch({ on, onChange, name, about }: { on: boolean; onChange: (on: boolean) => void; name: string; about: string }) {
  return <label className="flex cursor-pointer items-start gap-4 border-t border-rule/50 py-4 first:border-t-0"><input type="checkbox" className="mt-0.5" checked={on} onChange={(e) => onChange(e.target.checked)} /><span><span className="block text-lg font-semibold leading-snug">{name}</span><span className="block text-base leading-relaxed text-ink-2">{about}</span></span></label>;
}

export default function AdminSettings() {
  const { data: s, setData, error } = useFetch<any>("/admin/settings");
  const { data: flags, reload: rf } = useFetch<any[]>("/admin/flags");
  const { data: invites, reload: ri } = useFetch<any[]>("/admin/invites");
  const [msg, setMsg] = React.useState<string | null>(null);
  const [uses, setUses] = React.useState(5);
  if (!s) return <AppShell admin><Spinner error={error} /></AppShell>;
  return (
    <AppShell admin>
      <PageHeader title="Site settings" />
      <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-6 lg:grid-cols-2">
        <Card className="p-6 md:p-7">
          <h2 className="mb-2 font-display text-2xl font-bold">What is on</h2>
          {(flags || []).map((f) => <Switch key={f.key} on={f.enabled} name={SWITCH[f.key]?.[0] ?? f.key} about={SWITCH[f.key]?.[1] ?? f.description} onChange={async (on) => { await api(`/admin/flags/${f.key}`, { method: "PUT", json: { enabled: on } }); rf(); }} />)}
        </Card>
        <div className="space-y-6">
          <Card className="space-y-5 p-6 md:p-7">
            <h2 className="font-display text-2xl font-bold">Reviews</h2>
            <Field label="For each person in 30 days"><Input type="number" min={0} value={s.reviews_per_30_days} onChange={(e) => setData({ ...s, reviews_per_30_days: Number(e.target.value) })} /></Field>
            <Field label="At the same time" hint="The others wait in line until one is finished."><Input type="number" min={1} max={8} value={s.concurrency} onChange={(e) => setData({ ...s, concurrency: Number(e.target.value) })} /></Field>
            <Switch on={s.require_invite} name="Ask for a code when somebody joins" about="You make the codes below." onChange={(on) => setData({ ...s, require_invite: on })} />
            <div className="flex flex-wrap items-center gap-4"><Button onClick={async () => { setData(await api("/admin/settings", { method: "PUT", json: { reviews_per_30_days: s.reviews_per_30_days, concurrency: s.concurrency, require_invite: s.require_invite } })); setMsg("Saved."); }}>Save</Button>
              {msg && <span role="status" className="animate-rise text-base font-semibold text-sage">{msg}</span>}</div>
            <p className="text-base text-ink-3">An essay can have {s.max_essay_words.toLocaleString()} words, a file {s.max_upload_mb} MB. These limits are set on the server.</p>
          </Card>
          <Card className="space-y-5 p-6 md:p-7">
            <h2 className="font-display text-2xl font-bold">Codes</h2>
            <div className="flex flex-wrap items-end gap-3"><Field label="For how many people" className="w-44"><Input type="number" min={1} value={uses} onChange={(e) => setUses(Number(e.target.value))} /></Field><Button variant="outline" onClick={async () => { await api("/admin/invites", { method: "POST", json: { uses } }); ri(); }}>Make a code</Button></div>
            {!!invites?.length && <ul>{invites.map((i) => <li key={i.id} className="flex flex-wrap items-center gap-x-4 border-t border-rule/50 py-2 text-lg first:border-t-0"><code className="rounded bg-paper-2 px-3 py-1 font-bold">{i.code}</code><span className="mr-auto text-base text-ink-3">for {i.uses_left} more</span><Button size="sm" variant="ghost" className="!text-margin" onClick={async () => { await api(`/admin/invites/${i.id}`, { method: "DELETE" }); ri(); }}>Delete it</Button></li>)}</ul>}
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
