"use client";
import { Trash2 } from "lucide-react";
import Link from "@/components/link";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import { Advice, type Card } from "@/components/advice";
import { AskBooks, type Book } from "@/components/ask-books";
import { useFetch } from "@/components/auth";
import { Groups, useSome } from "@/components/browse";
import { AppShell } from "@/components/shell";
import { Empty, PageHeader, Spinner } from "@/components/ui";
import { api, CATEGORY_LABELS } from "@/lib/api";

const KIND: Record<string, string> = { principle: "Advice", example: "Example essay", module: "Lesson" };
type Kept = { id: number; kind: string; ref_id: number; title: string; link: string };

function Saved({ all, onGone }: { all: Kept[]; onGone: () => void }) {
  const { some, more } = useSome(all, 10);
  if (!all.length) return <Empty title="Nothing saved yet">Press “Save it” in a lesson or beside a piece of advice, and it waits for you here.</Empty>;
  return <><ul className="stagger">{some.map((s) => (
    <li key={s.id} className="flex items-center gap-2 border-t border-rule/50 first:border-t-0"><Link href={s.link} className="focus-ring group min-w-0 flex-1 rounded-xl px-4 py-4 transition-[background-color,padding] duration-300 hover:bg-paper-2/70 hover:pl-6"><span className="block text-xl font-semibold leading-snug">{s.title}</span><span className="block text-base text-ink-3">{KIND[s.kind] || s.kind}</span></Link>
      <button type="button" aria-label={`Remove ${s.title}`} onClick={async () => { await api(`/saved/${s.id}`, { method: "DELETE" }); onGone(); }} className="focus-ring flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-ink-3 hover:bg-margin-soft hover:text-margin"><Trash2 size={22} /></button></li>))}</ul>{more}</>;
}

function Shelves() {
  const params = useSearchParams(), [tab, setTab] = React.useState("advice"), [picked, setOnly] = React.useState<number[]>(() => (params.get("book") || "").split(",").map(Number).filter(Boolean)); // from the credits
  const { data: books } = useFetch<Book[]>("/knowledge/shelf"), { data: cards } = useFetch<Card[]>("/principles"), { data: examples } = useFetch<any[]>("/examples"), { data: saved, reload } = useFetch<Kept[]>("/saved");
  const only = React.useMemo(() => (books ? picked.filter((id) => books.some((b) => b.id === id)) : picked), [books, picked]);
  return (
    <AppShell>
      <PageHeader title="Ask the books">Everything MARGIN has read about writing essays. Ask a question: the books that know the answer turn to you, with the page it stands on.</PageHeader>
      <AskBooks books={books} only={only} setOnly={setOnly} />
      <Groups label="What to look at" className="mb-6 border-b border-rule/50 pb-3 [&_button]:!text-xl md:[&_button]:!text-2xl" value={tab} onChange={setTab} groups={[{ key: "advice", label: "Advice", count: cards?.length ?? "" }, { key: "examples", label: "Example essays", count: examples?.length ?? "" }, { key: "saved", label: "Saved", count: saved?.length ?? "" }]} />
      {tab === "advice" && (!cards || !books ? <Spinner /> : !cards.length ? <Empty title="No advice yet">It appears here as soon as MARGIN has read its first book.</Empty> : <Advice cards={cards} books={books} only={only} setOnly={setOnly} saved={saved || []} onSaved={reload} />)}
      {tab === "examples" && (!examples ? <Spinner /> : !examples.length ? <Empty title="No example essays yet">An essay appears here only when its writer agreed. They are for learning, never for copying.</Empty> : (
        <div className="stagger grid gap-5 md:grid-cols-2">{examples.map((e) => (
          <Link key={e.id} href={`/library/examples/${e.id}`} className="lift pane focus-ring rounded-2xl border border-rule/60 p-6 md:p-7">
            <span className="block font-display text-2xl font-bold leading-tight">{e.title}</span><span className="mt-1 block text-base text-ink-3">{CATEGORY_LABELS[e.category] || "Essay"}</span><span className="mt-3 line-clamp-3 font-serif text-lg text-ink-2">{e.excerpt}</span></Link>))}</div>))}
      {tab === "saved" && (!saved ? <Spinner /> : <Saved all={saved} onGone={reload} />)}
    </AppShell>
  );
}

export default function Page() { return <React.Suspense><Shelves /></React.Suspense>; }
