"use client";
import { AlertTriangle, ArrowLeft, BookMarked, Check, Info, Printer, Star } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, ErrorNote, PriorityBadge, Spinner, Textarea } from "@/components/ui";
import { api, cn, READINESS } from "@/lib/api";

type Span = { start: number; end: number; kind: "strength" | "weakness" | "comment"; label: string; id: string };

function AnnotatedEssay({ text, spans, active, onPick }: { text: string; spans: Span[]; active: string | null; onPick: (id: string) => void }) {
  const sorted = [...spans].sort((a, b) => a.start - b.start || b.end - a.end);
  const out: React.ReactNode[] = []; let pos = 0;
  for (const s of sorted) {
    if (s.start < pos) continue; // skip overlaps; the first (longest) wins
    if (s.start > pos) out.push(text.slice(pos, s.start));
    const tone = s.kind === "strength" ? "bg-sage-soft border-sage" : s.kind === "weakness" ? "bg-margin-soft border-margin" : "bg-ochre-soft border-ochre";
    out.push(<mark key={s.id} id={`span-${s.id}`} onClick={() => onPick(s.id)} title={s.label}
      className={cn("cursor-pointer rounded-sm border-b-2 px-0.5 text-ink transition", tone, active === s.id && "ring-2 ring-ink/40")}>{text.slice(s.start, s.end)}</mark>);
    pos = s.end;
  }
  out.push(text.slice(pos));
  return <div className="whitespace-pre-wrap font-serif text-[1.08rem] leading-[1.85]">{out}</div>;
}

const DIM_LABEL = (d: string) => d.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());

