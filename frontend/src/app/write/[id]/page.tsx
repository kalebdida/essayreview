"use client";
import { AnimatePresence, LayoutGroup, motion } from "framer-motion";
import { useParams } from "next/navigation";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { Asking } from "@/components/guide/asking";
import { Choose } from "@/components/guide/choose";
import { type Guide, shut, type Step, useKept } from "@/components/guide/keep";
import { ReadStep } from "@/components/guide/read";
import { ShapeStep } from "@/components/guide/shape";
import { TaskForm } from "@/components/guide/task";
import { WriteStep } from "@/components/guide/write";
import { notice } from "@/components/notice";
import { AppShell } from "@/components/shell";
import { NotHere } from "@/components/struck-out";
import { Spinner, useTab } from "@/components/ui";
import { cn } from "@/lib/api";
import { drop } from "@/lib/water";

const NAMES: Record<Step, string> = { task: "Task", collect: "Collect", choose: "Choose", dig: "Dig", shape: "Shape", write: "Write", read: "Read" };

export default function Page() {
  const { id } = useParams<{ id: string }>(), k = useKept(id), { data, error } = useFetch<Guide>(`/guides/${id}`), g = k.guide;
  const [step, setStep] = React.useState<Step | null>(null), [part, setPart] = React.useState<number | undefined>(), steps = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => { if (data) k.took(data); }, [data, k]);
  React.useEffect(() => { if (g && !step) setStep(shut(g, g.step) ? "collect" : g.step); }, [g, step]);
  React.useEffect(() => { steps.current?.querySelector("[aria-current]")?.scrollIntoView({ inline: "center", block: "nearest" }); }, [step]);
  useTab(g ? g.plan.name : undefined);
  if (error && !g) return <NotHere error={error} to="/write">Start another one</NotHere>;
  if (!g || !step) return <AppShell><Spinner /></AppShell>;
  const go = (to: Step, at?: number) => {
    const why = shut(k.guide!, to);
    if (why) return notice("action", { text: why });
    setPart(at); setStep(to); if (to !== "task") k.set({ step: to }); drop(window.innerWidth / 2, 60, 1.2);
  };
  const at = g.plan.steps.indexOf(step), question = g.prompt;
  return (
    <AppShell>
      <nav aria-label="Steps" ref={steps} className="-mx-4 mb-9 flex items-center gap-1 overflow-x-auto px-4 pb-1 md:mx-0 md:gap-2 md:px-0">
        {g.plan.steps.map((s, i) => { const closed = !!shut(g, s); return (
          <React.Fragment key={s}>
            {i > 0 && <span aria-hidden className={cn("h-[3px] w-3 shrink-0 rounded-full transition-colors duration-500 md:w-7", i <= at ? "bg-sage" : "bg-rule")} />}
            <button type="button" aria-current={s === step ? "step" : undefined} aria-disabled={closed || undefined} title={closed ? shut(g, s) : undefined} onClick={() => go(s)}
              className={cn("way focus-ring min-h-10 shrink-0 rounded-[.3rem] px-2.5 py-1 text-base font-bold md:px-3 md:text-lg", i < at && "done", s !== step && (closed ? "text-ink-3/70" : "text-ink-2 hover:text-ink"))}>{NAMES[s]}</button>
          </React.Fragment>); })}
        <span aria-live="polite" className="ml-auto hidden shrink-0 pl-6 text-sm text-ink-3 md:block">{k.failed ? <span className="font-semibold text-margin">Not saved yet</span> : k.open ? "Saving" : "Saved"}</span>
      </nav>
      {question && step !== "task" && <details className="group mb-8 max-w-3xl rounded-xl"><summary className="focus-ring cursor-pointer list-none rounded-lg text-lg leading-relaxed text-ink-2 marker:hidden"><span className="font-semibold text-ink">{g.institution || "The question"}: </span><span className="group-open:hidden">{question.length > 110 ? `${question.slice(0, 110).trimEnd()}…` : question}</span><span className="hidden whitespace-pre-line group-open:inline">{question}</span></summary></details>}
      <LayoutGroup id={`guide-${g.id}`}>
        <AnimatePresence mode="wait" initial={false} onExitComplete={() => window.scrollTo(0, 0)}>
          <motion.div key={step} initial={{ opacity: 0, y: 26 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -16 }} transition={{ duration: 0.26, ease: [0.2, 0.8, 0.2, 1] }}>
            {step === "task" && <section className="max-w-2xl"><h1 className="mb-7 font-display text-[2.1rem] font-bold leading-[1.1] tracking-[-.02em] md:text-5xl">What do they ask for?</h1>
              <TaskForm kind={g.kind} start={g} label="Go on" onDone={(t) => { k.set(t); go(g.step === "task" ? "collect" : g.step); }} /></section>}
            {step === "collect" && <Asking k={k} into="answers" questions={g.plan.collect} need={g.plan.need} done={() => go("choose")} doneLabel="Choose one"
              enough={(n) => n === 0 ? "Answer in a line or two. What you keep floats here." : n < g.plan.need ? `${g.plan.need - n} more, and you can choose one.` : "Enough to choose from. The good one often comes late, so go on if you like."} />}
            {step === "choose" && <Choose k={k} done={() => go("dig")} />}
            {step === "dig" && <Asking k={k} into="dig" questions={g.plan.dig} need={2} further done={() => go("shape")} doneLabel="Give it a shape"
              top={<p className="mb-7 max-w-[60ch] border-l-4 border-l-hi pl-5 font-serif text-lg leading-relaxed text-ink-2">{g.data.topic?.text}</p>}
              enough={(n) => n === 0 ? "One question at a time. Short answers are fine, exact ones are better." : n < 4 ? "The more you find here, the easier the writing gets." : "That’s plenty to write from."} />}
            {step === "shape" && <ShapeStep k={k} done={() => go("write")} />}
            {step === "write" && <WriteStep k={k} start={part} done={() => go("read")} />}
            {step === "read" && <ReadStep k={k} edit={(p) => go("write", p)} />}
          </motion.div></AnimatePresence></LayoutGroup>
    </AppShell>);
}
