"use client";
import { Plus, Search } from "lucide-react";
import Link from "@/components/link";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Select } from "@/components/pick";
import { Badge, Button, Empty, Input, PageHeader, Spinner } from "@/components/ui";
import { CATEGORY_LABELS, fmtDate } from "@/lib/api";

export default function Essays() {
  const { data, loading } = useFetch<any[]>("/essays");
  const [q, setQ] = React.useState("");
  const [cat, setCat] = React.useState("");
  const list = (data || []).filter((e) => (!cat || e.category === cat) && (e.title + e.institution + e.excerpt).toLowerCase().includes(q.toLowerCase()));
  return (
    <AppShell>
      <PageHeader title="Your essays" actions={<Button asChild className="max-lg:hidden"><Link href="/essays/new"><Plus size={16} /> New essay</Link></Button>} />
      <div className="mb-6 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1"><Search size={15} className="absolute left-3 top-3 text-ink-3" /><Input type="search" aria-label="Search your essays" className="pl-9" placeholder="Search titles, institutions, text" value={q} onChange={(e) => setQ(e.target.value)} /></div>
        <Select aria-label="Category" className="sm:w-56" value={cat} onChange={(e) => setCat(e.target.value)}><option value="">All categories</option>{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select>
      </div>
      {loading ? <Spinner /> : list.length === 0 ? <Empty title="Nothing here yet" action={<Button asChild><Link href="/essays/new">Create an essay</Link></Button>} /> : (
        <div className="stagger grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {list.map((e) => (
            <Link key={e.id} href={`/essays/${e.id}`} className="group flex flex-col rounded-2xl border border-rule bg-card p-5 transition hover:-translate-y-0.5 lift">
              <div className="flex items-center justify-between gap-2"><Badge tone={e.essay_type === "supplemental" ? "ochre" : "green"}>{CATEGORY_LABELS[e.category]}</Badge><span className="text-xs text-ink-3">{e.status}</span></div>
              <h2 className="mt-3 font-display text-xl leading-snug">{e.title}</h2>
              {e.institution && <p className="text-sm text-ink-2">{e.institution}</p>}
              <p className="mt-2 line-clamp-3 flex-1 font-serif text-ink-2">{e.excerpt || <span className="italic text-ink-3">Empty draft</span>}</p>
              <p className="mt-4 flex justify-between text-xs text-ink-3"><span>{fmtDate(e.updated_at)}</span><span className={e.word_limit && e.word_count > e.word_limit ? "text-margin" : ""}>{e.word_count}{e.word_limit ? `/${e.word_limit}` : ""} words</span></p>
            </Link>))}
        </div>)}
    </AppShell>
  );
}
