"use client";
/** A second look at one note instead of another whole review: does the rewritten passage work now, and how could the student's own answer go into it?
 *  Both ask the AI (routers/revising.py), so nothing is sent before a button is pressed. */
import { AnimatePresence, motion } from "framer-motion";
import { Check as Tick, Copy, PenLine, Wand2 } from "lucide-react";
import * as React from "react";
import { useAi } from "@/components/ai";
import { Pen } from "@/components/since";
import { Button, Textarea } from "@/components/ui";
import { api, cn, countWords } from "@/lib/api";

export type Looked = { verdict: "solved" | "better" | "not_yet"; why: string; words: string; next: string; passage: string };
export type Told = { answer: string; versions: string[]; suggestion: number | null };
type At = { start: number; end: number };

const SAID = { solved: { text: "Yes, this works now.", tone: "text-sage", line: "#5fe8b5" }, better: { text: "Better, but not there yet.", tone: "text-hi", line: "#ffe14d" },
  not_yet: { text: "Not yet.", tone: "text-margin", line: "#ff6fae" } };

let pressed = false;
/** Who gets the draft when the button is pressed, until someone has pressed one. Nothing on an installation whose AI runs at home. */
function Sent({ button }: { button: string }) {
  const ai = useAi();
  return ai?.hosted && !pressed ? <p className="mt-2 text-xs leading-relaxed text-ink-3">“{button}” sends your draft to {ai.by}, like a review.</p> : null;
}

/** The button that was pressed is gone when the answer comes. With this, people who use a keyboard or a screen reader stay where they were, and hear the answer. */
function useStay(busy: boolean) {
  const box = React.useRef<HTMLDivElement>(null), was = React.useRef(false);
  React.useEffect(() => { if (was.current && !busy && document.activeElement === document.body) box.current?.focus({ preventScroll: true }); was.current = busy; }, [busy]);
  return { ref: box, tabIndex: -1, "aria-live": "polite" as const };
}

/** The passage while it is read: a highlighter goes over it, line by line. */
function Reading({ text, label }: { text: string; label: string }) {
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-3">
      <p className="text-[13px] text-ink-3">{label}</p>
      <p className="mt-1.5 font-serif text-[15px] leading-[1.75] text-ink-2"><span className="reading">{text}</span></p>
    </motion.div>);
}

function Sign({ v }: { v: Looked["verdict"] }) {
  return ( // drawn by hand: a tick, a wave, or a cross
    <svg viewBox="0 0 24 24" className="mt-0.5 h-6 w-6 shrink-0" aria-hidden fill="none" stroke={SAID[v].line} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
      {(v === "solved" ? ["M4 13.5 9.5 19 20 5"] : v === "better" ? ["M3 14c3-6 5.5-6 8 -1.5s5.500 4 10 -3"] : ["M6 6 18 18", "M18 6 6 18"]).map((d, i) => (
        <motion.path key={d} d={d} initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.45, delay: 0.1 + i * 0.35, ease: "easeInOut" }} />))}
    </svg>);
}

/** For a passage that was changed since the review. `ready`: whatever has to happen first, such as saving the draft; false stops it. */
export function CheckPassage({ rid, at, past, passage, ready, onLooked, onShow }: { rid: number; at: At; past?: Looked | null; passage?: string; ready?: () => Promise<boolean>; onLooked?: (l: Looked) => void; onShow?: (text: string) => void }) {
  const [got, setGot] = React.useState<Looked | null>(past || null);
  const [busy, setBusy] = React.useState(false);
  const [why, setWhy] = React.useState("");
  const old = !!got && passage !== undefined && passage !== got.passage, stay = useStay(busy);
  const ask = async () => {
    setBusy(true); setWhy("");
    try {
      if (ready && !(await ready())) throw new Error("Your last changes aren't saved yet. Please try again in a moment.");
      pressed = true;
      const l = await api<Looked>(`/reviews/${rid}/check`, { method: "POST", json: { start: at.start, end: at.end } });
      setGot(l); onLooked?.(l);
    } catch (e: any) { setWhy(e.message); } finally { setBusy(false); }
  };
  return (
    <div {...stay} className={cn("outline-none", !busy && "mt-3")}>{busy ? <Reading text={passage || "Your new version of this passage"} label="Reading your new version next to the note…" /> : <>
      <AnimatePresence mode="wait">{got && (
        <motion.div key={got.why} initial={{ opacity: 0, y: 8 }} animate={{ opacity: old ? 0.6 : 1, y: 0 }} exit={{ opacity: 0 }} className="flex gap-3" data-testid="second-look">
          <Sign v={got.verdict} />
          <div className="min-w-0 text-[14.5px] leading-relaxed">
            <p className={cn("font-semibold", SAID[got.verdict].tone)}>{SAID[got.verdict].text}{old && <span className="ml-2 font-normal text-ink-3">You’ve changed it again since.</span>}</p>
            <p className="mt-0.5 text-ink">{got.why}</p>
            {got.next && <p className="mt-1.5 text-ink-2"><span className="font-semibold text-ink-3">Next: </span>{got.next}</p>}
            {onShow && !old && <button onClick={() => onShow(got.passage)} className="focus-ring mt-1.5 rounded text-[13px] font-semibold text-hi hover:underline">Show in essay</button>}
          </div>
        </motion.div>)}</AnimatePresence>
      {why && <p role="alert" className="mb-2 text-[13.5px] leading-relaxed text-margin">{why}</p>}
      {(!got || old) && <>
        <Button size="sm" variant="outline" className={cn(got && "mt-3")} onClick={ask}><PenLine size={13} /> {got ? "Check it again" : "Does it work now?"}</Button>
        {!got && <Sent button="Does it work now?" />}</>}</>}
    </div>);
}

