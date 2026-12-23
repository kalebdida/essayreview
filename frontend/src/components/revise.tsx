"use client";
/** What only the student can do about the last review, as a list to work through beside the essay: the main issues, and the questions. The passages are watched
 *  while the student writes: one that is changed is crossed off, and MARGIN can be asked about just that one. */
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";
import { Extension, type Editor } from "@tiptap/react";
import { AnimatePresence, motion } from "framer-motion";
import { CornerUpLeft, Undo2 } from "lucide-react";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { useCard } from "@/components/hand";
import { AnimatedNumber, FillBar } from "@/components/motion";
import { AnswerQuestion, CheckPassage } from "@/components/second-look";
import type { Past } from "@/components/since";
import { api, cn } from "@/lib/api";

/** Where a passage stands in the editor, whatever quotation marks and line breaks it has. */
/** Where a passage stands in the editor. With `turn` it is a single word, and the place is the first, second, third … where it stands on its own. */
export function findRange(editor: Editor, needle: string, turn?: number): { from: number; to: number } | null {
  let text = ""; const map: number[] = [];
  editor.state.doc.descendants((node, pos) => {
    if (node.isText) { for (let i = 0; i < node.text!.length; i++) { text += node.text![i]; map.push(pos + i); } }
    else if (node.isBlock && text.length) { text += "\n"; map.push(-1); }
  });
  const norm = (s: string) => s.replace(/[’‘]/g, "'").replace(/[“”]/g, '"');
  let i = norm(text).indexOf(norm(needle)), length = needle.length;
  if (turn !== undefined) {
    const all = [...norm(text).matchAll(new RegExp(`(?<![\\w'])${norm(needle).replace(/[^\w\s']/g, "\\$&")}(?![\\w'])`, "gi"))];
    if (all.length) i = all[turn % all.length].index;
  }
  if (i < 0) { const one = norm(needle).replace(/\s+/g, " "); i = norm(text).replace(/\s/g, " ").indexOf(one); length = one.length; } // more than one paragraph
  if (i < 0) return null;
  const from = map[i]; let endIdx = i + length - 1; while (endIdx > i && map[endIdx] === -1) endIdx--;
  return from >= 0 ? { from, to: map[endIdx] + 1 } : null;
}

/** The paragraphs from one place to another, or all of them. */
function paragraphs(editor: Editor, from = 0, to = editor.state.doc.content.size) {
  const out: string[] = [];
  editor.state.doc.nodesBetween(from, to, (node) => { if (node.isTextblock) out.push(node.textContent); return !node.isTextblock; });
  return out;
}

type Mark = { from: number; to: number; id: string; line: boolean };
const OPEN = new PluginKey<DecorationSet>("open-notes");
const itemId = (n: Past) => `todo-${n.kind}-${n.start}`;

/** Underlines the passages that are still open. It is drawn over the text and never becomes part of the essay. */
export const OpenNotes = Extension.create({
  name: "openNotes",
  addProseMirrorPlugins: () => [new Plugin<DecorationSet>({
    key: OPEN,
    state: {
      init: () => DecorationSet.empty,
      apply: (tr, now) => {
        const marks: Mark[] | undefined = tr.getMeta(OPEN);
        return marks ? DecorationSet.create(tr.doc, marks.map((m) => Decoration.inline(m.from, m.to, { class: m.line ? "open-note open-line" : "open-note", "data-note": m.id }))) : now.map(tr.mapping, tr.doc);
      },
    },
    props: {
      decorations: (state) => OPEN.getState(state),
      handleClick: (_view, _pos, e) => { const id = (e.target as HTMLElement).closest?.("[data-note]")?.getAttribute("data-note"); if (id) window.dispatchEvent(new CustomEvent("open-note", { detail: id })); return false; },
    },
  })],
});

type Take = (essay: { content_html: string; mark: string }, version: string) => void;

