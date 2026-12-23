"use client";
import Link from "@/components/link";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { FillBar } from "@/components/motion";
import { AppShell } from "@/components/shell";
import { Button, Card, Empty, ErrorNote, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";

const many = (n: number, what: string) => `${n} ${what}${n === 1 ? "" : "s"}`;

export default function Projects() {
  const { data, loading, reload } = useFetch<any[]>("/projects");
  const [name, setName] = React.useState(""); const [cycle, setCycle] = React.useState(""); const [err, setErr] = React.useState<string | null>(null);
  const create = async (e: React.FormEvent) => { e.preventDefault(); try { await api("/projects", { method: "POST", json: { name, cycle } }); setName(""); setCycle(""); reload(); } catch (x: any) { setErr(x.message); } };
  return (
    <AppShell>
      <PageHeader title="Applications">Group essays by application cycle, track prompts, limits and deadlines, and see how your essays work together.</PageHeader>
      <form onSubmit={create} className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-end">
        <Field label="New project" className="flex-1"><Input required placeholder="e.g. Fall 2027 applications" value={name} onChange={(e) => setName(e.target.value)} /></Field>
        <Field label="Cycle (optional)" className="sm:w-48"><Input placeholder="2026–27" value={cycle} onChange={(e) => setCycle(e.target.value)} /></Field>
        <Button type="submit">Create</Button>
      </form>
      <ErrorNote error={err} />
      {loading ? <Spinner /> : !data?.length ? <Empty title="No application projects yet">Create one to organize essays by institution and deadline.</Empty> : (
        <div className="stagger grid gap-4 md:grid-cols-2">{data.map((p) => {
          const done = p.essays.filter((e: any) => ["final", "submitted"].includes(e.status)).length;
          return (
            <Link key={p.id} href={`/projects/${p.id}`} className="lift pane focus-ring rounded-3xl border border-rule/60 p-6 md:p-8">
              <h2 className="font-display text-3xl font-bold leading-tight">{p.name}</h2>
              <p className="mt-2 text-lg text-ink-2">{[p.cycle, many(p.essays.length, "essay"), p.institutions.length > 0 && many(p.institutions.length, "college")].filter(Boolean).join(", ")}</p>
              <FillBar className="mt-5 !h-3" value={p.essays.length ? done / p.essays.length : 0} color="bg-sage" />
              <p className="mt-2 text-base text-ink-3">{done === p.essays.length && done ? "All of them are finished." : `${done} of ${p.essays.length} finished`}</p>
            </Link>);
        })}</div>)}
    </AppShell>
  );
}
