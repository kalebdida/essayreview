"use client";
/** The lesson's own writing: what to write, the way there, the sheet, and what a reader makes of it. */
import { motion } from "framer-motion";
import { Check, Copy, FilePlus2, PenLine } from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";
import { api, cn, countWords } from "@/lib/api";
import { drop, dropFrom } from "@/lib/water";
import { useAuth } from "../auth";
import { Hint } from "../guide/asking";
import type { Looked } from "../guide/keep";
import { Paper } from "../guide/paper";
import { Reader } from "../guide/reader";
import { Begin, Burning, Clock, useSprint } from "../guide/sprint";
import { findIn } from "../guide/write";
import { notice } from "../notice";
import { Saver, useSaver } from "../saver";
import { Button } from "../ui";
import { Bring } from "./bring";
import type { Lesson } from "./types";

class Written extends Saver {
  text: string | null = null;
  private changed = false;
  constructor(readonly slug: string) { super("lesson"); }
  get open() { return this.changed; }
  /** What came from the server, unless something newer stands here. */
  took(text: string) { if (!this.changed) { this.text = text; this.say(); } }
  write = (text: string) => { this.text = text; this.changed = true; this.say(); this.later(900); };
  protected async send() {
    const text = this.text ?? "";
    await api(`/academy/${this.slug}/practice`, { method: "PATCH", json: { text }, stay: true, keepalive: text.length < 15000 });
    if (this.text === text) this.changed = false; // unless it was changed again meanwhile
  }
  protected refused() { this.changed = false; }
}

/** The way there, to tick off. */
function Steps({ steps }: { steps: string[] }) {
  const [done, setDone] = React.useState<number[]>([]);
  return (
    <ol className="space-y-1">{steps.map((s, i) => { const on = done.includes(i); return (
      <li key={i}><button type="button" aria-pressed={on} onClick={() => setDone(on ? done.filter((n) => n !== i) : [...done, i])} className="focus-ring group -mx-3 flex w-[calc(100%+1.5rem)] gap-4 rounded-xl px-3 py-2.5 text-left transition-colors hover:bg-paper-2/70">
        <span className={cn("w-5 shrink-0 pt-px font-display text-xl font-bold tabular-nums transition-colors", on ? "text-sage" : "text-hi")}>{on ? <motion.span initial={{ scale: 0, rotate: -30 }} animate={{ scale: 1, rotate: 0 }} transition={{ type: "spring", stiffness: 500, damping: 18 }} className="block"><Check size={23} strokeWidth={3} /></motion.span> : i + 1}</span>
        <span className={cn("text-lg leading-relaxed transition-colors", on ? "text-ink-3" : "text-ink")}>{s}</span></button></li>); })}</ol>);
}

/** What has to be true before it is good. Only the student can say so. */
function Honest({ all }: { all: string[] }) {
  const [yes, setYes] = React.useState<number[]>([]), over = yes.length === all.length;
  return (
    <div>
      <h3 className="font-display text-2xl font-bold">Is it true yet?</h3>
      <div className="mt-3 space-y-1">{all.map((s, i) => { const on = yes.includes(i); return (
        <button key={i} type="button" aria-pressed={on} onClick={(e) => { const now = on ? yes.filter((n) => n !== i) : [...yes, i]; setYes(now); if (now.length === all.length) dropFrom(e.currentTarget, 2); }}
          className="focus-ring block min-h-11 w-full rounded-lg py-2 text-left text-lg leading-relaxed"><span className="pick [--pen:var(--color-sage)]">{s}</span></button>); })}</div>
      <p aria-live="polite" className="mt-2 min-h-8 text-lg text-ink-2">{over ? "Then it does what this lesson is about. Put it into an essay, or keep it here." : yes.length > 0 ? "And the others? Change the text until you can say yes." : ""}</p>
    </div>);
}

