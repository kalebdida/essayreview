"use client";
/** What MARGIN has learned from its books and essays, laid out like the index at the back of a book: by part of the essay, each line with where it comes from.
 *  A line opens where it stands. The shelf above the index chooses the book. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Bookmark, Search, X } from "lucide-react";
import * as React from "react";
import { type Book, INKS, short } from "@/components/ask-books";
import { Button, Empty } from "@/components/ui";
import { api, cn } from "@/lib/api";

export type Lesson = { id: number; name: string; category: string; description: string; problem: string; guidance: string; good_example: string; weak_example: string; source_id: number | null; source_ref: string; source_label: string };
type Saved = { id: number; kind: string; ref_id: number };

const PARTS: Record<string, string> = { subject: "Finding a subject", opening: "The opening", narrative: "Telling the story", specificity: "Detail", reflection: "Reflection", authenticity: "Honesty", character: "Who you are",
  voice: "Voice", structure: "Structure", ending: "The ending", prompt_fulfillment: "Answering the prompt", institutional_fit: "Why this college", concision: "Cutting", process: "Ways of working", technical: "Grammar", general: "Everything else" };
const AT_FIRST = 4, AT_ONCE = 40;

/** One from each source in turn, so that the first lines of a part don't all come from the same book. */
function mixed(list: Lesson[]) {
  const by = new Map<string, Lesson[]>();
  for (const c of list) { const k = c.source_id ? `${c.source_id}` : c.source_label; by.set(k, [...(by.get(k) || []), c]); }
  const rows = [...by.values()], out: Lesson[] = [];
  for (let n = 0; out.length < list.length; n++) for (const r of rows) if (r[n]) out.push(r[n]);
  return out;
}

function Marked({ text, words }: { text: string; words: string[] }) {
  if (!words.length) return <>{text}</>;
  const parts = text.split(new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi"));
  return <>{parts.map((p, i) => (i % 2 ? <mark key={i} className="rounded-[2px] bg-hi text-paper">{p}</mark> : p))}</>;
}

/** Whose advice it is: a book in its colour from the shelf, the count of accepted essays, or MARGIN's own editors. */
function From({ c, book }: { c: Lesson; book?: Book }) {
  if (!book) return <span className="text-ink-3">{/^Seen in/.test(c.source_label) ? c.source_label.replace(/^Seen in (\d+ of \d+) .*/, "$1 accepted essays") : c.source_id ? short(c.source_label) : "MARGIN"}</span>;
  return <span className="font-semibold" style={{ color: INKS[book.id % INKS.length] }}>{book.author || short(book.title)}{c.source_ref && `, ${c.source_ref.replace(/ /g, "\u00a0")}`}</span>;
}

function Line({ c, book, words, open, onOpen, saved, onSave }: { c: Lesson; book?: Book; words: string[]; open: boolean; onOpen: () => void; saved: boolean; onSave: () => void }) {
  const what = c.problem || c.description;
  return (
    <li className="border-b border-rule/70 last:border-0">
      <button type="button" data-lesson={c.id} aria-expanded={open} onClick={onOpen} className="focus-ring group grid w-full items-baseline gap-x-6 gap-y-0.5 rounded py-3 text-left sm:grid-cols-[1fr_auto]">
        <span className="font-serif text-[17px] leading-snug text-ink"><span className={cn("hl-pick group-hover:[background-size:100%_.55em]", open && "[background-size:100%_.55em]")}><Marked text={c.name} words={words} /></span></span>
        <span className="text-[12.5px] sm:max-w-60 sm:text-right"><From c={c} book={book} /></span>
      </button>
      <AnimatePresence initial={false}>{open && (
        <motion.div key="open" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.38, ease: [0.2, 0.8, 0.2, 1] }} className="overflow-hidden">
          <div className="relative mb-5 mt-1 max-w-2xl pl-5">
            <motion.span aria-hidden className="absolute bottom-0 left-0 top-0 w-[2px] origin-top bg-margin/70" initial={{ scaleY: 0 }} animate={{ scaleY: 1 }} transition={{ delay: 0.1, duration: 0.45 }} />
            {what && <p className="text-[15px] leading-relaxed text-ink-2"><Marked text={what} words={words} /></p>}
            {c.guidance && <p className="mt-2 font-serif text-[17.5px] leading-[1.7] text-ink"><Marked text={c.guidance} words={words} /></p>}
            {(c.weak_example || c.good_example) && <div className="mt-4 grid gap-4 sm:grid-cols-2">
              {c.weak_example && <p className="font-serif text-[15.5px] leading-relaxed text-ink-2"><span className="mb-1 block font-sans text-xs font-semibold text-margin">Weaker</span>{c.weak_example}</p>}
              {c.good_example && <p className="font-serif text-[15.5px] leading-relaxed text-ink"><span className="mb-1 block font-sans text-xs font-semibold text-sage">Stronger</span>{c.good_example}</p>}</div>}
            <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-[13px] text-ink-3">
              <span>{/^Seen in/.test(c.source_label) ? c.source_label : `From ${c.source_label || "MARGIN"}${c.source_ref ? `, ${c.source_ref}` : ""}`}</span>
              <Button size="sm" variant="ghost" className="-ml-2" disabled={saved} onClick={onSave}><Bookmark size={14} fill={saved ? "currentColor" : "none"} /> {saved ? "Saved" : "Save"}</Button>
            </div>
          </div>
        </motion.div>)}</AnimatePresence>
    </li>);
}

