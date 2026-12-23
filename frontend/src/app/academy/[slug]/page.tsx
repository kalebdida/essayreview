"use client";
import { motion } from "framer-motion";
import { ArrowLeft, ArrowRight, Bookmark, Check, ExternalLink, X } from "lucide-react";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { lie, Said } from "@/components/guide/paper";
import { Pairs } from "@/components/lesson/pairs";
import { Practice } from "@/components/lesson/practice";
import { Quiz } from "@/components/lesson/quiz";
import type { Lesson, Principle } from "@/components/lesson/types";
import { type Stop, Way } from "@/components/lesson/way";
import Link from "@/components/link";
import { Markdown } from "@/components/markdown";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Button, Spinner, useTab } from "@/components/ui";
import { api, cn } from "@/lib/api";
import { drop } from "@/lib/water";

function Part({ id, title, children, className }: { id?: string; title: string; children: React.ReactNode; className?: string }) {
  return <section id={id} className={cn("scroll-mt-32 border-t border-rule/50 pt-10 md:scroll-mt-36 md:pt-14", className)}><h2 className="mb-7 font-display text-3xl font-bold leading-tight tracking-[-.015em] md:text-[2.7rem]">{title}</h2>{children}</section>;
}

const from = (c: Principle) => /^Seen in/.test(c.source_label) ? c.source_label : /^MARGIN|^$/.test(c.source_label) ? "MARGIN" : `${c.source_label}${c.source_ref ? `, ${c.source_ref}` : ""}`;
/** What the books in the library say about it, with the page. */
function FromLibrary({ cards }: { cards: Principle[] }) {
  return (
    <aside aria-label="From the library" className="min-w-0 lg:sticky lg:top-44">
      <h2 className="font-display text-xl font-bold">From the library</h2>
      <div className="-mx-4 mt-4 flex snap-x gap-5 overflow-x-auto px-5 pb-7 pt-2 md:-mx-6 md:px-7 lg:mx-0 lg:block lg:space-y-6 lg:overflow-visible lg:px-0 lg:pb-0">{cards.map((c) => (
        <Link key={c.id} href={`/library/principles/${c.id}`} style={{ "--lie": `${lie(c.name)}deg`, "--late": `${-c.id % 7}s` } as React.CSSProperties} className="slip bob focus-ring block w-[17.5rem] shrink-0 snap-center px-5 pb-6 pt-4 lg:w-full">
          <span className="block text-lg font-semibold leading-snug">{c.name}</span>
          <span className="mt-1.5 block text-base leading-snug">{c.guidance || c.description}</span>
          <span className="q mt-3 block text-sm leading-snug">{from(c)}</span></Link>))}</div>
    </aside>);
}

