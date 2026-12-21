"use client";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Empty, PageHeader, Spinner } from "@/components/ui";

export default function Errors() {
  const { data } = useFetch<any[]>("/admin/errors");
  return (
    <AppShell admin>
      <PageHeader eyebrow="Administration" title="Application errors">Unexpected failures in reviews and ingestion. Expected conditions (e.g. model not installed) are shown to users and not logged here.</PageHeader>
      {!data ? <Spinner /> : !data.length ? <Empty title="No errors recorded" /> : (
        <div className="space-y-2">{data.map((e) => (
          <details key={e.id} className="rounded-xl border border-rule bg-card px-4 py-3 text-sm"><summary className="cursor-pointer"><span className="font-mono text-xs text-ink-3">{new Date(e.created_at).toLocaleString()} · {e.where}</span> — {e.message}</summary>
            <pre className="mt-2 overflow-x-auto whitespace-pre-wrap text-xs text-ink-2">{e.detail}</pre></details>))}</div>)}
    </AppShell>
  );
}
