"use client";
import { CheckCircle2 } from "lucide-react";
import Link from "next/link";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { PageHeader, Spinner } from "@/components/ui";

export default function Academy() {
  const { data } = useFetch<any[]>("/academy");
  const tracks: Record<string, any[]> = {};
  (data || []).forEach((m) => (tracks[m.track] ||= []).push(m));
  const done = (data || []).filter((m) => m.completed).length;
  return (
    <AppShell>
      <PageHeader eyebrow="Writing Academy" title="Learn the craft">Short, practical lessons with examples, exercises and quizzes. {data && <span className="font-semibold">{done} of {data.length} complete.</span>}</PageHeader>
      {!data ? <Spinner /> : Object.entries(tracks).map(([t, mods]) => (
        <section key={t} className="mb-12">
          <h2 className="mb-4 font-display text-2xl">{t}</h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{mods.map((m, i) => (
            <Link key={m.slug} href={`/academy/${m.slug}`} className="group relative rounded-2xl border border-rule bg-card p-5 transition hover:border-ink-3">
              <span className="font-display text-sm text-ink-3">{String(i + 1).padStart(2, "0")}</span>
              {m.completed && <CheckCircle2 size={18} className="absolute right-4 top-4 text-sage" />}
              <h3 className="mt-1 font-display text-lg leading-snug group-hover:text-margin">{m.title}</h3>
              <p className="mt-1 text-sm text-ink-2">{m.summary}</p>
            </Link>))}</div>
        </section>))}
    </AppShell>
  );
}
