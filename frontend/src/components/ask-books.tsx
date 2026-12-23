"use client";
/** A question to the library (knowledge/ask.py). The books look through themselves, and those that have the answer turn to you.
 *  Nothing is sent before Ask is pressed, and the questions of a visit are gone when the page is closed. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, X } from "lucide-react";
import * as React from "react";
import { useAi } from "@/components/ai";
import Link from "@/components/link";
import { Button, ErrorNote, useStay } from "@/components/ui";
import { api } from "@/lib/api";
import { useCalm } from "@/lib/calm";

export const INKS = ["#ffe14d", "#ff6fae", "#5fe8b5", "#7cc4ff", "#ffa34d", "#b9a6ff"];
const DARK = "#0e1433", COVER = 10.4, TURN = 48;
export type Book = { id: number; title: string; author: string; pages: number | null };
type Place = { chunk_id: number; source_id: number; title: string; author: string; section: string; page_start: number | null; page_end: number | null; text: string };
type Answer = { question: string; found: "yes" | "partly" | "no" | "unchecked"; points: { text: string; from: number[] }[]; places: Place[] };

const TRY = ["How do I end without a moral?", "Can I write about a sports injury?", "What makes a good “Why this college” essay?", "How do I sound like myself?", "When does a joke work?", "How do I cut a hundred words?"];
const LEAD = { yes: "", partly: "The books answer a part of this.", no: "The books don’t answer this.",
  unchecked: "MARGIN wrote an answer, but it didn’t pass its own checks (only new words, and nothing that the books don’t say), so you don’t see it. Asking in another way often helps." };

// Asked about an essay or about oneself? A page can't tell, so the answer comes as always, with this above it.
const CARE = /\b(kill(?:ing)? myself|end(?:ing)? my life|suicid\w*|want to die|(?:hurt|harm|cut)(?:ting|ing)? myself|self[- ]harm\w*)\b/i;

const page = (p: Place) => (p.page_start ? `p.\u00a0${p.page_start}${p.page_end && p.page_end !== p.page_start ? `–${p.page_end}` : ""}` : "");
export const short = (title: string) => title.split(/[:(]|, \d+\w+ edition/)[0].trim();

/** Sizes are in em: the shelf's own letters are bigger on a wide screen, and the books with them. */
function OnShelf({ b, i, of, chosen, out, dim, searching, onClick }: { b: Book; i: number; of: number; chosen: boolean; out: boolean; dim: boolean; searching: boolean; onClick: () => void }) {
  const ink = INKS[b.id % INKS.length], width = Math.min(7, 4 + Math.sqrt(b.pages || 20) / 10), lit = chosen || out;
  const turned = width * Math.cos((TURN * Math.PI) / 180) + COVER * Math.sin((TURN * Math.PI) / 180);
  return (
    <motion.button type="button" data-book={b.id} data-out={out || undefined} aria-pressed={chosen} onClick={onClick}
      className="focus-ring relative shrink-0 rounded-sm" style={{ height: `${15.8 + ((b.id * 37) % 5) * 1.2}em`, perspective: "90em" }} initial={{ width: `${width}em`, y: "-4.6em", opacity: 0 }}
      animate={searching ? { width: `${width}em`, y: ["0em", "-1.6em", "0em"], opacity: 1 } : { width: `${out ? turned : width}em`, y: lit ? "-1.2em" : "0em", opacity: 1 }}
      whileHover={searching ? undefined : { y: "-1.2em" }}
      transition={searching ? { duration: 0.6, delay: i * 0.08, repeat: Infinity, repeatDelay: of * 0.08 } : { type: "spring", stiffness: 210, damping: 22, delay: Math.min(i, 12) * 0.03 }}>
      <motion.span className="absolute left-0 top-0 block h-full [transform-style:preserve-3d]" style={{ width: `${width}em`, transformOrigin: "0% 50%" }} initial={false} animate={{ rotateY: out ? -TURN : 0 }} transition={{ type: "spring", stiffness: 120, damping: 15 }}>
        <span className="absolute inset-0 flex items-center justify-center overflow-hidden rounded-t-md border-x border-t px-[.3em] py-[1em] transition-colors duration-300" style={{ borderColor: dim ? "#2c3672" : ink, background: lit ? ink : "#151c45", color: lit ? DARK : dim ? "#8a92c0" : ink }}>
          <span className="line-clamp-2 max-h-full rotate-180 text-center font-display text-[1.3em] font-bold leading-tight [writing-mode:vertical-rl]">{b.title}</span><span className="sr-only">{b.author}</span></span>
        <span aria-hidden className="absolute left-full top-0 flex h-full origin-left flex-col justify-between overflow-hidden rounded-r-md p-[.9em] text-left [backface-visibility:hidden]" style={{ width: `${COVER}em`, transform: "rotateY(90deg)", background: `color-mix(in srgb, ${ink} 82%, ${DARK})`, color: DARK }}>
          <span className="line-clamp-6 font-display text-[1.3em] font-extrabold leading-[1.1]">{short(b.title)}</span>
          <span className="line-clamp-2 text-[1.05em] font-semibold leading-tight">{b.author}</span></span>
      </motion.span>
    </motion.button>);
}

