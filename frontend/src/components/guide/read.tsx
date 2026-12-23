"use client";
/** All parts as one essay: read it, hear it, and make it a draft. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, FileText, Pencil, Square, Volume2 } from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";
import Link from "@/components/link";
import { api, cn, countWords } from "@/lib/api";
import { drop } from "@/lib/water";
import { checks } from "@/lib/whole";
import { Button, ErrorNote, Field, Input } from "../ui";
import { type Kept, room, shapeOf, textOf } from "./keep";
import { Said } from "./paper";

/** Reading aloud with a voice of this device. Voices that live on a server would send the text there, so they aren't used. */
function useVoice() {
  const [voice, setVoice] = React.useState<SpeechSynthesisVoice | null>(null), [at, setAt] = React.useState<number | null>(null), run = React.useRef(0);
  React.useEffect(() => {
    const s = window.speechSynthesis; if (!s) return;
    const look = () => { const own = s.getVoices().filter((v) => v.localService && /^en/i.test(v.lang)); setVoice(own.find((v) => v.lang.toLowerCase() === navigator.language.toLowerCase()) ?? own.find((v) => v.default) ?? own[0] ?? null); };
    look(); s.addEventListener?.("voiceschanged", look);
    return () => { s.removeEventListener?.("voiceschanged", look); run.current++; s.cancel(); };
  }, []);
  const stop = () => { run.current++; window.speechSynthesis.cancel(); setAt(null); };
  const read = (paras: string[]) => {
    stop(); const mine = run.current;
    const say = (i: number) => {
      if (run.current !== mine) return;
      if (i >= paras.length) return setAt(null);
      const u = new SpeechSynthesisUtterance(paras[i]); u.voice = voice; u.lang = voice!.lang; u.rate = 0.95; u.onend = () => say(i + 1); u.onerror = () => run.current === mine && setAt(null);
      setAt(i); window.speechSynthesis.speak(u);
    };
    say(0);
  };
  return { can: !!voice, at, read, stop };
}

const COMMON_APP = "https://www.commonapp.org/apply/essay-prompts";