/** How a version differs from the passage, in a few words. */
function kindOf(quote: string, v: string) {
  const plain = (t: string) => t.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim(), more = countWords(v) - countWords(quote);
  return `${plain(v).includes(plain(quote)) ? "Keeps your sentence and adds to it" : "Your answer in place of the old words"}, ${more ? `${Math.abs(more)} ${Math.abs(more) === 1 ? "word" : "words"} ${more > 0 ? "longer" : "shorter"}` : "the same length"}`;
}

/** A field for the detail only the student knows, and MARGIN's way of putting it into the sentence. `applied`: the version that is in the essay already.
 *  `onUse` gets the essay as it is afterwards. */
export function AnswerQuestion({ rid, at, quote, past, applied, ready, onUse }: { rid: number; at: At; quote: string; past?: Told | null; applied?: string | null; ready?: () => Promise<boolean>; onUse: (essay: { content_html: string; mark: string }, version: string) => void }) {
  const [got, setGot] = React.useState<Told | null>(past || null);
  const [open, setOpen] = React.useState(!!got);
  const [text, setText] = React.useState(got?.answer || "");
  const [busy, setBusy] = React.useState(false);
  const [why, setWhy] = React.useState("");
  const [used, setUsed] = React.useState<string | null>(applied || null);
  const [copied, setCopied] = React.useState(""), stay = useStay(busy);
  const attempt = async (what: () => Promise<void>) => { setBusy(true); setWhy(""); try { if (ready && !(await ready())) throw new Error("Your last changes aren't saved yet. Please try again in a moment."); await what(); } catch (e: any) { setWhy(e.message); } finally { setBusy(false); } };
  const ask = () => attempt(async () => { pressed = true; setGot(await api<Told>(`/reviews/${rid}/answer`, { method: "POST", json: { start: at.start, end: at.end, answer: text } })); });
  const use = (v: string) => attempt(async () => { const r = await api<any>(`/suggestions/${got!.suggestion}`, { method: "POST", json: { action: "edit", text: v } }); setUsed(v); onUse(r.essay, v); });
  if (!open) return <Button size="sm" variant="outline" className="mt-3 print:hidden" onClick={() => setOpen(true)}><PenLine size={13} /> Answer it</Button>;
  return (
    <motion.div {...stay} initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} className="mt-3 outline-none print:hidden">
      <Textarea rows={3} maxLength={1500} autoFocus={!got} aria-label="Your answer" value={text} onChange={(e) => setText(e.target.value)} placeholder="What really happened, in a sentence or two. Don’t polish it." disabled={busy} />
      {busy ? <Reading text={quote} label="Fitting your answer into this passage…" /> : !used && (!got || text.trim() !== got.answer) && <>
        <Button size="sm" className="mt-2" disabled={countWords(text) < 3} onClick={ask}><Wand2 size={13} /> Fit it in</Button><Sent button="Fit it in" /></>}
      {why && <p role="alert" className="mt-2 text-[13.5px] leading-relaxed text-margin">{why}</p>}
      {got && !busy && text.trim() === got.answer && (got.versions.length ? (
        <ul className="mt-4 space-y-4" data-testid="versions">{got.versions.map((v, i) => (
          <motion.li key={v} initial={{ opacity: 0, y: 12 }} animate={{ opacity: used && used !== v ? 0.45 : 1, y: 0 }} transition={{ delay: i * 0.15 }}>
            <Pen a={quote} b={v} delay={0.2 + i * 0.4} className="font-serif text-[15px] leading-[1.75] text-ink-2" />
            <p className="mt-1 text-[13px] text-ink-3">{kindOf(quote, v)}</p>
            {used === v ? <p className="mt-2 flex items-center gap-1.5 text-[13.5px] font-semibold text-sage"><Tick size={14} /> In your essay now. The version before is in the history.</p> : !used && (
              <div className="mt-2 flex flex-wrap gap-2">
                <Button size="sm" onClick={() => use(v)}><Tick size={13} /> Use this</Button>
                <Button size="sm" variant="ghost" onClick={() => { navigator.clipboard?.writeText(v); setCopied(v); }}><Copy size={13} /> {copied === v ? "Copied" : "Copy"}</Button>
              </div>)}
          </motion.li>))}</ul>)
        : <p className="mt-3 text-[14px] leading-relaxed text-ink-2">Every version MARGIN tried added something you didn’t say, so none is shown. Your own words are the best start: put your answer where the passage is now, then cut what the reader can do without.</p>)}
    </motion.div>);
}
