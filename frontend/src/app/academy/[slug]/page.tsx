"use client";
import { ArrowLeft, Bookmark, Check } from "lucide-react";
import Link from "@/components/link";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { Markdown } from "@/components/markdown";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Button, Card, Spinner, useTab } from "@/components/ui";
import { api, cn } from "@/lib/api";

export default function Module() {
  const { slug } = useParams<{ slug: string }>();
  const { data: m, reload, error } = useFetch<any>(`/academy/${slug}`);
  useTab(m?.title);
  const [answers, setAnswers] = React.useState<number[]>([]);
  const [result, setResult] = React.useState<any>(null);
  const [saved, setSaved] = React.useState(false);
  if (error && !m) return <NotHere error={error} to="/academy">All lessons</NotHere>;
  if (!m) return <AppShell><Spinner /></AppShell>;
  return (
    <AppShell>
      <Link href="/academy" className="mb-6 inline-flex items-center gap-1 text-sm text-ink-2"><ArrowLeft size={14} /> Writing Academy</Link>
      <article className="mx-auto max-w-3xl">
        <p className="text-xs font-semibold text-margin">{m.track}</p>
        <h1 className="mt-2 font-display text-5xl tracking-tight">{m.title}</h1>
        <p className="mt-3 font-serif text-xl text-ink-2">{m.summary}</p>
        <div className="mt-8 font-serif text-lg"><Markdown text={m.body_md} /></div>
        {m.examples?.length > 0 && (<section className="mt-10"><h2 className="font-display text-2xl">Demonstration</h2>
          {m.examples.map((e: any, i: number) => (
            <div key={i} className="mt-4 grid gap-3 md:grid-cols-2">
              <Card className="border-l-4 border-l-margin p-4"><p className="text-xs font-semibold text-margin">Weaker</p><p className="mt-1 font-serif">{e.weak}</p></Card>
              <Card className="border-l-4 border-l-sage p-4"><p className="text-xs font-semibold text-sage">Stronger</p><p className="mt-1 font-serif">{e.strong}</p></Card>
              {e.note && <p className="text-sm text-ink-2 md:col-span-2">{e.note}</p>}
            </div>))}<p className="mt-2 text-xs text-ink-3">Examples are original illustrations written for MARGIN.</p></section>)}
        {m.mistakes?.length > 0 && <section className="mt-10"><h2 className="font-display text-2xl">Common mistakes</h2><ul className="mt-3 list-disc space-y-1 pl-5">{m.mistakes.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></section>}
        {m.exercises?.length > 0 && <section className="mt-10"><h2 className="font-display text-2xl">Exercises</h2><ol className="mt-3 list-decimal space-y-2 pl-5">{m.exercises.map((x: string, i: number) => <li key={i}>{x}</li>)}</ol></section>}
        {m.quiz?.length > 0 && (
          <section className="mt-10"><h2 className="font-display text-2xl">Check your understanding</h2>
            {m.quiz.map((q: any, qi: number) => (
              <Card key={qi} className="mt-4 p-5"><p className="font-medium">{q.q}</p>
                <div className="mt-3 space-y-2">{q.options.map((o: string, oi: number) => {
                  const r = result?.results[qi];
                  return (<button key={oi} onClick={() => { const a = [...answers]; a[qi] = oi; setAnswers(a); setResult(null); }}
                    aria-pressed={answers[qi] === oi} className="focus-ring block min-h-11 w-full rounded-lg px-2 py-2 text-left text-[15px] leading-relaxed">
                      <span className={cn("pick", r && oi === r.answer && "on [--pen:var(--color-sage)]", r && answers[qi] === oi && !r.correct && "[--pen:var(--color-margin)]")}>{o}</span></button>);
                })}</div>
                {result?.results[qi]?.explanation && <p className="mt-2 text-sm text-ink-2">{result.results[qi].explanation}</p>}
              </Card>))}
            <Button className="mt-4" disabled={answers.filter((a) => a !== undefined).length < m.quiz.length} onClick={async () => setResult(await api(`/academy/${slug}/quiz`, { method: "POST", json: { answers } }))}>Check answers</Button>
            {result && <span className="ml-3 text-sm">Score: {Math.round(result.score * 100)}%</span>}
          </section>)}
        <section className="mt-10"><h2 className="font-display text-2xl">Suggested reading</h2>
          {m.reading?.length ? <ul className="mt-3 list-disc pl-5">{m.reading.map((r: any, i: number) => <li key={i}>{typeof r === "string" ? r : `${r.title}${r.author ? ` — ${r.author}` : ""}`}</li>)}</ul> : <p className="mt-2 text-sm text-ink-3">Curated reading will appear here as verified sources are added to the knowledge base.</p>}
        </section>
        <div className="mt-12 flex flex-wrap gap-3 border-t border-rule pt-6">
          <Button variant={m.completed ? "outline" : "primary"} onClick={async () => { await api(`/academy/${slug}/complete?done=${!m.completed}`, { method: "POST" }); reload(); }}><Check size={15} /> {m.completed ? "Completed — mark incomplete" : "Mark complete"}</Button>
          <Button variant="ghost" onClick={async () => { await api("/saved", { method: "POST", json: { kind: "module", ref_id: m.id } }); setSaved(true); }}><Bookmark size={15} /> {saved ? "Saved" : "Save"}</Button>
        </div>
      </article>
    </AppShell>
  );
}