export function ReadStep({ k, edit }: { k: Kept; edit: (part?: number) => void }) {
  const g = k.guide!, s = shapeOf(g)!, router = useRouter(), voice = useVoice(), limit = g.word_limit ?? g.plan.limit, main = g.kind === "personal_statement";
  const parts = s.parts.map((p) => ({ name: p.name, text: textOf(g, s, p), most: room(g, p) })), n = countWords(parts.map((p) => p.text).join("\n"));
  const paras = parts.flatMap((p, i) => p.text.split(/\n+/).map((t) => t.trim()).filter(Boolean).map((text) => ({ text, i }))), found = checks(parts, limit, g.institution);
  const [title, setTitle] = React.useState(g.data.title ?? ""), [busy, setBusy] = React.useState(false), [error, setError] = React.useState<string | null>(null);
  const make = async () => {
    setBusy(true); setError(null);
    try {
      if (!(await k.flush())) throw new Error("Your text isn’t saved yet. Please try again in a moment.");
      const { essay_id } = await api<{ essay_id: number }>(`/guides/${g.id}/draft`, { method: "POST", json: { title }, stay: true });
      drop(window.innerWidth / 2, window.innerHeight * 0.4, 2.6); router.push(`/essays/${essay_id}`, { transitionTypes: ["forward"] });
    } catch (e: any) { setError(e.message); setBusy(false); }
  };
  return (
    <section className="grid items-start gap-x-14 gap-y-10 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
      <div className="min-w-0">
        <Said className="font-display text-[2.1rem] font-bold leading-[1.1] tracking-[-.02em] md:text-5xl">Read it whole.</Said>
        <p className="mt-3 max-w-[56ch] text-lg leading-relaxed text-ink-2">Aloud, if nobody minds. Where you stumble, a reader stumbles too. Press a paragraph to change it.</p>
        {voice.can && <Button variant="outline" className="mt-5" onClick={() => (voice.at === null ? voice.read(paras.map((p) => p.text)) : voice.stop())}>{voice.at === null ? <><Volume2 size={22} /> Read it to me</> : <><Square size={19} /> Stop</>}</Button>}
        <article className="sheet mt-6 py-6 pl-[1.6rem] pr-3 md:py-10 md:pl-[3.6rem] md:pr-8">
          {paras.map((p, i) => (
            <motion.button key={`${p.i}-${i}`} type="button" onClick={() => edit(p.i)} initial={{ opacity: 0, y: 22 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i, 8) * 0.09, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
              className={cn("focus-ring group relative mb-4 block w-full rounded-md px-2 text-left text-[1.2rem] leading-[1.75] transition-colors last:mb-0 hover:bg-[#fff7c9] md:px-3", voice.at === i && "bg-[#ffef9e]")}>
              <span className="sr-only">Change: </span>{p.text} <Pencil size={17} aria-hidden className="ml-1 inline opacity-0 transition-opacity group-hover:opacity-60" /></motion.button>))}
        </article>
        <p className={cn("mt-4 text-lg tabular-nums", n > limit ? "font-semibold text-margin" : "text-ink-2")}><b className="text-2xl text-ink">{n}</b> of {limit} words</p>
      </div>
      <aside className="min-w-0 space-y-9 lg:sticky lg:top-28">
        <div className="pane rounded-3xl border border-rule/60 p-6">
          <h2 className="font-display text-2xl font-bold">{g.essay_id ? "Your draft exists" : "Make it a draft"}</h2>
          <p className="mt-2 text-lg leading-relaxed text-ink-2">{g.essay_id ? "It’s among your essays. What you change there stays there." : "It becomes an essay of yours. There you can go on writing, and ask for a review when you’re ready."}</p>
          {g.essay_id && <Button asChild size="lg" className="mt-5 w-full"><Link href={`/essays/${g.essay_id}`}><FileText size={23} /> Open the draft</Link></Button>}
          <Field label="Title, only for you" className="mt-5"><Input value={title} maxLength={200} onChange={(e) => { setTitle(e.target.value); k.put("title", undefined, e.target.value); }} placeholder={g.plan.name} /></Field>
          <Button size={g.essay_id ? "md" : "lg"} variant={g.essay_id ? "outline" : "primary"} className="mt-4 w-full" onClick={make} disabled={busy || n < 20}>{busy ? "One moment" : g.essay_id ? "Make another draft from this" : <>Make it a draft <ArrowRight size={23} /></>}</Button>
          <ErrorNote error={error} />
          <p className="mt-4 text-base leading-relaxed text-ink-3">Let it lie for a night before you ask for a review. You’ll see half of it yourself.</p>
        </div>
        <div>
          <h2 className="font-display text-2xl font-bold">{found.length ? "Look at these first" : "Nothing stands out"}</h2>
          {!found.length && <p className="mt-2 text-lg leading-relaxed text-ink-2">MARGIN checked the length, the first and the last sentence, and the words that say little.</p>}
          <ul className="mt-3"><AnimatePresence initial={false}>{found.map((c) => (
            <motion.li key={c.title} layout exit={{ opacity: 0, x: 30 }} className="border-t border-rule/60 py-4 first:border-t-0">
              <p className="text-lg font-semibold leading-snug">{c.title}</p>
              {c.words && <p className="mt-1.5 line-clamp-2 font-serif text-base leading-relaxed text-ink-2">{c.words}</p>}
              <p className="mt-1 text-base leading-relaxed text-ink-2">{c.text}</p>
              {(c.part ?? -1) >= 0 && <button type="button" onClick={() => edit(c.part)} className="focus-ring mt-1 min-h-10 rounded text-base font-semibold text-hi underline-offset-4 hover:underline">Go there</button>}</motion.li>))}</AnimatePresence></ul>
        </div>
        {main && <p className="text-base leading-relaxed text-ink-2">Writing it for the Common App? You choose its question at the end. Most stories fit one of the seven, and the last one leaves the subject to you. <a href={COMMON_APP} target="_blank" rel="noreferrer" className="font-semibold text-hi underline underline-offset-4">Read them there</a></p>}
      </aside>
    </section>);
}
