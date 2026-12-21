"use client";
import Link from "next/link";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Button, Card, Empty, ErrorNote, Field, Input, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";

export default function Projects() {
  const { data, loading, reload } = useFetch<any[]>("/projects");
  const [name, setName] = React.useState(""); const [cycle, setCycle] = React.useState(""); const [err, setErr] = React.useState<string | null>(null);
  const create = async (e: React.FormEvent) => { e.preventDefault(); try { await api("/projects", { method: "POST", json: { name, cycle } }); setName(""); setCycle(""); reload(); } catch (x: any) { setErr(x.message); } };
  return (
    <AppShell>
      <PageHeader eyebrow="Organizer" title="Applications">Group essays by application cycle, track prompts, limits and deadlines, and see how your essays work together.</PageHeader>
      <form onSubmit={create} className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-end">
        <Field label="New project" className="flex-1"><Input required placeholder="e.g. Fall 2027 applications" value={name} onChange={(e) => setName(e.target.value)} /></Field>
        <Field label="Cycle (optional)" className="sm:w-48"><Input placeholder="2026–27" value={cycle} onChange={(e) => setCycle(e.target.value)} /></Field>
        <Button type="submit">Create</Button>
      </form>
      <ErrorNote error={err} />
      {loading ? <Spinner /> : !data?.length ? <Empty title="No application projects yet">Create one to organise essays by institution and deadline.</Empty> : (
        <div className="grid gap-4 md:grid-cols-2">{data.map((p) => {
          const done = p.essays.filter((e: any) => ["final", "submitted"].includes(e.status)).length;
          return (
            <Link key={p.id} href={`/projects/${p.id}`} className="rounded-2xl border border-rule bg-card p-6 transition hover:border-ink-3">
              <p className="text-xs uppercase tracking-[.14em] text-ink-3">{p.cycle || "Application project"}</p>
              <h3 className="mt-1 font-display text-2xl">{p.name}</h3>
              <p className="mt-2 text-sm text-ink-2">{p.essays.length} essays · {p.institutions.length} institutions</p>
              <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-paper-2"><div className="h-full bg-sage" style={{ width: `${p.essays.length ? (done / p.essays.length) * 100 : 0}%` }} /></div>
              <p className="mt-1 text-xs text-ink-3">{done}/{p.essays.length} final or submitted</p>
            </Link>);
        })}</div>)}
    </AppShell>
  );
}