function Open({ m, set }: { m: Lesson; set: (m: Lesson) => void }) {
  React.useEffect(() => { try { sessionStorage.setItem("academy-track", m.track); } catch {} }, [m.track]); // the list opens there again
  const [saved, setSaved] = React.useState(false), p = m.practice, links = m.reading.filter((r) => r.title);
  const stops = React.useMemo(() => ([["read", "Read"], m.examples.length + m.mistakes.length > 0 && ["see", "See it"], p.ask && ["write", "Write"], m.quiz.length > 0 && ["check", "Check"]] as (Stop | false)[]).filter((s): s is Stop => !!s), [m.examples.length, m.mistakes.length, m.quiz.length, p.ask]);
  const done = async (yes: boolean) => { await api(`/academy/${m.slug}/complete?done=${yes}`, { method: "POST" }); set({ ...m, completed: yes }); if (yes) drop(window.innerWidth / 2, window.innerHeight * 0.6, 2.8); };
  return (<>
    <header className="mb-9 md:mb-12">
      <Link href="/academy" className="focus-ring mb-5 inline-flex min-h-10 items-center gap-2 rounded-lg text-base font-medium text-ink-2 hover:text-ink max-lg:hidden"><ArrowLeft size={20} /> {m.track}</Link>
      <Said className="max-w-[17ch] font-display text-[2.7rem] font-bold leading-[1.02] tracking-[-.03em] md:text-[4.7rem]">{m.title}</Said>
      <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25, duration: 0.45 }}>
        <p className="mt-5 max-w-[40ch] font-serif text-[1.45rem] leading-snug text-ink-2 md:text-[1.9rem]">{m.summary}</p>
        <p className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-1 text-lg text-ink-2">
          <span>{m.minutes} minutes to read{p.ask ? `, ${p.minutes ?? 10} to write` : ""}</span>
          {m.completed && <span className="inline-flex items-center gap-1.5 font-semibold text-sage"><Check size={22} strokeWidth={3} /> Done</span>}
          <button type="button" disabled={saved} onClick={async () => { await api("/saved", { method: "POST", json: { kind: "module", ref_id: m.id } }); setSaved(true); }} className="focus-ring inline-flex min-h-11 items-center gap-1.5 rounded-lg font-semibold text-ink-2 transition-colors hover:text-ink"><Bookmark size={21} fill={saved ? "currentColor" : "none"} className={saved ? "text-hi" : ""} /> {saved ? "Saved" : "Save it"}</button></p>
      </motion.div>
    </header>
    <Way stops={stops} done={m.completed} />
    <div className="space-y-14 md:space-y-20">
      <section id="read" className={cn("scroll-mt-40", m.library.length > 0 && "grid items-start gap-x-14 gap-y-10 lg:grid-cols-[minmax(0,1fr)_20rem] xl:grid-cols-[minmax(0,1fr)_23rem]")}>
        <article className="min-w-0 max-w-[44rem]"><Markdown className="lesson" text={m.body_md} /></article>
        {m.library.length > 0 && <FromLibrary cards={m.library} />}
      </section>
      {m.examples.length + m.mistakes.length > 0 && <div id="see" className="scroll-mt-32 space-y-14 md:scroll-mt-36 md:space-y-20">
        {m.examples.length > 0 && <Part title="See the difference"><Pairs pairs={m.examples} /></Part>}
        {m.mistakes.length > 0 && <Part title="What goes wrong"><ul className="grid gap-5 md:grid-cols-2">{m.mistakes.map((x, i) => (
          <li key={i} className="surface pane rounded-2xl border border-rule/60 p-6 md:p-7">
            <p className="flex gap-3 text-xl font-semibold leading-snug"><X size={25} strokeWidth={3} className="mt-px shrink-0 text-margin" aria-hidden />{x.what}</p>
            {x.instead && <p className="mt-3 flex gap-3 text-lg leading-relaxed text-ink-2"><Check size={25} strokeWidth={3} className="mt-0.5 shrink-0 text-sage" aria-hidden /><span><span className="sr-only">Instead: </span>{x.instead}</span></p>}</li>))}</ul></Part>}
      </div>}
      {p.ask && <Part id="write" title={p.title ? `Now you: ${p.title}` : "Now you"}><Practice m={m} /></Part>}
      {m.quiz.length > 0 && <Part id="check" title="Did it stick?"><Quiz quiz={m.quiz} onEnd={(answers) => { api(`/academy/${m.slug}/quiz`, { method: "POST", json: { answers } }); if (!m.completed) done(true); }} /></Part>}
      {m.exercises.length + links.length > 0 && <section className="grid gap-x-16 gap-y-12 border-t border-rule/50 pt-10 md:pt-14 lg:grid-cols-2">
        {m.exercises.length > 0 && <div><h2 className="font-display text-2xl font-bold md:text-3xl">Try this week</h2>
          <ul className="mt-5 space-y-5">{m.exercises.map((x, i) => <li key={i} className="border-l-4 border-l-hi pl-5 text-lg leading-relaxed">{x}</li>)}</ul></div>}
        {links.length > 0 && <div><h2 className="font-display text-2xl font-bold md:text-3xl">Worth reading</h2>
          <ul className="mt-3">{links.map((r, i) => <li key={i} className="border-t border-rule/50 first:border-t-0">{r.url ? (
            <a href={r.url} target="_blank" rel="noreferrer" className="focus-ring group block rounded-xl py-4 transition-[padding] duration-300 hover:pl-3"><span className="flex items-start gap-2 text-xl font-semibold leading-snug group-hover:text-hi">{r.title}<ExternalLink size={19} className="mt-1 shrink-0 text-ink-3 group-hover:text-hi" /></span><span className="mt-1 block text-base leading-relaxed text-ink-2">{r.note}</span></a>)
            : <p className="py-4"><span className="block text-xl font-semibold leading-snug">{r.title}</span><span className="mt-1 block text-base leading-relaxed text-ink-2">{r.note}</span></p>}</li>)}</ul></div>}
      </section>}
      <section className="flex flex-col gap-6 border-t border-rule/50 pt-10 md:pt-14">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-3">{m.completed ? <>
          <p className="inline-flex items-center gap-2.5 font-display text-3xl font-bold text-sage"><motion.span initial={{ scale: 0, rotate: -40 }} animate={{ scale: 1, rotate: 0 }} transition={{ type: "spring", stiffness: 420, damping: 15 }}><Check size={34} strokeWidth={3.2} /></motion.span> Lesson done</p>
          <Button variant="ghost" onClick={() => done(false)}>Not yet</Button></> : <Button size="lg" variant={m.quiz.length ? "outline" : "primary"} onClick={() => done(true)}><Check size={23} /> Mark as done</Button>}</div>
        {m.next && <Link href={`/academy/${m.next.slug}`} className="surface lift pane focus-ring group flex items-center justify-between gap-6 rounded-3xl border border-rule/60 p-6 md:p-9">
          <span className="min-w-0"><span className="block text-lg text-ink-2">{m.next.track === m.track ? "Next lesson" : `Next, in ${m.next.track}`}</span><span className="mt-1 block font-display text-3xl font-bold leading-tight md:text-[2.7rem]">{m.next.title}</span><span className="mt-2 block max-w-[52ch] text-lg leading-relaxed text-ink-2">{m.next.summary}</span></span>
          <ArrowRight size={40} className="shrink-0 text-hi transition-transform duration-300 group-hover:translate-x-2" /></Link>}
      </section>
    </div>
  </>);
}

export default function Page() {
  const { slug } = useParams<{ slug: string }>(), { data: m, error, setData } = useFetch<Lesson>(`/academy/${slug}`);
  useTab(m?.title);
  if (error && !m) return <NotHere error={error} to="/academy">All lessons</NotHere>;
  return <AppShell>{m?.slug === slug ? <Open key={slug} m={m} set={setData} /> : <Spinner />}</AppShell>;
}
