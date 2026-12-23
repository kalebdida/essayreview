"use client";
import { ArrowLeft } from "lucide-react";
import Link from "@/components/link";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Badge, Card, Spinner, useTab } from "@/components/ui";
import { AnnotatedText } from "@/components/annotated-text";
import { CATEGORY_LABELS, cn } from "@/lib/api";

export default function Example() {
  const { id } = useParams<{ id: string }>();
  const { data: e, error } = useFetch<any>(`/examples/${id}`);
  useTab(e?.title);
  const [active, setActive] = React.useState<number | null>(null);
  if (error && !e) return <NotHere error={error} to="/library">The library</NotHere>;
  if (!e) return <AppShell><Spinner /></AppShell>;
  return (
    <AppShell>
      <Link href="/library" className="mb-6 inline-flex items-center gap-1 text-sm text-ink-2"><ArrowLeft size={14} /> Library</Link>
      <div className="flex flex-wrap gap-2"><Badge>{CATEGORY_LABELS[e.category] || e.category}</Badge><Badge tone="ochre">{e.verification}</Badge><Badge tone="green">{e.permission.replace(/_/g, " ")}</Badge></div>
      <h1 className="mt-3 font-display text-4xl">{e.title}</h1>
      {e.prompt && <p className="mt-2 max-w-3xl text-ink-2"><span className="font-semibold">Prompt:</span> {e.prompt}</p>}
      <p className="mt-2 text-xs text-ink-3">Shown for learning how techniques work — not as a template to copy. Any admissions outcome is illustrative, not proof that the essay caused it.</p>
      <div className="mt-8 grid gap-8 lg:grid-cols-[1.4fr_1fr]">
        <Card className="p-8"><AnnotatedText text={e.text} annotations={e.annotations} active={active} setActive={setActive} /></Card>
        <div className="space-y-4 text-sm">
          {e.annotations.map((a: any) => <Card key={a.id} onClick={() => setActive(a.id)} className={cn("cursor-pointer p-4", active === a.id && "ring-2 ring-ink/30")}><Badge tone={a.kind === "ineffective" ? "red" : a.kind === "neutral" ? "ochre" : "green"}>{a.kind}</Badge><p className="mt-2 font-serif italic text-ink-2">“{a.quote}”</p><p className="mt-1">{a.note}</p></Card>)}
          {e.strengths && <Card className="p-4"><p className="font-semibold text-sage">Strengths</p><p className="mt-1 whitespace-pre-wrap">{e.strengths}</p></Card>}
          {e.weaknesses && <Card className="p-4"><p className="font-semibold text-margin">Weaknesses</p><p className="mt-1 whitespace-pre-wrap">{e.weaknesses}</p></Card>}
          {e.characteristics && <Card className="p-4"><p className="font-semibold">Narrative & structure</p><p className="mt-1 whitespace-pre-wrap">{e.characteristics}</p></Card>}
          {e.source && <p className="text-xs text-ink-3">Source: {e.source}</p>}
        </div>
      </div>
    </AppShell>
  );
}
