"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Cpu, Feather, Quote, ShieldCheck } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import * as React from "react";
import { missing } from "@/components/three/missing";
import { useAi } from "@/components/ai";
import { useAuth } from "@/components/auth";
import { Reveal, Tilt } from "@/components/motion";
import { InkField, Logo } from "@/components/shell";
import { Button } from "@/components/ui";
import { cn } from "@/lib/api";

const HeroScene = dynamic(() => import("@/components/hero-scene").catch(missing), { ssr: false, loading: () => <div className="h-full w-full" /> });

const MODES = ["Comprehensive", "Line-by-line", "Grammar", "Structure", "Narrative", "Authenticity", "Reflection", "Prompt compliance", "Reader simulation", "Final proofread", "Conciseness", "Opening & ending"];

/* Fictional sample used to demonstrate how a review reads. */
const DEMO: { text: string; note?: { kind: "works" | "fix" | "line"; title: string; body: string; fix?: string } }[] = [
  { text: "[P1] " },
  { text: "Ever since I was young, I have always been passionate about helping others.", note: { kind: "fix", title: "Critical: P1 opening", body: "This sentence could open thousands of essays. It names a trait instead of showing a moment, so the reader learns nothing about you yet.", fix: "Open on the Tuesday you first translated for Mr. Okafor at the pharmacy counter." } },
  { text: " " },
  { text: "Every Tuesday I translated prescription labels for Mr. Okafor, whose hands shook too much to hold the bottles still.", note: { kind: "works", title: "Works: P1 specificity", body: "A named person, a weekly ritual and a physical detail (the shaking hands) do the characterisation for you. This is your real opening." } },
  { text: " " },
  { text: "This experience taught me a lot about responsibility.", note: { kind: "line", title: "Important: P1 reflection", body: "'Taught me a lot' summarises the lesson without the evidence. What did you start doing differently after those Tuesdays?", fix: "Now I read every label twice, once for him and once for whoever he forgets to tell." } },
];

