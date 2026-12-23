"use client";
import { ArrowRight, Bookmark } from "lucide-react";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { Pairs } from "@/components/lesson/pairs";
import Link from "@/components/link";
import { AppShell, Back } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Button, Spinner, useTab } from "@/components/ui";
import { api, PARTS } from "@/lib/api";

/** The lesson where this kind of advice is practiced. */
const LESSON: Record<string, [slug: string, title: string]> = {
  subject: ["finding-topics", "Finding topics"], opening: ["openings", "Openings"], narrative: ["narrative-development", "Narrative development"], specificity: ["specificity", "Specificity"], reflection: ["reflection", "Reflection"],
  authenticity: ["avoiding-artificial-writing", "Writing that sounds like a machine"], character: ["meaningful-experiences", "Meaningful experiences"], voice: ["voice-authenticity", "Voice and authenticity"], structure: ["structure", "Structure"], ending: ["endings", "Endings"],
  prompt_fulfillment: ["short-answers", "Short answers"], institutional_fit: ["why-college", "Why this college"], concision: ["cutting-words", "Cutting words"], process: ["revision-ps", "Revising the personal statement"], technical: ["sentence-variation", "Sentence rhythm"],
};
const SURE: Record<string, string> = { established_principle: "Most teachers of writing agree on this.", expert_opinion: "This is what an expert thinks.", research_finding: "This was found in research.", anecdotal_advice: "This is somebody’s own experience.", stylistic_preference: "This is a matter of taste.", contested: "Not everybody agrees with this." };

const Part = ({ title, children }: { title: string; children: React.ReactNode }) => <section className="mt-12 md:mt-16"><h2 className="mb-3 font-display text-2xl font-bold md:text-3xl">{title}</h2>{children}</section>;

export default function Principle() {
  const { id } = useParams<{ id: string }>(), { data: c, error } = useFetch<any>(`/principles/${id}`), [saved, setSaved] = React.useState(false);
  useTab(c?.name);
  if (error && !c) return <NotHere error={error} to="/library">The library</NotHere>;
  if (!c) return <AppShell><Spinner /></AppShell>;
  const lesson = LESSON[c.category];
  return (
    <AppShell>
      <Back href="/library">Library</Back>
      <h1 className="max-w-[18ch] font-display text-[2.5rem] font-bold leading-[1.04] tracking-[-.025em] md:text-[4.2rem]">{c.name}</h1>
      {c.description && <p className="mt-5 max-w-[46ch] font-serif text-[1.45rem] leading-snug text-ink-2 md:text-[1.8rem]">{c.description}</p>}
      <Button variant="outline" className="mt-6" disabled={saved} onClick={async () => { await api("/saved", { method: "POST", json: { kind: "principle", ref_id: c.id } }); setSaved(true); }}><Bookmark size={21} fill={saved ? "currentColor" : "none"} /> {saved ? "Saved" : "Save it"}</Button>
      {c.problem && <Part title="What goes wrong"><p className="max-w-[62ch] text-xl leading-relaxed">{c.problem}</p></Part>}
      {c.guidance && <Part title="What to do"><p className="max-w-[60ch] font-serif text-[1.45rem] leading-relaxed">{c.guidance}</p></Part>}
      {c.weak_example && c.good_example ? <Part title="See the difference"><Pairs pairs={[{ weak: c.weak_example, strong: c.good_example, note: "" }]} /></Part>
        : (c.weak_example || c.good_example) && <Part title={c.good_example ? "How it can sound" : "How it shouldn’t sound"}><p className="sheet max-w-3xl py-8 pl-[2.3rem] pr-6 text-[1.4rem] leading-[1.6] md:pl-[5rem]">{c.good_example || c.weak_example}</p></Part>}
      <div className="mt-12 grid items-start gap-8 border-t border-rule/50 pt-9 md:mt-16 lg:grid-cols-2 lg:gap-14">
        {lesson && <Link href={`/academy/${lesson[0]}`} className="surface lift pane focus-ring group flex items-center justify-between gap-6 rounded-3xl border border-rule/60 p-6 md:p-8">
          <span><span className="block text-lg text-ink-2">Practice it in a lesson</span><span className="mt-0.5 block font-display text-2xl font-bold leading-tight md:text-3xl">{lesson[1]}</span></span><ArrowRight size={34} className="shrink-0 text-hi transition-transform duration-300 group-hover:translate-x-2" /></Link>}
        <div className="text-lg leading-relaxed text-ink-2"><p>From {c.source_label || "MARGIN"}{c.source_ref ? `, ${c.source_ref}` : ""}.</p>{SURE[c.confidence] && <p>{SURE[c.confidence]}</p>}</div>
      </div>
      {c.related?.length > 0 && <Part title="Goes well with"><ul>{c.related.map((r: any) => <li key={r.id} className="border-t border-rule/50 first:border-t-0"><Link className="focus-ring block rounded-xl py-4 text-xl font-semibold transition-[padding] duration-300 hover:pl-3 hover:text-hi" href={`/library/principles/${r.id}`}>{r.name}</Link></li>)}</ul></Part>}
    </AppShell>
  );
}