export function Revise({ essayId, editor, saved, locate, ready, onEssay, onSuggestions }: { essayId: string; editor: Editor | null; saved: boolean; locate: (text: string) => boolean; ready: () => Promise<boolean>;
  onEssay: Take; onSuggestions: () => void }) {
  const { data: d, setData, reload } = useFetch<any>(`/essays/${essayId}/since`);
  const all: Past[] = React.useMemo(() => d?.notes || [], [d]);
  const notes = React.useMemo(() => all.filter((n) => n.kind === "issue" || (n.kind === "line" && n.question)), [all]);
  // What the editor shows: passages that aren't there any more, and whether what the server said about them is out of date.
  const [seen, setSeen] = React.useState<{ gone: Set<number>; old: boolean; text: string[] } | null>(null), gone = seen?.gone;
  const known = React.useRef<string[] | null>(null), asked = React.useRef(""); // the paragraphs as the server knows them, and the last text it was asked about
  React.useEffect(() => {
    if (!editor || !notes.length) return;
    let t: any;
    const look = () => {
      const at = notes.map((n) => findRange(editor, n.quote));
      const text = paragraphs(editor), before = (known.current ??= text);
      const touched = (words: string) => { const r = findRange(editor, words); return !r || paragraphs(editor, r.from, r.to).some((x) => !before.includes(x)); }; // a sentence may have been added next to it
      const old = notes.some((n, i) => (n.state === "same") !== !!at[i] || (n.state === "changed" && !!n.now?.text && touched(n.now.text)));
      setSeen({ gone: new Set(notes.filter((_, i) => !at[i]).map((n) => n.start)), old, text });
      const marks: Mark[] = notes.flatMap((n, i) => (at[i] && !n.dismissed ? [{ ...at[i]!, id: itemId(n), line: n.kind === "line" }] : []));
      editor.view.dispatch(editor.state.tr.setMeta(OPEN, marks));
    };
    const later = ({ transaction }: any) => { if (transaction.docChanged) { clearTimeout(t); t = setTimeout(look, 400); } };
    look(); editor.on("transaction", later);
    return () => { clearTimeout(t); editor.off("transaction", later); if (!editor.isDestroyed) editor.view.dispatch(editor.state.tr.setMeta(OPEN, [])); };
  }, [editor, notes]);
  // A click on an underlined passage leads to its note.
  const [hit, setHit] = React.useState<string | null>(null);
  React.useEffect(() => {
    const go = (e: Event) => {
      const id = (e as CustomEvent).detail, li = document.getElementById(id), box = li?.closest("aside");
      if (li && box && box.scrollHeight > box.clientHeight) box.scrollBy({ top: li.getBoundingClientRect().top - box.getBoundingClientRect().top - box.clientHeight / 3, behavior: "smooth" }); // the essay itself stays where it is
      setHit(null); setTimeout(() => setHit(id), 0);
    };
    window.addEventListener("open-note", go); return () => window.removeEventListener("open-note", go);
  }, []);
  // What stands there now is worked out by the server, once the change is saved. It is asked once about each text.
  React.useEffect(() => {
    const text = seen?.text.join("\n") || "";
    if (saved && seen?.old && text !== asked.current) { asked.current = text; known.current = seen.text; reload(); }
  }, [saved, seen, reload]);
  if (!notes.length) return null;
  const same = (n: Past) => (gone ? !gone.has(n.start) : n.state === "same"), done = (n: Past) => !same(n) || n.dismissed;
  const count = notes.filter(done).length, lines = all.filter((n) => n.kind === "line" && !n.question && n.state === "same" && !n.dismissed).length;
  const leave = async (n: Past, left: boolean) => {
    await api(`/reviews/${d.review.id}/leave`, { method: "POST", json: { start: n.start, end: n.end, left } });
    setData((x: any) => ({ ...x, notes: x.notes.map((y: Past) => (y.start === n.start && y.end === n.end ? { ...y, dismissed: left } : y)) }));
  };
  return (
    <motion.section initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} aria-label="From your last review" data-testid="revise" className="rounded-2xl border border-rule/70 bg-card/80 p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="font-display text-lg font-bold tracking-[-.01em]">From your last review</h2>
        <p className="shrink-0 text-base text-ink-3"><span className="font-semibold text-ink"><AnimatedNumber value={count} /></span> of {notes.length} done</p>
      </div>
      <FillBar value={count} max={notes.length} color="bg-sage" className="mt-2.5 h-1.5" />
      <ul className="mt-2">{notes.map((n) => <Item key={n.kind + n.start} n={n} hit={hit === itemId(n)} rid={d.review.id} same={same(n)} fresh={same(n) === (n.state === "same")} locate={locate} ready={ready} onEssay={onEssay} onLeave={(left) => leave(n, left)} />)}</ul>
      <AnimatePresence>{count === notes.length && (
        <motion.p initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} className="border-t border-rule/70 pt-3 text-base leading-relaxed text-ink"><span className="font-semibold text-sage">You’ve been through all of them.</span> Read the essay aloud once, then run a new review to see how it reads as a whole.</motion.p>)}</AnimatePresence>
      {lines > 0 && <button onClick={onSuggestions} className="focus-ring mt-2 min-h-11 rounded text-left text-base font-semibold text-hi hover:underline">{lines === 1 ? "1 note on a single sentence" : `${lines} notes on single sentences`} under Suggestions</button>}
    </motion.section>);
}

