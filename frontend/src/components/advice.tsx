"use client";
/** What MARGIN has learned from its books and essays, by part of the essay. A line opens beside the list, on a phone in a sheet. The shelf above it chooses the book. */
import { Bookmark, X } from "lucide-react";
import * as React from "react";
import { type Book, INKS, short } from "@/components/ask-books";
import { Browse, Find, Groups } from "@/components/browse";
import { useWide } from "@/components/sheet";
import { Button, Empty } from "@/components/ui";
import { api, cn, PARTS } from "@/lib/api";

export type Card = { id: number; name: string; category: string; description: string; problem: string; guidance: string; good_example: string; weak_example: string; source_id: number | null; source_ref: string; source_label: string };
type Saved = { id: number; kind: string; ref_id: number };

/** One from each source in turn, so that the first lines of a part don't all come from the same book. */
function mixed(list: Card[]) {
  const by = new Map<string, Card[]>();
  for (const c of list) { const k = c.source_id ? `${c.source_id}` : c.source_label; by.set(k, [...(by.get(k) || []), c]); }
  const rows = [...by.values()], out: Card[] = [];
  for (let n = 0; out.length < list.length; n++) for (const r of rows) if (r[n]) out.push(r[n]);
  return out;
}

function Marked({ text, words }: { text: string; words: string[] }) {
  if (!words.length) return <>{text}</>;
  const parts = text.split(new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi"));
  return <>{parts.map((p, i) => (i % 2 ? <mark key={i} className="rounded-[2px] bg-hi text-paper">{p}</mark> : p))}</>;
}

/** Whose advice it is: a book in its color from the shelf, the count of accepted essays, or MARGIN's own editors. */
function From({ c, book }: { c: Card; book?: Book }) {
  if (!book) return <span className="text-ink-3">{/^Seen in/.test(c.source_label) ? c.source_label.replace(/^Seen in (\d+ of \d+) .*/, "$1 accepted essays") : c.source_id ? short(c.source_label) : "MARGIN"}</span>;
  return <span className="font-semibold" style={{ color: INKS[book.id % INKS.length] }}>{book.author || short(book.title)}{c.source_ref && `, ${c.source_ref.replace(/ /g, "\u00a0")}`}</span>;
}

function Read({ c, words, saved, onSave }: { c: Card; words: string[]; saved: boolean; onSave: () => void }) {
  const what = c.problem || c.description;
  return (
    <article>
      <h2 className="font-display text-3xl font-bold leading-tight">{c.name}</h2>
      {what && <p className="mt-4 text-lg leading-relaxed text-ink-2"><Marked text={what} words={words} /></p>}
      {c.guidance && <p className="mt-4 font-serif text-[1.4rem] leading-relaxed"><Marked text={c.guidance} words={words} /></p>}
      {(c.weak_example || c.good_example) && <div className="sheet mt-6 space-y-4 py-6 pl-9 pr-5 text-xl leading-relaxed md:pl-12">
        {c.weak_example && <p><span className="sr-only">Weaker: </span><span className={c.good_example ? "pen-out [--pen:#e0368a] !text-[#6a7099]" : ""}>{c.weak_example}</span></p>}
        {c.good_example && <p><span className="sr-only">Stronger: </span>{c.good_example}</p>}</div>}
      <p className="mt-6 text-base text-ink-3">{/^Seen in/.test(c.source_label) ? c.source_label : `From ${c.source_label || "MARGIN"}${c.source_ref ? `, ${c.source_ref}` : ""}`}</p>
      <Button variant="outline" className="mt-5" disabled={saved} onClick={onSave}><Bookmark size={21} fill={saved ? "currentColor" : "none"} /> {saved ? "Saved" : "Save it"}</Button>
    </article>);
}

export function Advice({ cards, books, only, setOnly, saved, onSaved }: { cards: Card[]; books: Book[]; only: number[]; setOnly: (ids: number[]) => void; saved: Saved[]; onSaved: () => void }) {
  const [part, setPart] = React.useState<string | null>(null), [q, setQ] = React.useState(""), [chosenOne, setOpen] = React.useState<number | null>(null), late = React.useDeferredValue(q), wide = useWide(1024);
  const words = React.useMemo(() => [...new Set(late.toLowerCase().split(/\s+/).filter((w) => w.length > 1))], [late]);
  const byId = React.useMemo(() => new Map(books.map((b) => [b.id, b])), [books]);
  const text = React.useMemo(() => new Map(cards.map((c) => [c.id, `${c.name} ${c.problem || c.description} ${c.guidance} ${c.source_label} ${PARTS[c.category] || ""}`.toLowerCase()])), [cards]);
  const found = React.useMemo(() => cards.filter((c) => (!only.length || only.includes(c.source_id!)) && words.every((w) => text.get(c.id)!.includes(w))), [cards, only, words, text]);
  const parts = React.useMemo(() => {
    const by = new Map<string, Card[]>();
    for (const c of found) { const k = PARTS[c.category] ? c.category : "general"; by.set(k, [...(by.get(k) || []), c]); }
    return Object.keys(PARTS).filter((k) => by.has(k)).map((k) => [k, mixed(by.get(k)!)] as const);
  }, [found]);
  // Whoever looks for a word or in one book wants all of it. Otherwise one part of the essay is enough at a time.
  const all = !!words.length || !!only.length, at = part !== null && (!part || parts.some(([k]) => k === part)) ? part : all ? "" : parts[0]?.[0] ?? "";
  const rows = parts.filter(([k]) => !at || k === at).flatMap(([, list]) => list);
  // Beside the list there is always something to read. A phone waits for the finger.
  const open = rows.some((c) => c.id === chosenOne) ? chosenOne : wide ? rows[0]?.id ?? null : null, now = cards.find((c) => c.id === open), isSaved = new Set(saved.filter((s) => s.kind === "principle").map((s) => s.ref_id));
  const chosen = only.map((id) => byId.get(id)).filter(Boolean) as Book[], show = React.useCallback((c: Card | null) => setOpen(c?.id ?? null), []);
  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3"><Find className="min-w-0 flex-1 basis-72 md:max-w-xl" value={q} onChange={(v) => { setQ(v); setPart(null); }} placeholder="Find advice" />
        <p className="text-base text-ink-3" role="status">{found.length === cards.length ? `${cards.length} pieces of advice` : `${found.length} of ${cards.length}`}
          {chosen.length > 0 && <> from {chosen.map((b) => short(b.title)).join(" and ")}. <button onClick={() => setOnly([])} className="focus-ring min-h-10 rounded font-semibold text-hi hover:underline"><X size={20} className="-mt-0.5 inline" aria-hidden /> All books</button></>}</p></div>
      {!found.length ? <div className="mt-6">{words.length ? <Empty title="No advice with these words">Try a shorter word{only.length ? ", or all books" : ""}. Or ask the books above: they are searched in full.</Empty>
        : <Empty title={only.length > 1 ? "No advice from these books yet" : "No advice from this one yet"} action={<Button variant="outline" onClick={() => setOnly([])}>Show all books</Button>}>MARGIN hasn’t written any down so far. You can already ask a question above: every page is searched.</Empty>}</div> : <>
        <Groups line label="Part of the essay" className="mb-5 mt-4" value={at} onChange={(k) => { setPart(k); setOpen(null); }} groups={[...parts.map(([k, list]) => ({ key: k, label: PARTS[k], count: list.length })), { key: "", label: "Everything", count: found.length }]} />
        <Browse rows={rows} id={(c) => c.id} open={now ? open : null} onOpen={show} name="Advice" turn={`${at} ${late} ${only.join()}`} many={8}
          row={(c) => <><span className={cn("block font-serif text-xl leading-snug", c.id === open && "font-semibold")}><Marked text={c.name} words={words} /></span><span className="mt-1 block text-base"><From c={c} book={c.source_id ? byId.get(c.source_id) : undefined} /></span></>}
          panel={now && <Read c={now} words={words} saved={isSaved.has(now.id)} onSave={async () => { await api("/saved", { method: "POST", json: { kind: "principle", ref_id: now.id } }); onSaved(); }} />} /></>}
    </div>);
}
