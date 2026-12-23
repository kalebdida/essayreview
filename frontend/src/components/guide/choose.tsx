"use client";
/** Two slips, one choice, until one is left. Then four short tests. */
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Loader2, RotateCcw, Waypoints } from "lucide-react";
import * as React from "react";
import { api, cn } from "@/lib/api";
import { dropFrom } from "@/lib/water";
import { Button } from "../ui";
import { answered, full, type Kept, type Thread } from "./keep";
import { lie, Said, Slip } from "./paper";

const mixed = (ids: string[], by: number) => ids.map((id, i) => [((i + 1) * 7919 + by * 104729) % 9973, id] as const).sort((a, b) => a[0] - b[0]).map((x) => x[1]);

function Big({ id, q, text, onClick, side }: { id: string; q: string; text: string; onClick: () => void; side: number }) {
  const at = React.useRef<HTMLButtonElement>(null);
  return (
    <motion.div layout initial={{ opacity: 0, y: -60, rotate: side * 7 }} animate={{ opacity: 1, y: 0, rotate: 0 }} exit={{ opacity: 0, y: 130, scale: 0.55, rotate: side * 12, transition: { duration: 0.42, ease: [0.5, 0, 0.9, 0.6] } }} transition={{ type: "spring", stiffness: 230, damping: 22 }} className="flex">
      <button ref={at} type="button" onClick={onClick} style={{ "--lie": `${lie(id)}deg` } as React.CSSProperties} className="slip focus-ring flex min-h-52 w-full flex-col px-7 pb-9 pt-6 text-left md:min-h-64">
        <span className="q block text-base font-medium leading-snug">{q}</span>
        <span className="mt-3 block overflow-hidden whitespace-pre-line text-xl leading-snug md:text-2xl" style={{ display: "-webkit-box", WebkitBoxOrient: "vertical", WebkitLineClamp: 8 }}>{text}</span>
      </button>
    </motion.div>);
}

