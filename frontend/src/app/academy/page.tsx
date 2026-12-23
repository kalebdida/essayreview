"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Check, PenLine } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { Groups } from "@/components/browse";
import { lie } from "@/components/guide/paper";
import type { Row } from "@/components/lesson/types";
import Link from "@/components/link";
import { AppShell } from "@/components/shell";
import { PageHeader, Spinner } from "@/components/ui";
import { cn } from "@/lib/api";
import { drop } from "@/lib/water";

/** What people say when they're stuck, and the lesson that helps. */
const STUCK: [string, string][] = [
  ["I don’t know what to write about.", "finding-topics"], ["Nothing big has ever happened to me.", "meaningful-experiences"], ["My first line is boring.", "openings"], ["It could be anybody’s essay.", "specificity"],
  ["It’s 160 words too long.", "cutting-words"], ["I don’t know how to end it.", "endings"], ["It doesn’t sound like me any more.", "preserving-voice"], ["“Why us?” What do I say?", "why-college"],
];
/** The track that was open last, or whose lesson was. */
const TRACK = "academy-track";
const read = () => { try { return sessionStorage.getItem(TRACK); } catch { return null; } };

function LessonCard({ m, n }: { m: Row; n: number }) {
  return (
    <Link href={`/academy/${m.slug}`} style={{ "--pen": m.completed ? "var(--color-sage)" : undefined } as React.CSSProperties} className="lift pane focus-ring group flex gap-4 rounded-2xl border border-rule/60 p-5 md:gap-6 md:p-7">
      <span className={cn("w-8 shrink-0 font-display text-2xl font-extrabold leading-none tabular-nums transition-colors md:w-11 md:text-4xl", m.completed ? "text-sage" : "text-ink-3 group-hover:text-hi")}>{m.completed ? <><Check size={34} strokeWidth={3.2} aria-hidden /><span className="sr-only">Done: </span></> : n}</span>
      <span className="min-w-0">
        <span className="block font-display text-xl font-bold leading-tight md:text-2xl">{m.title}</span>
        <span className="mt-1.5 block text-base leading-relaxed text-ink-2 md:text-lg md:leading-snug">{m.summary}</span>
        <span className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-base text-ink-3 md:mt-2.5"><span className="max-md:hidden">{m.minutes} minutes</span>{m.written && <span className="inline-flex items-center gap-1.5 text-hi"><PenLine size={18} /> Your text is in it</span>}{!m.published && <span className="text-margin">Hidden from students</span>}</span>
      </span></Link>);
}

export default function Academy() {
  const { data } = useFetch<Row[]>("/academy"), [track, setTrack] = React.useState<string | null>(null);
  const names = [...new Set(data?.map((m) => m.track))], open = data?.filter((m) => m.touched && !m.completed).sort((a, b) => (a.touched! < b.touched! ? 1 : -1))[0], done = data?.filter((m) => m.completed).length ?? 0;
  React.useEffect(() => setTrack(read()), []);
  const now = track && names.includes(track) ? track : open?.track ?? data?.find((m) => !m.completed)?.track ?? names[0], shown = data?.filter((m) => m.track === now) ?? [];
  const choose = (t: string) => { setTrack(t); try { sessionStorage.setItem(TRACK, t); } catch {} drop(window.innerWidth / 2, window.innerHeight * 0.6, 1.4); };
  const by = new Map(data?.map((m) => [m.slug, m])), stuck = STUCK.filter(([, slug]) => by.has(slug));
  return (
    <AppShell>
      <PageHeader title="Learn the craft">Each lesson takes a quarter of an hour: read it, watch a weak line get better, then write your own.{done > 0 && <span className="font-semibold text-ink"> You’ve done {done} of {data!.length}.</span>}</PageHeader>
      {!data ? <Spinner /> : <div className="space-y-14 md:space-y-16">
        {open && <Link href={`/academy/${open.slug}`} className="lift pane focus-ring group flex items-center justify-between gap-6 rounded-3xl border border-rule/60 p-6 md:p-8">
          <span><span className="block text-lg text-ink-2">{open.written ? "Your text is waiting in" : "Go on with"}</span><span className="mt-0.5 block font-display text-3xl font-bold leading-tight md:text-4xl">{open.title}</span></span>
          <ArrowRight size={36} className="shrink-0 text-hi transition-transform duration-300 group-hover:translate-x-2" /></Link>}
        {stuck.length > 0 && <section>
          <h2 className="font-display text-2xl font-bold md:text-3xl">What are you stuck on?</h2>
          <div className="-mx-4 mt-5 flex snap-x gap-5 overflow-x-auto px-5 pb-8 pt-2 md:mx-0 md:grid md:grid-cols-4 md:gap-x-6 md:gap-y-7 md:overflow-visible md:px-0 md:pb-2">{stuck.map(([say, slug]) => (
            <Link key={slug} href={`/academy/${slug}`} style={{ "--lie": `${lie(slug)}deg`, "--late": `${-(slug.length % 7)}s` } as React.CSSProperties} className="slip bob focus-ring flex w-[15.5rem] shrink-0 snap-center flex-col justify-between gap-5 px-5 pb-6 pt-4 md:w-full">
              <span className="text-xl font-medium leading-snug">{say}</span><span className="q text-base font-semibold">{by.get(slug)!.title}</span></Link>))}</div>
        </section>}
        <section>
          <h2 className="font-display text-2xl font-bold md:text-3xl">All lessons</h2>
          <Groups className="mt-3" label="Subjects" value={now} onChange={choose} groups={names.map((t) => { const all = data.filter((m) => m.track === t), n = all.filter((m) => m.completed).length; return { key: t, label: t, count: n ? `${n}/${all.length}` : all.length }; })} />
          <AnimatePresence mode="wait" initial={false}><motion.div key={now} initial={{ opacity: 0, y: 26 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }} transition={{ duration: 0.26, ease: [0.2, 0.8, 0.2, 1] }} className="stagger mt-6 grid gap-4 lg:grid-cols-2 lg:gap-5">{shown.map((m, i) => <LessonCard key={m.slug} m={m} n={i + 1} />)}</motion.div></AnimatePresence>
        </section>
      </div>}
    </AppShell>);
}
