"use client";
import { Plus } from "lucide-react";
import Link from "@/components/link";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { Find, useSome } from "@/components/browse";
import { AppShell } from "@/components/shell";
import { Select } from "@/components/pick";
import { Badge, Button, Empty, PageHeader, Spinner } from "@/components/ui";
import { CATEGORY_LABELS, fmtDate } from "@/lib/api";

export default function Essays() {
  const { data, loading } = useFetch<any[]>("/essays");
  const [q, setQ] = React.useState("");
  const [cat, setCat] = React.useState("");
  const list = (data || []).filter((e) => (!cat || e.category === cat) && (e.title + e.institution + e.excerpt).toLowerCase().includes(q.toLowerCase())), shown = useSome(list, 12, q + cat);
  return (
    <AppShell>
      <PageHeader title="Your essays" actions={<Button asChild className="max-lg:hidden"><Link href="/essays/new"><Plus size={21} /> New essay</Link></Button>} />
      <div className="mb-6 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1"><Find value={q} onChange={setQ} placeholder="Search your essays" /></div>
        <Select aria-label="Category" className="!h-13 sm:w-64" value={cat} onChange={(e) => setCat(e.target.value)}><option value="">All categories</option>{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select>
      </div>
      {loading ? <Spinner /> : list.length === 0 ? <Empty title="Nothing here yet" action={<Button asChild><Link href="/essays/new">Create an essay</Link></Button>} /> : (
        <div className="stagger grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {shown.some.map((e) => (
            <Link key={e.id} href={`/essays/${e.id}`} className="lift pane group flex flex-col rounded-2xl border border-rule/60 p-6">
              <div className="flex items-center justify-between gap-2"><Badge tone={e.essay_type === "supplemental" ? "ochre" : "green"}>{CATEGORY_LABELS[e.category]}</Badge><span className="text-sm text-ink-3">{e.status}</span></div>
              <h2 className="mt-4 font-display text-2xl leading-snug">{e.title}</h2>
              {e.institution && <p className="text-sm text-ink-2">{e.institution}</p>}
              <div className="mt-2 flex-1"><p className="line-clamp-3 font-serif text-lg leading-snug text-ink-2">{e.excerpt || <span className="italic text-ink-3">Empty draft</span>}</p></div>
              <p className="mt-4 flex justify-between text-sm text-ink-3"><span>{fmtDate(e.updated_at)}</span><span className={e.word_limit && e.word_count > e.word_limit ? "text-margin" : ""}>{e.word_count}{e.word_limit ? `/${e.word_limit}` : ""} words</span></p>
            </Link>))}
        </div>)}
      {shown.more}
    </AppShell>
  );
}