function Demo() {
  const [active, setActive] = React.useState(3);
  const note = DEMO[active]?.note;
  const color = (k?: string) => (k === "works" ? "#5fe8b5" : k === "fix" ? "#ff6fae" : "#ffa34d");
  return (
    <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
      <div className="glass rounded-3xl border border-rule/70 p-7 font-serif text-[1.2rem] leading-[2.2rem] text-ink md:p-10">
        {DEMO.map((d, i) => d.note ? (
          <button key={i} onMouseEnter={() => setActive(i)} onFocus={() => setActive(i)} onClick={() => setActive(i)}
            className={cn("focus-ring rounded-sm px-0.5 text-left transition-all duration-300", active === i ? "text-paper" : "text-ink")}
            style={{ backgroundImage: `linear-gradient(${color(d.note.kind)}, ${color(d.note.kind)})`, backgroundRepeat: "no-repeat", backgroundPosition: "0 90%",
              backgroundSize: active === i ? "100% 100%" : "100% .28em", WebkitBoxDecorationBreak: "clone", boxDecorationBreak: "clone" }}>
            {d.text}
          </button>
        ) : <span key={i} className={i === 0 ? "mr-1 font-sans text-xs font-bold text-ink-3" : ""}>{d.text.replace("[P1] ", "P1")}</span>)}
        <p className="mt-6 font-sans text-xs text-ink-3">Hover or tab through the highlights. Fictional sample essay.</p>
      </div>
      <div className="relative min-h-[260px]">
        <AnimatePresence mode="wait">
          {note && (
            <motion.div key={active} initial={{ opacity: 0, x: 30, rotate: 2 }} animate={{ opacity: 1, x: 0, rotate: 0 }} exit={{ opacity: 0, x: -20 }}
              transition={{ type: "spring", stiffness: 220, damping: 22 }} className="rounded-3xl border bg-paper/90 p-7" style={{ borderColor: color(note.kind) + "66" }}>
              <p className="text-sm font-bold" style={{ color: color(note.kind) }}>{note.title}</p>
              <p className="mt-3 text-[15px] leading-relaxed text-ink">{note.body}</p>
              {note.fix && (
                <div className="mt-5 rounded-2xl bg-paper-2/70 p-4">
                  <p className="text-xs font-semibold text-ink-3">One way to revise, in your words</p>
                  <p className="mt-1.5 font-serif text-[15px] leading-relaxed text-sage">{note.fix}</p>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

const PREVIEW = process.env.NEXT_PUBLIC_PREVIEW === "1";

export default function Landing() {
  const { user } = useAuth();
  const ai = useAi();
  return (
    <div className="overflow-x-hidden">
      <InkField intensity={1.3} />
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
        <Logo />
        <nav className="flex items-center gap-2 text-sm">
          <a href="#demo" className="hidden px-3 py-2 text-ink-2 transition hover:text-ink sm:block">See a review</a>
          <a href="#how" className="hidden px-3 py-2 text-ink-2 transition hover:text-ink sm:block">How it works</a>
          {PREVIEW ? <span className="rounded-full border border-hi/50 px-3 py-1.5 text-xs font-semibold text-hi">Preview</span> :
            user ? <Button asChild size="sm"><Link href="/dashboard">Open workspace</Link></Button> : (<>
            <Link href="/login" className="px-3 py-2 text-ink-2 transition hover:text-ink">Sign in</Link>
            <Button asChild size="sm"><Link href="/register">Join the free beta</Link></Button></>)}
        </nav>
      </header>

      <section className="relative mx-auto grid max-w-7xl items-center gap-6 px-6 pb-20 pt-6 lg:grid-cols-[1.1fr_1fr] lg:pt-16">
        <div>
          <motion.p initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mb-6 inline-flex items-center gap-2 rounded-full border border-rule bg-card/70 px-3 py-1 text-xs font-semibold text-ink-2">
            Free beta for college application essays
          </motion.p>
          <h1 className="font-display text-[3.2rem] font-extrabold leading-[.98] tracking-[-.035em] md:text-[5.4rem]">
            <motion.span className="block" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, ease: [0.2, 0.8, 0.2, 1] }}>
              <span className="hl-under [--hl:rgb(255_225_77/.85)] [animation-delay:700ms]">Write with intention.</span>
            </motion.span>
            <motion.span className="block" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay: 0.12, ease: [0.2, 0.8, 0.2, 1] }}>
              <span className="hl-under [--hl:rgb(255_111_174/.85)] [animation-delay:1100ms]">Revise with purpose.</span>
            </motion.span>
          </h1>
          <motion.p initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3, duration: 0.7 }} className="mt-8 max-w-xl font-serif text-xl leading-relaxed text-ink-2">
            MARGIN reads your essay like a demanding editor. It quotes the exact sentences that work and the ones that don&rsquo;t, explains why, and suggests a fix you can take or leave, in your own voice.
          </motion.p>
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.42, duration: 0.7 }} className="mt-10 flex flex-wrap gap-3">
            {PREVIEW ? <Button asChild size="lg"><a href="#demo">See a sample review <ArrowRight size={16} /></a></Button> : <>
            <Button asChild size="lg"><Link href={user ? "/essays/new" : "/register"}>Review my essay <ArrowRight size={16} /></Link></Button>
            <Button asChild size="lg" variant="outline"><a href="#demo">See a sample review</a></Button></>}
          </motion.div>
          {PREVIEW ? <p className="mt-7 max-w-xl rounded-2xl border border-rule/70 bg-card/60 px-4 py-3 text-sm text-ink-2">This is a static preview of the interface. MARGIN runs reviews on an open-weight model on its own hardware, so nothing on this page sends your writing anywhere, and sign-up isn&rsquo;t open here yet.</p> :
          <p className="mt-7 min-h-4 text-xs text-ink-3">{ai && (ai.hosted ? `Runs on an open-weight model hosted by ${ai.by}. Reviews are limited during the beta.` : "Runs on an open-weight model on our own hardware. Reviews are limited during the beta.")}</p>}
        </div>
        <div className="relative h-[380px] md:h-[560px]" aria-hidden><HeroScene /></div>
      </section>

      <section id="demo" className="mx-auto max-w-7xl px-6 py-20">
        <Reveal>
          <h2 className="max-w-3xl font-display text-4xl font-bold tracking-[-.02em] md:text-5xl">Feedback you can point to.</h2>
          <p className="mt-4 max-w-2xl text-lg text-ink-2">Every note is anchored to a quoted passage and a paragraph number. Comments that could apply to any essay are filtered out before you see them.</p>
        </Reveal>
        <Reveal delay={0.1} className="mt-12"><Demo /></Reveal>
      </section>

      <section id="how" className="mx-auto max-w-7xl px-6 py-20">
        <div className="grid gap-5 md:grid-cols-3">
          {[
            ["Bring your draft", "Paste or upload a personal statement or supplement. Add the exact prompt, word limit and any research you've verified."],
            ["Choose a lens", "Run a full review or a focused pass on structure, reflection, authenticity, grammar, prompt compliance and more."],
            ["Revise on your terms", "Work through the notes beside your essay, and ask whether a rewritten passage works now. Nothing is overwritten without your click, and your earlier versions are kept."],
          ].map(([t, d], i) => (
            <Reveal key={t} delay={i * 0.12}>
              <Tilt className="h-full">
                <div className="lift glass h-full rounded-3xl border border-rule/70 p-7">
                  <span className="flex h-10 w-10 items-center justify-center rounded-full bg-hi font-display text-lg font-extrabold text-paper">{i + 1}</span>
                  <h3 className="mt-6 font-display text-2xl font-bold">{t}</h3>
                  <p className="mt-2 leading-relaxed text-ink-2">{d}</p>
                </div>
              </Tilt>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-6 py-20">
        <Reveal className="grid gap-10 lg:grid-cols-[1fr_1.3fr]">
          <div>
            <h2 className="font-display text-4xl font-bold tracking-[-.02em]">Twelve ways to read one essay.</h2>
            <p className="mt-4 text-ink-2">Early drafts need big questions about story and reflection. Final drafts need a proofreader. Pick the lens for the stage you&rsquo;re at.</p>
          </div>
          <div className="flex flex-wrap content-start gap-2">
            {MODES.map((m, i) => (
              <motion.span key={m} initial={{ opacity: 0, scale: 0.8 }} whileInView={{ opacity: 1, scale: 1 }} viewport={{ once: true }} transition={{ delay: i * 0.04, type: "spring", stiffness: 300, damping: 20 }}
                whileHover={{ y: -3, rotate: i % 2 ? 1.5 : -1.5 }} className="cursor-default rounded-full border border-rule bg-card/70 px-4 py-2 font-serif text-lg transition-colors hover:border-hi/60 hover:text-hi">{m}</motion.span>
            ))}
          </div>
        </Reveal>
      </section>

      <section className="mx-auto max-w-7xl px-6 pb-24">
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {[
            [Quote, "Grounded in your words", "Feedback must quote your essay verbatim. Quotes that can't be found in your text are discarded automatically.", "#ffe14d"],
            [Feather, "Your voice stays yours", "MARGIN critiques and coaches. It doesn't ghostwrite. Suggestions are short, targeted and optional.", "#5fe8b5"],
            [Cpu, "Open-weight AI", ai?.hosted ? `Reviews are written by an openly published model that runs on ${ai.by}'s servers. Every note passes MARGIN's own checks before you see it.` : "Reviews run on openly published models on owner-controlled hardware.", "#7cc4ff"],
            [ShieldCheck, "Private by design", "Other students can't see your essays, and MARGIN never uses them to train a model. " + (ai?.hosted ? `A draft goes to ${ai.by} only when you ask for feedback on it. ` : ai || PREVIEW ? "They stay on our own server. " : "") + "Export or delete them any time.", "#ff6fae"],
          ].map(([I, t, d, c]: any, i) => (
            <Reveal key={t} delay={i * 0.08}>
              <div className="lift group h-full rounded-3xl border border-rule/70 bg-card/70 p-6">
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl transition-transform duration-500 group-hover:rotate-[-8deg] group-hover:scale-110" style={{ background: c + "22", color: c }}><I size={20} strokeWidth={2} /></span>
                <h3 className="mt-5 font-display text-xl font-bold">{t}</h3>
                <p className="mt-2 text-sm leading-relaxed text-ink-2">{d}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="relative overflow-hidden bg-hi text-paper">
        <div className="mx-auto max-w-4xl px-6 py-20 text-center">
          <Reveal>
            <h2 className="font-display text-4xl font-extrabold tracking-[-.02em] md:text-5xl">Honest about what it is.</h2>
            <p className="mx-auto mt-5 max-w-2xl font-serif text-lg leading-relaxed text-paper/80">
              MARGIN is a writing tool, not an admissions office. Its scores are diagnostic, never predictions. {ai?.hosted ? "It is written by an AI model and it can be wrong." : "A local model is slower than a commercial cloud service (notes start within seconds, but a full review takes a couple of minutes) and it can be wrong."} Use it to see your draft more clearly, then trust your judgment.
            </p>
            {!PREVIEW && <Button asChild size="lg" className="mt-9 bg-paper text-ink hover:bg-paper/90"><Link href={user ? "/dashboard" : "/register"}>Join the free beta</Link></Button>}
          </Reveal>
        </div>
      </section>

      <footer className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-10 text-xs text-ink-3">
        <Logo className="text-base" />
        <p>Free beta. Not affiliated with any college or admissions organization.{!PREVIEW && <> <Link href="/privacy" className="underline underline-offset-4 hover:text-ink">Privacy</Link></>}</p>
      </footer>
    </div>
  );
}