export function Choose({ k, done }: { k: Kept; done: () => void }) {
  const g = k.guide!, texts = g.data.answers ?? {}, ask = (id: string) => g.plan.collect.find((q) => q.id === id)?.ask ?? "";
  const may = answered(g).filter((q) => q.lead).map((q) => q.id), topic = g.data.topic ?? {};
  const [run, setRun] = React.useState<{ at: string; left: string[]; rank: string[]; n: number } | null>(() => full(topic.text) || may.length < 2 ? null : begin());
  const [list, setList] = React.useState(false), box = React.useRef<HTMLDivElement>(null);
  function begin(n = 0) { const [a, ...left] = mixed(may, g.id + n); return { at: a, left, rank: [], n }; }
  const settle = (id: string, rank: string[]) => { k.put("topic", "text", texts[id]); k.put("topic", "from", [id]); k.put("topic", "rank", [id, ...rank]); k.put("topic", "seen", null); k.save(); setRun(null); setList(false); setTimeout(() => dropFrom(box.current, 1.8), 300); };
  React.useEffect(() => { if (!full(topic.text) && may.length === 1) settle(may[0], []); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const take = (win: string, lose: string) => {
    if (!run) return;
    setTimeout(() => dropFrom(box.current, 1.6), 260);
    const rank = [lose, ...run.rank], left = run.left.slice(1);
    if (left.length) setRun({ ...run, at: win, left, rank }); else settle(win, rank);
  };
  React.useEffect(() => { // a keyboard chooses with the arrows
    if (!run) return;
    const key = (e: KeyboardEvent) => { const [a, b] = [run.at, run.left[0]]; if (e.key === "ArrowLeft" || e.key === "1") take(a, b); else if (e.key === "ArrowRight" || e.key === "2") take(b, a); };
    window.addEventListener("keydown", key); return () => window.removeEventListener("keydown", key);
  });
  const big = "font-display text-[2.1rem] font-bold leading-[1.1] tracking-[-.02em] md:text-5xl";
  if (list) return (
    <section>
      <Said className={big}>Which one is it?</Said>
      <div className="mt-8 grid gap-x-8 gap-y-6 sm:grid-cols-2 lg:grid-cols-3">{may.map((id) => <Slip key={id} id={id} q={ask(id)} onClick={() => settle(id, topic.rank?.filter((x) => x !== id) ?? may.filter((x) => x !== id))} name="Write about" lines={5}>{texts[id]}</Slip>)}</div>
    </section>);
  if (run) return (
    <section>
      <Said className={cn(big, "mx-auto max-w-[24ch] text-center")}>Which one could you talk about for ten minutes?</Said>
      <p className="mx-auto mt-4 max-w-[46ch] text-center text-lg leading-relaxed text-ink-2">Don’t ask which sounds better. Take the one that makes you want to say more. The other sinks, but it isn’t lost.</p>
      <div ref={box} className="mx-auto mt-9 grid max-w-5xl items-stretch gap-x-10 gap-y-7 md:grid-cols-2">
        <AnimatePresence mode="popLayout" initial={false}>
          {[run.at, run.left[0]].map((id, i, both) => <Big key={`${run.n}-${id}`} id={id} q={ask(id)} text={texts[id] ?? ""} side={i ? 1 : -1} onClick={() => take(id, both[1 - i])} />)}
        </AnimatePresence></div>
      <div className="mt-9 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-base text-ink-2">
        <motion.span key={run.left.length} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>{run.left.length === 1 ? "This is the last pair." : `${run.left.length} pairs to go.`}</motion.span>
        <Button variant="ghost" onClick={() => setList(true)}>I know which one it is</Button></div>
    </section>);

  const tests = g.data.tests ?? {}, yes = g.plan.tests.filter((t) => tests[t.id] === "yes").length, all = g.plan.tests.every((t) => tests[t.id]);
  return (
    <section className="grid items-start gap-x-14 gap-y-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
      <div ref={box} className="lg:sticky lg:top-28">
        <Said className={big}>This one.</Said>
        <Slip key={topic.from?.join() || "t"} id={topic.from?.[0] ?? "topic"} q={topic.seen ? "What MARGIN saw in your answers" : ask(topic.from?.[0] ?? "")} lands float lines={12} className="mt-7 max-w-xl [&_span:last-child]:!text-xl">{topic.text ?? ""}</Slip>
        <div className="mt-7 flex flex-wrap gap-2">
          <Button variant="ghost" onClick={() => setList(true)}>Take another one</Button>
          {may.length > 2 && <Button variant="ghost" onClick={() => setRun(begin(1))}><RotateCcw size={20} /> Choose again</Button>}</div>
      </div>
      <div>
        <h2 className="font-display text-2xl font-bold md:text-3xl">Four quick tests</h2>
        <ul className="mt-5">{g.plan.tests.map((t) => (
          <li key={t.id} className="border-t border-rule/60 py-5 first:border-t-0">
            <p className="text-xl font-semibold leading-snug">{t.ask}</p>
            <div role="radiogroup" aria-label={t.ask} className="mt-3 flex gap-3">{(["yes", "no"] as const).map((v) => (
              <Button key={v} type="button" role="radio" aria-checked={tests[t.id] === v} variant={tests[t.id] === v ? "primary" : "outline"} onClick={(e) => { k.put("tests", t.id, v); dropFrom(e.currentTarget, 0.7); }}>{v === "yes" ? "Yes" : "Not yet"}</Button>))}</div>
            <AnimatePresence initial={false}>{tests[t.id] && <motion.p key={tests[t.id]} initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} className="overflow-hidden text-lg leading-relaxed text-ink-2"><span className="block pt-2">{tests[t.id] === "yes" ? t.yes : t.no}</span></motion.p>}</AnimatePresence>
          </li>))}</ul>
        <AnimatePresence>{all && <motion.p initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mb-5 border-t border-rule/60 pt-5 text-xl font-semibold leading-snug">
          {yes === 4 ? "It carries an essay." : yes >= 2 ? "Strong enough to go on. The next questions look for what is missing." : "It may be a good scene inside another story. Take another slip, or go on and see what the next questions find."}</motion.p>}</AnimatePresence>
        <Button size="lg" onClick={done}>Find out more about it <ArrowRight size={23} /></Button>
        <Threads k={k} pick={(t) => { k.put("topic", "text", t.question ? `${t.seen}\n${t.question}` : t.seen); k.put("topic", "from", t.from); k.put("topic", "seen", "yes"); k.save(); window.scrollTo({ top: 0, behavior: "smooth" }); }} ask={ask} />
      </div>
    </section>);
}

/** What connects answers that look different. The AI reads the answers only after the button is pressed. */
function Threads({ k, pick, ask }: { k: Kept; pick: (t: Thread) => void; ask: (id: string) => string }) {
  const g = k.guide!, found = g.data.threads, [busy, setBusy] = React.useState(false), [why, setWhy] = React.useState("");
  if (answered(g).filter((q) => !q.fact).length < 4) return null;
  const go = async () => {
    if (g.ai.paused) return setWhy(g.ai.paused);
    setBusy(true); setWhy("");
    try { if (await k.flush()) k.got("threads", undefined, (await api<{ threads: Thread[] }>(`/guides/${g.id}/threads`, { method: "POST", stay: true })).threads); }
    catch (e: any) { setWhy(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="mt-12 border-t border-rule/60 pt-7">
      <h2 className="font-display text-2xl font-bold">Is there something that connects them?</h2>
      <p className="mt-2 max-w-[56ch] text-lg leading-relaxed text-ink-2">MARGIN can read your slips and look for something you do in more than one of them. That is often better than any single one.</p>
      <Button variant="outline" className="mt-5" onClick={go} disabled={busy}>{busy ? <><Loader2 size={21} className="animate-spin" /> Reading your slips</> : <><Waypoints size={22} /> {found ? "Look again" : "Look for a thread"}</>}</Button>
      {why && <p role="alert" className="mt-3 text-base text-ink-2">{why}</p>}
      {found && !busy && (found.length === 0 ? <p className="mt-4 text-lg text-ink-2">Nothing that holds up. That happens: your answers are simply about different things.</p> : (
        <ul className="stagger mt-6 space-y-4">{found.map((t) => (
          <li key={t.seen}><button type="button" onClick={() => pick(t)} className="lift pane focus-ring block w-full rounded-2xl border border-rule/60 p-5 text-left">
            <span className="block font-display text-xl font-bold leading-snug">{t.seen}</span>
            {t.question && <span className="mt-2 block text-lg leading-snug text-ink-2">{t.question}</span>}
            <span className="mt-3 block text-sm text-ink-3">From your answers to: {t.from.map(ask).join(" ")}</span></button></li>))}</ul>))}
    </div>);
}
