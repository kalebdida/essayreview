"use client";
/** A paragraph from one of the student's own essays, to work on in a lesson. */
import { ArrowLeft, FileText } from "lucide-react";
import * as React from "react";
import { countWords } from "@/lib/api";
import { useFetch } from "../auth";
import { Slip } from "../guide/paper";
import { Sheet } from "../sheet";
import { Button, Spinner } from "../ui";

type Essay = { id: number; title: string; institution: string; word_count: number };

function Paragraphs({ id, put }: { id: number; put: (text: string) => void }) {
  const { data } = useFetch<{ content_text: string }>(`/essays/${id}`), all = (data?.content_text ?? "").split(/\n+/).map((t) => t.trim()).filter((t) => countWords(t) > 4);
  if (!data) return <Spinner />;
  return all.length ? <div className="space-y-4 px-1 pb-2">{all.map((t, i) => <Slip key={i} id={`${id}-${i}`} q={`Paragraph ${i + 1}, ${countWords(t)} words`} lines={4} onClick={() => put(t)} name="Take">{t}</Slip>)}</div> : <p className="text-lg text-ink-2">There is no text in it yet.</p>;
}

function Choose({ put }: { put: (text: string) => void }) {
  const { data } = useFetch<Essay[]>("/essays"), [from, setFrom] = React.useState<Essay | null>(null), written = data?.filter((e) => e.word_count > 4);
  if (from) return <><button type="button" onClick={() => setFrom(null)} className="focus-ring mb-4 inline-flex min-h-10 items-center gap-2 rounded-lg text-base text-ink-2 hover:text-ink"><ArrowLeft size={20} /> {from.title}</button><Paragraphs id={from.id} put={put} /></>;
  if (!written) return <Spinner />;
  if (!written.length) return <p className="text-lg leading-relaxed text-ink-2">You have no essay here yet. Paste a paragraph onto the sheet instead.</p>;
  return <ul>{written.map((e) => <li key={e.id} className="border-t border-rule/50 first:border-t-0"><button type="button" onClick={() => setFrom(e)} className="focus-ring block w-full rounded-xl px-3 py-3.5 text-left transition hover:bg-paper-2 hover:pl-5"><span className="block text-lg font-semibold leading-snug">{e.title}</span><span className="block text-base text-ink-3">{e.institution && `${e.institution}, `}{e.word_count} words</span></button></li>)}</ul>;
}

export function Bring({ onText }: { onText: (text: string) => void }) {
  const [open, setOpen] = React.useState(false), close = React.useCallback(() => setOpen(false), []);
  return (<>
    <Button type="button" variant="ghost" onClick={() => setOpen(true)}><FileText size={22} /> Bring in a paragraph of mine</Button>
    <Sheet open={open} close={close} label="Which paragraph?"><div className="overflow-y-auto overscroll-contain px-6 pb-8 pt-2 md:pt-6">
      <h2 className="mb-4 font-display text-2xl font-bold">Which paragraph?</h2>{open && <Choose put={(t) => { onText(t); close(); }} />}</div></Sheet>
  </>);
}
