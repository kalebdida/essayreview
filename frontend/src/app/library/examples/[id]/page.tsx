"use client";
import { useParams } from "next/navigation";
import * as React from "react";
import { AnnotatedText } from "@/components/annotated-text";
import { useFetch } from "@/components/auth";
import { AppShell, Back } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Card, Spinner, useTab } from "@/components/ui";
import { CATEGORY_LABELS, cn } from "@/lib/api";

const KIND: Record<string, [label: string, ink: string]> = { effective: ["This works", "text-sage"], ineffective: ["This doesn’t work yet", "text-margin"], neutral: ["Worth noticing", "text-ochre"] };
const Note = ({ title, children }: { title: string; children: string }) => <section><h2 className="font-display text-2xl font-bold">{title}</h2><p className="mt-2 whitespace-pre-wrap text-lg leading-relaxed text-ink-2">{children}</p></section>;

export default function Example() {
  const { id } = useParams<{ id: string }>(), { data: e, error } = useFetch<any>(`/examples/${id}`), [active, setActive] = React.useState<number | null>(null);
  useTab(e?.title);
  if (error && !e) return <NotHere error={error} to="/library">The library</NotHere>;
  if (!e) return <AppShell><Spinner /></AppShell>;
  const own = e.permission === "private_study", beside = e.annotations.length > 0 || e.strengths || e.weaknesses || e.characteristics || e.source;
  return (
    <AppShell>
      <Back href="/library">Library</Back>
      <h1 className="max-w-[18ch] font-display text-[2.5rem] font-bold leading-[1.04] tracking-[-.025em] md:text-[4.2rem]">{e.title}</h1>
      <p className="mt-4 text-xl text-ink-2">{[e.category !== "other" && CATEGORY_LABELS[e.category], `${e.text.split(/\s+/).filter(Boolean).length} words`].filter(Boolean).join(", ")}</p>
      {e.prompt && <p className="mt-4 max-w-[58ch] font-serif text-[1.35rem] leading-snug text-ink-2">{e.prompt}</p>}
      <p className="mt-4 max-w-[62ch] text-base text-ink-3">{own ? "Private: only you see this essay. MARGIN learned from how it is built." : "It is here to show how an essay can work, never to be copied. Nobody can say that an essay was the reason for an admission."}</p>
      <div className={cn("mt-9 grid items-start gap-8", beside ? "lg:grid-cols-[1.45fr_1fr] lg:gap-10" : "max-w-4xl")}>
        <Card className="surface p-6 md:p-10"><AnnotatedText text={e.text} annotations={e.annotations} active={active} setActive={setActive} /></Card>
        {beside && <div className="space-y-6 lg:sticky lg:top-24">
          {e.annotations.length > 0 && <ul className="space-y-4">{e.annotations.map((a: any) => { const [label, ink] = KIND[a.kind] ?? KIND.neutral; return (
            <li key={a.id}><button type="button" aria-pressed={active === a.id} onClick={() => setActive(a.id)} className={cn("lift pane focus-ring block w-full rounded-2xl border p-5 text-left", active === a.id ? "border-hi" : "border-rule/60")}>
              <span className={cn("block text-base font-semibold", ink)}>{label}</span><span className="mt-1.5 block font-serif text-lg italic leading-snug text-ink-2">“{a.quote}”</span><span className="mt-2 block text-lg leading-snug">{a.note}</span></button></li>); })}</ul>}
          {e.strengths && <Note title="What makes it strong">{e.strengths}</Note>}
          {e.weaknesses && <Note title="What could be better">{e.weaknesses}</Note>}
          {e.characteristics && <Note title="How it is built">{e.characteristics}</Note>}
          {e.source && <p className="text-base text-ink-3">From {e.source}</p>}
        </div>}
      </div>
    </AppShell>
  );
}