/** Where something stands: the book in its colour, the page and the chapter. */
function At({ p, hot }: { p: Place; hot?: boolean }) {
  const chapter = p.section.split("›").pop()!.trim();  // "ANALYSIS" on every page of a book doesn't help to find one
  return (
    <span className="block min-w-0 text-sm leading-snug">
      <span className="font-semibold" style={{ background: INKS[p.source_id % INKS.length], color: DARK, boxDecorationBreak: "clone", padding: "1px 6px", borderRadius: 3, outline: hot ? "2px solid #f4f0e6" : undefined }}>
        {[p.author || short(p.title), page(p)].filter(Boolean).join(", ")}</span>
      {chapter.includes(" ") && <span className="mt-1 line-clamp-2 text-ink-3">{chapter}</span>}
    </span>);
}

function Said({ a, onPoint }: { a: Answer; onPoint: (ids: number[] | null) => void }) {
  const at = new Map(a.places.map((p) => [p.chunk_id, p])), used = new Set(a.points.flatMap((p) => p.from));
  const more = a.places.filter((p) => !used.has(p.chunk_id)).slice(0, 4), [on, setOn] = React.useState(-1);
  const point = (n: number) => { setOn(n); onPoint(n < 0 ? null : a.points[n].from.map((id) => at.get(id)!.source_id)); };
  return (
    <motion.div key={a.question} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} data-testid="answer">
      <h2 className="font-display text-2xl font-bold leading-tight tracking-[-.01em] md:text-[2rem]">{a.question}</h2>
      {CARE.test(a.question) && <p className="mt-3 max-w-2xl border-l-2 border-sage pl-4 text-base leading-relaxed text-ink">If this is about how you feel right now, you don’t have to be alone with it. Talk to someone you trust, or find a free helpline for your country at <a className="focus-ring rounded font-semibold text-sage underline" href="https://findahelpline.com" target="_blank" rel="noreferrer">findahelpline.com</a>.</p>}
      {LEAD[a.found] && <p className="mt-3 max-w-2xl text-base leading-relaxed text-ink-2">{LEAD[a.found]}</p>}
      <ol className="mt-5">{a.points.map((p, n) => (
        <motion.li key={n} initial={{ opacity: 0, x: 26 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.15 + n * 0.28, duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }} onPointerMove={() => on !== n && point(n)} onPointerLeave={() => point(-1)}
          className="relative grid gap-x-7 gap-y-3 py-4 md:grid-cols-[13.5rem_1fr]">
          <motion.span aria-hidden className="absolute bottom-0 top-0 hidden w-px origin-top bg-margin/60 md:block" style={{ left: "14.4rem" }} initial={{ scaleY: 0 }} animate={{ scaleY: 1 }} transition={{ delay: 0.15 + n * 0.28, duration: 0.5 }} />
          <p className="font-serif text-lg leading-[1.7] text-ink md:order-2 md:pl-4">{p.text}</p>
          <div className="flex flex-wrap gap-x-5 gap-y-2 md:order-1 md:block md:space-y-3 md:pt-1 md:text-right">{p.from.map((id) => <At key={id} p={at.get(id)!} hot={on === n} />)}</div>
        </motion.li>))}</ol>
      {more.length > 0 && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 + a.points.length * 0.28 }} className="mt-6">
          <h3 className="text-sm font-semibold text-ink-2">{a.points.length ? "More on this in" : "These pages come closest"}</h3>
          <ul className="mt-3 grid gap-x-8 gap-y-3 sm:grid-cols-2">{more.map((p) => (
            <li key={p.chunk_id}><At p={p} />{p.text && <details className="mt-1 text-sm"><summary className="focus-ring cursor-pointer rounded font-semibold text-hi">Read the passage</summary><p className="mt-2 font-serif leading-relaxed text-ink-2">{p.text}</p></details>}</li>))}</ul>
        </motion.div>)}
      {a.points.length > 0 && <p className="mt-6 text-sm text-ink-3">Written by AI from these pages, in new words. It can be wrong; the pages are there so that you can check.</p>}
    </motion.div>);
}