export function Lessons({ cards, books, only, setOnly, saved, onSaved }: { cards: Lesson[]; books: Book[]; only: number[]; setOnly: (ids: number[]) => void; saved: Saved[]; onSaved: () => void }) {
  const [part, setPart] = React.useState(""), [q, setQ] = React.useState(""), [open, setOpen] = React.useState<number | null>(null), [more, setMore] = React.useState(1);
  const top = React.useRef<HTMLDivElement>(null), edge = React.useRef<HTMLSpanElement>(null), late = React.useDeferredValue(q);
  const [stuck, setStuck] = React.useState(false); // the parts stay in reach under the menu, and only then need a ground of their own
  React.useEffect(() => {
    const watch = new IntersectionObserver(([e]) => setStuck(!e.isIntersecting && e.boundingClientRect.top < 100), { rootMargin: "-69px 0px 0px" });
    watch.observe(edge.current!); return () => watch.disconnect();
  }, []);
  const words = React.useMemo(() => [...new Set(late.toLowerCase().split(/\s+/).filter((w) => w.length > 1))], [late]);
  const byId = React.useMemo(() => new Map(books.map((b) => [b.id, b])), [books]);
  const text = React.useMemo(() => new Map(cards.map((c) => [c.id, `${c.name} ${c.problem || c.description} ${c.guidance} ${c.source_label} ${PARTS[c.category] || ""}`.toLowerCase()])), [cards]);
  const found = React.useMemo(() => cards.filter((c) => (!only.length || only.includes(c.source_id!)) && words.every((w) => text.get(c.id)!.includes(w))), [cards, only, words, text]);
  const parts = React.useMemo(() => {
    const by = new Map<string, Lesson[]>();
    for (const c of found) { const k = PARTS[c.category] ? c.category : "general"; by.set(k, [...(by.get(k) || []), c]); }
    return Object.keys(PARTS).filter((k) => by.has(k)).map((k) => [k, mixed(by.get(k)!)] as const);
  }, [found]);
  const shown = parts.filter(([k]) => !part || k === part), all = !!part || !!words.length || !!only.length, isSaved = new Set(saved.filter((s) => s.kind === "principle").map((s) => s.ref_id));
  React.useEffect(() => { setMore(1); }, [part, late, only]);
  React.useEffect(() => { if (part && !parts.some(([k]) => k === part)) setPart(""); }, [part, parts]); // nothing about it in this book, or with these words
  const pick = (k: string) => { setPart(k); if ((top.current?.getBoundingClientRect().top ?? 0) < 0) top.current?.scrollIntoView({ block: "start" }); };
  const chosen = only.map((id) => byId.get(id)).filter(Boolean) as Book[];
  let room = AT_ONCE * more; // how many lines may still be shown
  return (
    <div ref={top} className="scroll-mt-20">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-2">
        <label className="relative min-w-0 flex-1 basis-64 md:max-w-md"><span className="sr-only">Find a lesson</span><Search size={17} aria-hidden className="absolute left-1 top-1/2 -translate-y-1/2 text-ink-3" />
          <input value={q} onChange={(e) => setQ(e.target.value)} type="search" placeholder="Find a lesson" autoComplete="off" enterKeyHint="search"
            className="focus-ring w-full rounded-t-md border-b-2 border-rule bg-transparent py-2 pl-8 pr-2 text-base text-ink outline-none transition-colors placeholder:text-ink-3 focus:border-hi" /></label>
        <p className="text-sm text-ink-3" role="status">{found.length === cards.length ? `${cards.length} lessons` : `${found.length} of ${cards.length} lessons`}
          {chosen.length > 0 && <> from {chosen.map((b) => short(b.title)).join(" and ")}. <button onClick={() => setOnly([])} className="focus-ring rounded font-semibold text-hi hover:underline"><X size={13} className="-mt-0.5 inline" aria-hidden /> All books</button></>}</p>
      </div>
      <span ref={edge} aria-hidden className="mt-3 block h-px" />
      <div className={cn("sticky top-[calc(var(--bar,84px)-16px)] z-10 -mx-4 overflow-x-auto px-4 py-2 transition-[background-color] duration-300 [scrollbar-width:none] md:overflow-visible md:rounded-b-2xl", stuck && "bg-paper shadow-[0_14px_18px_-16px_rgb(0_0_0/.7)]")} role="group" aria-label="Part of the essay">
        <div className="flex w-max gap-1.5 md:w-auto md:flex-wrap">{[["", "Everything", found.length] as const, ...parts.map(([k, list]) => [k, PARTS[k], list.length] as const)].map(([k, name, n]) => (
          <button key={k} type="button" aria-pressed={part === k} onClick={() => pick(k)} className={cn("focus-ring whitespace-nowrap rounded-full px-3 py-1.5 text-[13.5px] font-medium transition-colors", part === k ? "bg-ink text-paper" : "text-ink-2 hover:bg-paper-2 hover:text-ink")}>
            {name} <span className={part === k ? "text-paper/70" : "text-ink-3"}>{n}</span></button>))}</div>
      </div>
      {!found.length ? <div className="mt-6">{words.length ? <Empty title="No lesson with these words">Try a shorter word{only.length ? ", or all books" : ""}. Or ask the books above: they are searched in full.</Empty>
        : <Empty title={only.length > 1 ? "No lessons from these books yet" : "No lessons from this one yet"} action={<Button variant="outline" onClick={() => setOnly([])}>Show all lessons</Button>}>MARGIN hasn’t written any down so far. You can already ask a question above: every page is searched.</Empty>}</div> : shown.map(([k, list]) => {
        const n = Math.max(0, Math.min(list.length, all ? room : AT_FIRST)); room -= n;
        return n > 0 && (
          <section key={k} aria-labelledby={`part-${k}`} className="animate-rise border-t border-rule py-6 md:grid md:grid-cols-[13rem_1fr] md:gap-10">
            <div className="md:sticky md:top-44 md:self-start"><h2 id={`part-${k}`} className="font-display text-[1.7rem] font-bold leading-tight tracking-[-.01em]">{PARTS[k]}</h2>
              {n < list.length && !all && <button type="button" onClick={() => pick(k)} className="focus-ring mt-1 hidden items-center gap-1 rounded text-sm font-semibold text-hi hover:underline md:inline-flex">All {list.length} <ArrowRight size={14} /></button>}</div>
            <div className="min-w-0"><ul className="mt-1 md:mt-0">{list.slice(0, n).map((c) => (
              <Line key={c.id} c={c} book={c.source_id ? byId.get(c.source_id) : undefined} words={words} open={open === c.id} onOpen={() => setOpen((o) => (o === c.id ? null : c.id))} saved={isSaved.has(c.id)}
                onSave={async () => { await api("/saved", { method: "POST", json: { kind: "principle", ref_id: c.id } }); onSaved(); }} />))}</ul>
              {n < list.length && !all && <button type="button" onClick={() => pick(k)} className="focus-ring mt-2 inline-flex items-center gap-1 rounded text-sm font-semibold text-hi hover:underline md:hidden">All {list.length} about this <ArrowRight size={14} /></button>}</div>
          </section>);
      })}
      {all && found.length > 0 && shown.reduce((s, [, l]) => s + l.length, 0) > AT_ONCE * more && <div className="border-t border-rule pt-6"><Button variant="outline" onClick={() => setMore((m) => m + 1)}>Show more</Button></div>}
    </div>);
}