export function Practice({ m }: { m: Lesson }) {
  const p = m.practice, { user } = useAuth(), router = useRouter(), k = useSaver(`lesson/${user?.id}/${m.slug}`, () => new Written(m.slug), (s) => s.text), sheet = React.useRef<HTMLTextAreaElement>(null);
  const [coached, setCoached] = React.useState<Looked | null>(m.mine.coached), [busy, setBusy] = React.useState(false);
  React.useEffect(() => { k.took(m.mine.text); }, [k, m]);
  const text = k.text ?? "", words = countWords(text), sprint = useSprint(words, p.minutes ?? 10), start = (p.start ?? "").replace(/\s*…$/, "");
  const put = (t: string) => { k.write(text.trim() ? `${text.trimEnd()}\n\n${t}` : t); dropFrom(sheet.current, 1); requestAnimationFrame(() => { const b = sheet.current; b?.focus({ preventScroll: true }); b?.setSelectionRange(b.value.length, b.value.length); }); };
  const essay = async () => {
    setBusy(true);
    try {
      const html = text.trim().split(/\n+/).map((t) => `<p>${t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")}</p>`).join("");
      const e = await api<{ id: number }>("/essays", { method: "POST", json: { title: p.title || m.title, category: "other", content_html: html }, stay: true });
      drop(window.innerWidth / 2, window.innerHeight * 0.4, 2.6); router.push(`/essays/${e.id}`, { transitionTypes: ["forward"] });
    } catch (e) { setBusy(false); throw e; }
  };
  const copy = async () => { try { await navigator.clipboard.writeText(text); notice("action", { text: "Copied.", good: true }); } catch { sheet.current?.select(); notice("action", { text: "This browser doesn’t let MARGIN copy. The text is selected, so you can do it yourself." }); } };
  return (
    <div>
      <p className="max-w-[42ch] font-serif text-[1.5rem] leading-[1.45] md:text-[1.95rem]">{p.ask}</p>
      <div className="mt-8 grid items-start gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <div className="min-w-0 lg:order-2 lg:sticky lg:top-40"><Steps steps={p.steps ?? []} /></div>
        <div className="min-w-0">
          <Paper ref={sheet} label={p.title || "Your text"} lines={9} className="overflow-hidden" value={text} onChange={k.write} placeholder={p.start || "Write it here."}><Burning s={sprint} /></Paper>
          <div className="mt-3 flex min-h-9 flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
            <p className="text-base tabular-nums text-ink-2"><b className="text-xl text-ink">{words}</b> {words === 1 ? "word" : "words"}<span className="ml-3 text-ink-3" aria-live="polite">{k.failed ? <span className="font-semibold text-margin">Not saved yet</span> : k.open ? "Saving" : words > 0 ? "Saved, only for you" : ""}</span></p>
            <Clock s={sprint} />
          </div>
          {sprint.left === null && <Hint text={text} className="mt-2" />}
          <div className="-ml-4 mt-1 flex flex-wrap items-center gap-x-1 gap-y-2">
            {!text.trim() && start.length > 2 && <Button type="button" variant="ghost" onClick={() => put(`${start} `)}><PenLine size={21} /> Begin with these words</Button>}
            <Begin s={sprint} onStart={() => sheet.current?.focus()} />
            {sprint.left === null && <Bring onText={put} />}
          </div>
          <div className="mt-6"><Reader text={text} got={coached} paused={m.ai.paused} onPlace={(w) => findIn(sheet.current, w)} ask={async () => { if (await k.flush()) setCoached(await api(`/academy/${m.slug}/look`, { method: "POST", stay: true })); }} /></div>
        </div>
      </div>
      {!!p.look?.length && words > 0 && <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mt-12 grid gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <Honest key={p.look.join()} all={p.look} />
        <div className="flex flex-wrap content-start items-start gap-3 lg:flex-col"><Button type="button" size="lg" variant="outline" onClick={essay} disabled={busy || words < 5}><FilePlus2 size={23} /> {busy ? "One moment" : "Start an essay with it"}</Button><Button type="button" variant="ghost" onClick={copy}><Copy size={21} /> Copy the text</Button></div></motion.div>}
    </div>);
}
