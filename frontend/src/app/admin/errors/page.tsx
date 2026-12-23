"use client";
import { ChevronDown } from "lucide-react";
import { useFetch } from "@/components/auth";
import { useSome } from "@/components/browse";
import { AppShell } from "@/components/shell";
import { Empty, PageHeader, Spinner } from "@/components/ui";

const during = (where: string) => /^review:/.test(where) ? "While writing a review" : /^ingest:/.test(where) ? "While reading a file" : where;

export default function Errors() {
  const { data, error } = useFetch<any[]>("/admin/errors"), { some, more } = useSome(data ?? [], 10);
  return (
    <AppShell admin>
      <PageHeader title="Errors">What went wrong on the server or on somebody&rsquo;s device, newest first. It never contains what a student wrote.</PageHeader>
      {!data ? <Spinner error={error} /> : !data.length ? <Empty title="Nothing went wrong" /> : <>
        <div className="stagger space-y-3">{some.map((e) => (
          <details key={e.id} className="group pane rounded-2xl border border-rule/60 transition-colors hover:border-ink-3"><summary className="focus-ring flex cursor-pointer list-none items-center gap-4 rounded-2xl px-5 py-4 [&::-webkit-details-marker]:hidden">
            <span className="min-w-0 flex-1"><span className="block break-words text-lg font-semibold leading-snug">{e.message}</span><span className="block break-words text-base text-ink-3">{during(e.where)}, {new Date(e.created_at).toLocaleString()}</span></span><ChevronDown size={24} className="shrink-0 text-ink-2 transition-transform duration-300 group-open:rotate-180" /></summary>
            <pre className="overflow-x-auto whitespace-pre-wrap break-words px-5 pb-5 text-sm text-ink-2">{e.detail || "Nothing more is known about it."}</pre></details>))}</div>{more}</>}
    </AppShell>
  );
}
