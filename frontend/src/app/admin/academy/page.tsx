"use client";
import { ArrowLeft, Plus } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { Find, Groups } from "@/components/browse";
import { type Draft, draftOf, Editor, NEW } from "@/components/lesson/editor";
import type { Lesson, Row } from "@/components/lesson/types";
import { sure } from "@/components/questions";
import { AppShell } from "@/components/shell";
import { Button, PageHeader, Spinner } from "@/components/ui";
import { api, cn } from "@/lib/api";

export default function AcademyAdmin() {
  const { data, reload } = useFetch<Row[]>("/academy"), [open, setOpen] = React.useState<Draft | null>(null), [n, again] = React.useReducer((x: number) => x + 1, 0), [track, setTrack] = React.useState(""), [q, setQ] = React.useState("");
  const dirty = React.useRef(false), onDirty = React.useCallback((d: boolean) => { dirty.current = d; }, []), top = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => { const stay = (e: BeforeUnloadEvent) => { if (dirty.current) e.preventDefault(); }; window.addEventListener("beforeunload", stay); return () => window.removeEventListener("beforeunload", stay); }, []);
  const free = async () => !dirty.current || (await sure("Leave without saving?", "Leave it", "What you changed in this lesson isn’t saved yet."));
  const show = async (d: Draft | null) => { setOpen(d); again(); if (d || (top.current?.getBoundingClientRect().top ?? 0) < 0) top.current?.scrollIntoView({ block: "start", behavior: "smooth" }); }; // the editor gets the whole screen
  const choose = async (slug: string) => { if (slug !== open?.slug && (await free())) show(draftOf(await api<Lesson>(`/academy/${slug}`))); };
  const tracks = [...new Set(data?.map((m) => m.track))], words = q.trim().toLowerCase().split(/\s+/), rows = data?.filter((m) => (!track || m.track === track) && words.every((w) => `${m.title} ${m.summary} ${m.track}`.toLowerCase().includes(w))) ?? [];
  return (
    <AppShell admin wide>
      <div className="mx-auto max-w-[1360px]">
        <PageHeader title="Academy content" actions={<Button onClick={async () => { if (await free()) show({ ...NEW, track: track || NEW.track }); }}><Plus size={22} /> New lesson</Button>}>The lessons your students read. Change what you like: an update of MARGIN never touches a lesson that you’ve changed.</PageHeader>
        {!data ? <Spinner /> : (
          <div ref={top} className="grid scroll-mt-28 items-start gap-8 lg:grid-cols-[22rem_minmax(0,1fr)] lg:gap-10">
            <div className={cn("min-w-0 lg:sticky lg:top-24", open && "max-lg:hidden")}>
              <Find value={q} onChange={setQ} placeholder="Search the lessons" />
              <Groups label="Subject" className="mt-3" value={track} onChange={setTrack} groups={[{ key: "", label: "All", count: data.length }, ...tracks.map((t) => ({ key: t, label: t, count: data.filter((m) => m.track === t).length }))]} />
              <ul className="stagger mt-3 lg:max-h-[calc(100dvh-21rem)] lg:overflow-y-auto lg:overscroll-contain lg:pr-2" key={track}>{rows.map((m) => { const on = m.slug === open?.slug; return (
                <li key={m.slug} className="border-t border-rule/50 first:border-t-0"><button type="button" aria-current={on || undefined} onClick={() => choose(m.slug)} className={cn("focus-ring group relative block w-full rounded-xl px-4 py-3.5 text-left transition-[background-color,padding] duration-300 hover:bg-paper-2/70 hover:pl-6", on && "bg-paper-2 pl-6")}>
                  <span aria-hidden className={cn("absolute inset-y-3 left-0 w-1.5 origin-top rounded-r bg-hi transition-transform duration-300", on ? "scale-y-100" : "scale-y-0 group-hover:scale-y-100")} />
                  <span className="block text-lg font-semibold leading-snug">{m.title}</span>{(!m.published || !m.ours) && <span className="mt-0.5 block text-base">{!m.published && <span className="text-margin">Hidden </span>}{!m.ours && <span className="text-hi">Yours</span>}</span>}</button></li>); })}
                {!rows.length && <li className="px-4 py-5 text-lg text-ink-2">No lesson with these words.</li>}</ul>
            </div>
            {open ? <div className="min-w-0"><button type="button" onClick={async () => { if (await free()) show(null); }} className="focus-ring mb-4 inline-flex min-h-11 items-center gap-2 rounded-lg text-lg font-medium text-ink-2 hover:text-ink lg:hidden"><ArrowLeft size={21} /> All lessons</button>
              <Editor key={n} start={open} tracks={tracks} onDirty={onDirty} onSaved={(d) => { setOpen(d); reload(); }} onGone={() => { show(null); reload(); }} /></div>
              : <p className="px-2 py-6 text-xl text-ink-3 max-lg:hidden">Choose a lesson on the left.</p>}
          </div>)}
      </div>
    </AppShell>);
}