export default function ReviewReport() {
  const { id } = useParams<{ id: string }>();
  const { data: r, reload, error } = useFetch<any>(`/reviews/${id}`);
  const [active, setActive] = React.useState<string | null>(null);
  const [rating, setRating] = React.useState(0);
  const [comment, setComment] = React.useState("");
  const [sent, setSent] = React.useState(false);
  React.useEffect(() => { if (r && ["queued", "running"].includes(r.status)) { const t = setTimeout(reload, 3000); return () => clearTimeout(t); } }, [r, reload]);
  if (error) return <AppShell><ErrorNote error={error} /></AppShell>;
  if (!r) return <AppShell><Spinner /></AppShell>;
  if (r.status !== "completed") return (
    <AppShell>
      <Link href={`/essays/${r.essay_id}`} className="mb-6 inline-flex items-center gap-1 text-sm text-ink-2"><ArrowLeft size={14} /> Back to essay</Link>
      <Card className="p-8"><h1 className="font-display text-3xl">{r.mode_label}</h1>
        {r.status === "failed" ? <div className="mt-4"><ErrorNote error={r.error} /></div> : <p className="mt-3 flex items-center gap-2 text-ink-2"><Spinner /> {r.status === "cancelled" ? "Cancelled." : r.progress}</p>}
      </Card>
    </AppShell>);
  const res = r.result;
  const spans: Span[] = [];
  res.strengths.forEach((s: any, i: number) => s.quote_ref && spans.push({ ...s.quote_ref, kind: "strength", label: s.point, id: `s${i}` }));
  res.weaknesses.forEach((s: any, i: number) => s.quote_ref && spans.push({ ...s.quote_ref, kind: "weakness", label: s.point, id: `w${i}` }));
  res.line_comments.forEach((s: any, i: number) => spans.push({ ...s.quote_ref, kind: "comment", label: s.comment, id: `c${i}` }));
  const pick = (sid: string) => { setActive(sid); document.getElementById(`item-${sid}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); };
  const focus = (sid: string) => { setActive(sid); document.getElementById(`span-${sid}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); };
  const rd = READINESS[res.readiness.level];
  const v = r.validation || {};
  const sourceById: Record<string, any> = Object.fromEntries((r.sources || []).map((s: any) => [s.id, s]));
  return (
    <AppShell wide>
      <div className="mx-auto max-w-[1400px]">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 print:hidden">
          <Link href={`/essays/${r.essay_id}`} className="inline-flex items-center gap-1 text-sm text-ink-2 hover:text-ink"><ArrowLeft size={14} /> Back to essay</Link>
          <Button size="sm" variant="outline" onClick={() => window.print()}><Printer size={14} /> Print / PDF</Button>
        </div>
        <header className="mb-8 border-b border-rule pb-8">
          <p className="text-xs font-semibold uppercase tracking-[.18em] text-margin">{r.mode_label}</p>
          <div className="mt-2 flex flex-wrap items-center gap-4">
            <h1 className="font-display text-4xl tracking-tight md:text-5xl">Review report</h1>
            <span className={cn("rounded-full px-3 py-1 text-sm font-semibold", rd.tone)}>{rd.label}</span>
          </div>
          <p className="mt-4 max-w-3xl font-serif text-xl leading-relaxed text-ink-2">{res.verdict}</p>
          <p className="mt-3 max-w-3xl text-sm text-ink-2"><span className="font-semibold">Readiness:</span> {res.readiness.explanation}</p>
          <p className="mt-4 text-xs text-ink-3">Model {r.model} · {r.duration_ms ? `${Math.round(r.duration_ms / 1000)}s` : ""} · {new Date(r.created_at).toLocaleString()} · Reviewed the snapshot saved when the review started.</p>
        </header>

        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <section className="lg:sticky lg:top-6 lg:max-h-[calc(100vh-3rem)] lg:overflow-y-auto">
            <Card className="p-6 md:p-8">
              <div className="mb-4 flex flex-wrap gap-3 text-xs text-ink-2">
                <span className="inline-flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-sage-soft ring-1 ring-sage" /> Strength</span>
                <span className="inline-flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-margin-soft ring-1 ring-margin" /> Weakness</span>
                <span className="inline-flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-ochre-soft ring-1 ring-ochre" /> Line comment</span>
              </div>
              <AnnotatedEssay text={r.reviewed_text} spans={spans} active={active} onPick={pick} />
            </Card>
            <p className="mt-3 flex items-start gap-1.5 text-xs text-ink-3"><Info size={13} className="mt-0.5 shrink-0" />
              {v.quotes_verified ?? 0} of {v.quotes_checked ?? 0} quotations were verified against your text.{(v.quotes_removed?.length || v.items_dropped) ? ` ${v.quotes_removed.length} unverifiable quotation(s) were removed and ${v.items_dropped} comment(s) discarded because they didn't match your essay.` : ""}</p>
          </section>

          <section className="space-y-10">
            <Block title="Strengths">
              {res.strengths.map((s: any, i: number) => (
                <Item key={i} id={`s${i}`} active={active} onClick={() => s.quote_ref && focus(`s${i}`)} accent="border-sage">
                  <p>{s.point}</p>{s.quote && <Q>{s.quote}</Q>}
                </Item>))}
            </Block>
            <Block title="Weaknesses">
              {res.weaknesses.map((s: any, i: number) => (
                <Item key={i} id={`w${i}`} active={active} onClick={() => s.quote_ref && focus(`w${i}`)} accent="border-margin">
                  <div className="mb-1 flex gap-2"><PriorityBadge p={s.priority} />{s.subjective && <Badge>matter of taste</Badge>}</div>
                  <p>{s.point}</p>{s.quote && <Q>{s.quote}</Q>}
                </Item>))}
            </Block>
            {res.prompt_analysis && (
              <Block title="Prompt analysis">
                <Card className="space-y-3 p-5 text-sm">
                  <p><span className="font-semibold">Central question:</span> {res.prompt_analysis.central_question}</p>
                  <ul className="space-y-2">{res.prompt_analysis.requirements.map((q: any, i: number) => (
                    <li key={i} className="flex gap-3"><Badge tone={q.addressed === "yes" ? "green" : q.addressed === "partly" ? "ochre" : "red"}>{q.addressed}</Badge><div><p>{q.requirement}</p>{q.evidence_quote && <Q>{q.evidence_quote}</Q>}</div></li>))}</ul>
                  {res.prompt_analysis.incomplete_answer_would_miss && <p className="text-ink-2"><span className="font-semibold text-ink">An incomplete answer would miss:</span> {res.prompt_analysis.incomplete_answer_would_miss}</p>}
                </Card>
              </Block>)}
            {res.analyses.length > 0 && (
              <Block title="Analysis by dimension">
                {res.analyses.map((a: any, i: number) => (
                  <Card key={i} className="p-5"><p className="text-xs font-semibold uppercase tracking-[.14em] text-margin">{DIM_LABEL(a.dimension)}</p><p className="mt-2 leading-relaxed">{a.assessment}</p>{a.quote && <Q>{a.quote}</Q>}</Card>))}
              </Block>)}
            {res.scores?.length > 0 && (
              <Block title="Diagnostic scores">
                <p className="text-xs text-ink-3">Scores describe this draft against each criterion on a 1–5 rubric. They are not predictions of admission and are not comparable across different essays.</p>
                {res.scores.map((s: any, i: number) => (
                  <div key={i} className="rounded-xl border border-rule bg-card p-4">
                    <div className="flex items-center justify-between"><span className="font-semibold">{DIM_LABEL(s.dimension)}</span>
                      <span className="flex gap-1" aria-label={`${s.score} of 5`}>{[1, 2, 3, 4, 5].map((n) => <span key={n} className={cn("h-2 w-6 rounded-full", n <= s.score ? "bg-ink" : "bg-paper-2")} />)}</span></div>
                    <p className="mt-2 text-sm">{s.rationale}</p><p className="mt-1 text-xs text-ink-3">{s.score}/5 — {s.rubric}</p>
                  </div>))}
              </Block>)}
            {res.line_comments.length > 0 && (
              <Block title="Line-by-line comments">
                {res.line_comments.map((c: any, i: number) => (
                  <Item key={i} id={`c${i}`} active={active} onClick={() => focus(`c${i}`)} accent="border-ochre">
                    <div className="mb-1"><PriorityBadge p={c.priority} /></div>
                    <Q>{c.quote}</Q><p className="mt-2">{c.comment}</p>
                    {c.suggestion && <p className="mt-2 border-l-2 border-sage pl-3 font-serif text-sage">→ {c.suggestion}</p>}
                    {c.benefit && <p className="mt-1 text-xs"><span className="font-semibold text-sage">Benefit:</span> {c.benefit}</p>}
                    {c.drawback && <p className="text-xs"><span className="font-semibold text-margin">Trade-off:</span> {c.drawback}</p>}
                  </Item>))}
                <p className="text-sm text-ink-2">Apply or dismiss these in the <Link className="text-margin underline" href={`/essays/${r.essay_id}`}>workspace’s Suggestions tab</Link>. Nothing changes until you choose.</p>
              </Block>)}
            {res.corrections.length > 0 && (
              <Block title="Technical corrections">
                <div className="overflow-hidden rounded-xl border border-rule bg-card">{res.corrections.map((c: any, i: number) => (
                  <div key={i} className="grid gap-1 border-b border-rule px-4 py-3 text-sm last:border-0 md:grid-cols-[1fr_1fr]">
                    <p className="font-serif text-margin line-through decoration-margin/50">{c.quote}</p><p className="font-serif text-sage">{c.corrected}</p>
                    {c.explanation && <p className="text-xs text-ink-2 md:col-span-2">{c.explanation}</p>}
                  </div>))}</div>
              </Block>)}
            <Block title="Prioritised revision plan">
              <ol className="space-y-3">{res.recommendations.map((rec: any, i: number) => (
                <li key={i} className="flex gap-4 rounded-xl border border-rule bg-card p-4">
                  <span className="font-display text-2xl text-ink-3">{i + 1}</span>
                  <div className="text-sm"><div className="mb-1"><PriorityBadge p={rec.priority} /></div><p className="font-medium">{rec.action}</p>{rec.rationale && <p className="mt-1 text-ink-2">{rec.rationale}</p>}
                    {rec.source_ids?.length > 0 && <p className="mt-2 text-xs text-ink-3"><BookMarked size={11} className="mr-1 inline" />Informed by: {rec.source_ids.map((sid: string) => { const s = sourceById[sid]; return s ? (s.kind === "principle" ? s.name : `${s.title}${s.section ? `, ${s.section}` : ""}${s.page_start ? `, p. ${s.page_start}` : ""}`) : sid; }).join("; ")}</p>}
                  </div>
                </li>))}</ol>
            </Block>
            {res.needs_verification?.length > 0 && (
              <Block title="Needs verification">
                <Card className="border-ochre/40 bg-ochre-soft/40 p-5 text-sm"><p className="mb-2 flex items-center gap-2 font-semibold"><AlertTriangle size={15} className="text-ochre" /> Check these against official sources before submitting</p>
                  <ul className="list-disc space-y-1 pl-5">{res.needs_verification.map((n: string, i: number) => <li key={i}>{n}</li>)}</ul></Card>
              </Block>)}
            {r.sources?.length > 0 && (
              <Block title="Guidance consulted">
                <ul className="space-y-2 text-sm">{r.sources.map((s: any) => (
                  <li key={s.id} className="rounded-lg border border-rule bg-card px-4 py-3">
                    <span className="mr-2 font-mono text-xs text-ink-3">{s.id}</span>
                    {s.kind === "principle" ? <><span className="font-medium">Principle: {s.name}</span> <span className="text-ink-3">· {s.source_label} · {s.confidence?.replace(/_/g, " ")}</span></> :
                      <><span className="font-medium">{s.title}</span>{s.author && <span className="text-ink-2"> — {s.author}</span>}{s.section && <span className="text-ink-3"> · {s.section}</span>}{s.page_start && <span className="text-ink-3"> · p. {s.page_start}{s.page_end && s.page_end !== s.page_start ? `–${s.page_end}` : ""}</span>}
                        {s.excerpt && <p className="mt-1 line-clamp-2 text-xs text-ink-3">{s.excerpt}</p>}</>}
                  </li>))}</ul>
              </Block>)}
            <Card className="p-5 print:hidden">
              <p className="font-semibold">Was this review useful?</p>
              {sent ? <p className="mt-2 flex items-center gap-2 text-sm text-sage"><Check size={15} /> Thanks — this helps us evaluate review quality.</p> : (<>
                <div className="mt-2 flex gap-1">{[1, 2, 3, 4, 5].map((n) => <button key={n} aria-label={`${n} stars`} onClick={() => setRating(n)}><Star size={22} className={n <= rating ? "fill-ochre text-ochre" : "text-rule"} /></button>)}</div>
                <Textarea className="mt-3" rows={2} placeholder="What was wrong, missing, or helpful? (optional)" value={comment} onChange={(e) => setComment(e.target.value)} />
                <Button size="sm" className="mt-3" disabled={!rating} onClick={async () => { await api(`/reviews/${id}/feedback`, { method: "POST", json: { rating, comment } }); setSent(true); }}>Send feedback</Button></>)}
            </Card>
            <p className="text-xs leading-relaxed text-ink-3">This review was produced by a locally hosted open-weight language model guided by MARGIN&rsquo;s methodology. It can miss things or be wrong, it does not represent any admissions office, and it cannot predict outcomes. Treat it as one careful reader&rsquo;s perspective.</p>
          </section>
        </div>
      </div>
    </AppShell>
  );
}

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return <div><h2 className="mb-3 font-display text-2xl">{title}</h2><div className="space-y-3">{children}</div></div>;
}
function Item({ id, active, onClick, accent, children }: { id: string; active: string | null; onClick: () => void; accent: string; children: React.ReactNode }) {
  return <div id={`item-${id}`} onClick={onClick} className={cn("cursor-pointer rounded-xl border-l-4 bg-card p-4 text-sm leading-relaxed shadow-sm transition", accent, active === id && "ring-2 ring-ink/30")}>{children}</div>;
}
function Q({ children }: { children: React.ReactNode }) {
  return <p className="mt-2 font-serif text-[15px] italic text-ink-2">“{children}”</p>;
}