function Item({ n, hit, rid, same, fresh, locate, ready, onEssay, onLeave }: { n: Past; hit: boolean; rid: number; same: boolean; fresh: boolean; locate: (t: string) => boolean; ready: () => Promise<boolean>; onEssay: Take; onLeave: (left: boolean) => void }) {
  const [open, setOpen] = React.useState(false), { card, held, show: bring } = useCard(itemId(n));
  const now = !same && fresh ? n.now?.text : "", cut = !same && fresh && n.state === "cut";
  const show = () => { setOpen(true); bring(same ? n.quote : now); };
  React.useEffect(() => { if (held) setOpen(true); }, [held]);
  React.useEffect(() => { // its passage was tapped in the text
    if (hit) bringNow.current();
  }, [hit]);
  const bringNow = React.useRef(show); bringNow.current = () => { if (window.innerWidth < 1024) show(); };
  return (
    <li id={itemId(n)} {...card} className={cn("-mx-2 border-t border-rule/70 px-2 py-3.5 first:border-t-0", hit && "note-hit rounded-xl")}>
      <button data-show onClick={show} aria-expanded={open} className={cn("focus-ring group block w-full rounded-lg text-left transition-opacity", n.dismissed && "opacity-55")}>
        <span className={cn("block text-base leading-relaxed", same && !n.dismissed ? "text-ink" : "text-ink-2")}>{n.step || n.text}</span>
        <span className="mt-1.5 block font-serif text-base leading-[1.7] text-ink-3 transition group-hover:text-ink-2">
          {n.paragraph && <span className={cn("mr-2 font-sans text-sm font-bold", n.kind === "line" ? "text-ochre" : "text-margin")}>P{n.paragraph}</span>}
          <span key={String(same)} className={same ? undefined : "pen-out"}>{n.quote.length > 130 && !open ? n.quote.slice(0, 120).replace(/\s\S*$/, "") + "…" : n.quote}</span></span>
      </button>
      <AnimatePresence initial={false}>{open && n.step && <motion.p initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} className="overflow-hidden text-base leading-relaxed text-ink-2"><span className="mt-2 block"><span className="font-semibold text-ink-3">Why: </span>{n.text}</span></motion.p>}</AnimatePresence>
      {n.dismissed ? (
        <p className="mt-2 flex items-center gap-3 text-base text-ink-3">You’re leaving this as it is. <button onClick={() => onLeave(false)} className="focus-ring flex items-center gap-1 rounded font-semibold text-hi hover:underline"><Undo2 size={16} /> Undo</button></p>
      ) : same ? (<>
        {n.question && <><p className="mt-2.5 text-base leading-relaxed text-sky">{n.question}</p>
          <AnswerQuestion rid={rid} at={n} quote={n.quote} past={n.looked?.answer} ready={ready} onUse={onEssay} /></>}
        {open && <button onClick={() => onLeave(true)} className="focus-ring mt-3 flex items-center gap-1 rounded text-base text-ink-3 transition hover:text-ink"><CornerUpLeft size={16} /> Leave it as it is</button>}
      </>) : cut ? <p className="mt-2 text-base leading-relaxed text-sage">Cut. Read the sentences around the gap together once.</p>
        : fresh && !now ? <p className="mt-2 text-base leading-relaxed text-sage">You’ve rewritten this whole part. A new review can tell you how it reads.</p>
          : <CheckPassage key={n.start} rid={rid} at={n} past={n.looked?.check} passage={now || undefined} ready={ready} onShow={locate} />}
    </li>);
}