/** `only`: the books somebody has tapped. They are asked alone, and the index below shows what they teach. */
export function AskBooks({ books, only, setOnly }: { books: Book[] | null; only: number[]; setOnly: React.Dispatch<React.SetStateAction<number[]>> }) {
  const ai = useAi();
  const [q, setQ] = React.useState("");
  const [answers, setAnswers] = React.useState<Answer[]>([]), [shown, setShown] = React.useState(0), [hot, setHot] = React.useState<number[] | null>(null);
  const [busy, setBusy] = React.useState(""), [err, setErr] = React.useState<string | null>(null);
  const calm = useCalm(), shelf = React.useRef<HTMLDivElement>(null), stay = useStay(!!busy), a = busy ? undefined : answers[shown];
  const ask = async (question: string) => {
    question = question.trim();
    if (busy || question.length < 3) return;
    setQ(question); setBusy(question); setErr(null); setHot(null);
    shelf.current?.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" }); // the books and their answer on one screen
    try {
      const got = await api<Omit<Answer, "question">>("/knowledge/ask", { method: "POST", json: { question, books: only } });
      setAnswers((all) => [{ ...got, question }, ...all]); setShown(0); setQ("");
    } catch (e: any) { setErr(e.message); } finally { setBusy(""); }
  };
  const cited = a ? hot || a.places.filter((p) => a.points.some((x) => x.from.includes(p.chunk_id))).map((p) => p.source_id) : [];
  const first = cited[0];
  React.useEffect(() => { // on a phone the shelf is wider than the screen
    const book = first !== undefined && shelf.current?.querySelector<HTMLElement>(`[data-book="${first}"]`);
    if (book) shelf.current!.scrollTo({ left: book.offsetLeft - 60, behavior: "smooth" });
  }, [first, a]);
  if (books && !books.length) return null; // an empty library can't answer
  const picked = (books || []).filter((b) => only.includes(b.id));
  return (
    <section aria-label="Ask the books" className="mb-14">
      <form onSubmit={(e) => { e.preventDefault(); ask(q); }} className="flex flex-wrap items-end gap-3">
        <label className="min-w-0 flex-1 basis-72"><span className="sr-only">Your question about writing</span>
          <input value={q} onChange={(e) => setQ(e.target.value)} maxLength={300} placeholder="Ask anything about writing your essay" enterKeyHint="send" autoComplete="off"
            className="focus-ring w-full rounded-t-md border-b-2 border-rule bg-transparent px-1 py-2 font-display text-xl font-semibold text-ink outline-none transition-colors placeholder:font-medium placeholder:text-ink-3 focus:border-hi md:text-2xl" /></label>
        <Button type="submit" size="lg" disabled={!!busy || q.trim().length < 3}>{busy ? "Looking…" : "Ask"} {!busy && <ArrowRight size={21} />}</Button>
      </form>
      {ai?.hosted && !answers.length && <p className="mt-2 text-sm text-ink-3">“Ask” sends your question to {ai.by}. MARGIN doesn’t keep it.</p>}
      {!answers.length && !busy && <ul className="mt-3 flex flex-wrap gap-x-7">{TRY.map((t, i) => (
        <motion.li key={t} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25 + i * 0.06 }}><button onClick={() => ask(t)} className="focus-ring group min-h-11 rounded text-left font-serif text-lg text-ink-2 hover:text-ink"><span className="hl-pick">{t}</span></button></motion.li>))}</ul>}
      <div ref={shelf} className="relative -mx-4 scroll-mt-16 overflow-x-auto px-4 pt-7 text-xs md:mx-0 md:px-0 md:text-sm">
        <div className="flex min-h-[21.6em] min-w-max items-end gap-[.6em] border-b-[10px] border-rule px-3">
          {(books || []).map((b, i) => <OnShelf key={b.id} b={b} i={i} of={books!.length} searching={!!busy && (!only.length || only.includes(b.id))} chosen={only.includes(b.id)} out={cited.includes(b.id)} dim={cited.length > 0 && !cited.includes(b.id)}
            onClick={() => setOnly((o) => (o.includes(b.id) ? o.filter((x) => x !== b.id) : [...o, b.id]))} />)}
        </div>
      </div>
      <p className="mt-3 min-h-6 text-sm text-ink-3">{picked.length ? <>Only asking {picked.map((b) => short(b.title)).join(" and ")}. <button onClick={() => setOnly([])} className="focus-ring rounded font-semibold text-hi hover:underline"><X size={18} className="mb-0.5 inline" /> Ask all of them</button></> : "Tap a book to ask only that one."} <Link href="/library/credits" className="focus-ring ml-3 rounded font-semibold text-hi hover:underline">Credits</Link></p>
      <div {...stay} className="mt-8 outline-none">
        <ErrorNote error={err} />
        <AnimatePresence mode="wait">{busy ? (
          <motion.p key="busy" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="font-serif text-lg text-ink-2"><span className="reading">{picked.length ? `Looking through ${picked.map((b) => short(b.title)).join(" and ")}…` : `Looking through ${books?.length || "the"} books and articles…`}</span></motion.p>)
          : a && <Said key={`${answers.length}-${shown}`} a={a} onPoint={setHot} />}</AnimatePresence>
      </div>
      {answers.length > 1 && !busy && <div className="mt-8 border-t border-rule pt-4"><h3 className="text-sm font-semibold text-ink-2">Asked before</h3>
        <ul className="mt-2 space-y-1.5">{answers.map((x, n) => n !== shown && <li key={n}><button onClick={() => { setShown(n); setHot(null); }} className="focus-ring hl-pick rounded text-left font-serif text-ink-2 hover:text-ink">{x.question}</button></li>)}</ul></div>}
    </section>);
}
