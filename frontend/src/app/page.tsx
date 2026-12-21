"use client";
import { motion } from "framer-motion";
import { ArrowRight, Cpu, Feather, Quote, ShieldCheck } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useAuth } from "@/components/auth";
import { Logo } from "@/components/shell";
import { Button } from "@/components/ui";

const HeroScene = dynamic(() => import("@/components/hero-scene"), { ssr: false, loading: () => <div className="h-full w-full" /> });

const MODES = ["Comprehensive", "Line-by-line", "Grammar", "Structure", "Narrative", "Authenticity", "Reflection", "Prompt compliance", "Reader simulation", "Final proofread", "Conciseness", "Opening & ending"];

const fade = { initial: { opacity: 0, y: 16 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true, margin: "-60px" }, transition: { duration: 0.6, ease: [0.2, 0.7, 0.2, 1] as any } };

export default function Landing() {
  const { user } = useAuth();
  return (
    <div className="overflow-x-hidden">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
        <Logo />
        <nav className="flex items-center gap-2 text-sm">
          <a href="#how" className="hidden px-3 py-2 text-ink-2 hover:text-ink sm:block">How it works</a>
          <a href="#principles" className="hidden px-3 py-2 text-ink-2 hover:text-ink sm:block">Principles</a>
          {user ? <Button asChild size="sm"><Link href="/dashboard">Open workspace</Link></Button> : (<>
            <Link href="/login" className="px-3 py-2 text-ink-2 hover:text-ink">Sign in</Link>
            <Button asChild size="sm"><Link href="/register">Join the free beta</Link></Button></>)}
        </nav>
      </header>

      <section className="relative mx-auto grid max-w-7xl items-center gap-6 px-6 pb-16 pt-6 lg:grid-cols-[1.05fr_1fr] lg:pt-14">
        <div>
          <motion.p {...fade} className="mb-5 inline-flex items-center gap-2 rounded-full border border-rule bg-card px-3 py-1 text-xs font-semibold uppercase tracking-[.16em] text-ink-2">
            <span className="h-1.5 w-1.5 rounded-full bg-margin" /> Free beta · College essay review
          </motion.p>
          <motion.h1 {...fade} transition={{ ...fade.transition, delay: 0.05 }} className="font-display text-5xl font-medium leading-[1.02] tracking-tight md:text-7xl">
            Write with intention.<br /><span className="italic text-margin">Revise</span> with purpose.
          </motion.h1>
          <motion.p {...fade} transition={{ ...fade.transition, delay: 0.12 }} className="mt-6 max-w-xl font-serif text-xl leading-relaxed text-ink-2">
            MARGIN reads your application essays the way a rigorous editor would — pointing to the exact sentences that work, the ones that don&rsquo;t, and why — so you can revise in your own voice.
          </motion.p>
          <motion.div {...fade} transition={{ ...fade.transition, delay: 0.18 }} className="mt-9 flex flex-wrap gap-3">
            <Button asChild size="lg"><Link href={user ? "/essays/new" : "/register"}>Start a review <ArrowRight size={16} /></Link></Button>
            <Button asChild size="lg" variant="outline"><a href="#how">See how it works</a></Button>
          </motion.div>
          <p className="mt-6 text-xs text-ink-3">Runs on open-weight models hosted on our own hardware. No paid AI APIs. Reviews are limited during the beta.</p>
        </div>
        <div className="relative h-[380px] md:h-[520px]" aria-hidden>
          <HeroScene />
        </div>
      </section>

      <section id="how" className="border-y border-rule bg-card/60">
        <div className="mx-auto grid max-w-7xl gap-10 px-6 py-20 md:grid-cols-3">
          {[
            ["01", "Bring your draft", "Paste or upload a personal statement or supplemental essay. Add the exact prompt, word limit, and any research notes you've verified."],
            ["02", "Choose a lens", "Run a full review or a focused pass — structure, reflection, authenticity, grammar, prompt compliance and more."],
            ["03", "Revise on your terms", "Every comment quotes your actual text. Accept, edit, or reject suggestions; nothing is ever overwritten without your click, and every version is kept."],
          ].map(([n, t, d]) => (
            <motion.div key={n} {...fade}>
              <p className="font-display text-5xl text-margin/80">{n}</p>
              <h3 className="mt-3 font-display text-2xl">{t}</h3>
              <p className="mt-2 leading-relaxed text-ink-2">{d}</p>
            </motion.div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-6 py-20">
        <motion.div {...fade} className="grid gap-10 lg:grid-cols-[1fr_1.3fr]">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[.18em] text-margin">Twelve review modes</p>
            <h2 className="mt-3 font-display text-4xl tracking-tight">One essay, many careful readings.</h2>
            <p className="mt-4 text-ink-2">Different revision stages need different questions. Start broad, then narrow in.</p>
          </div>
          <div className="flex flex-wrap content-start gap-2">
            {MODES.map((m) => <span key={m} className="rounded-full border border-rule bg-card px-4 py-2 font-serif text-lg">{m}</span>)}
          </div>
        </motion.div>
      </section>

      <section id="principles" className="mx-auto max-w-7xl px-6 pb-24">
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {[
            [Quote, "Grounded in your words", "Feedback must quote your essay verbatim. Quotes that can't be found in your text are automatically discarded before you see them."],
            [Feather, "Your voice stays yours", "MARGIN critiques and coaches; it doesn't ghostwrite. Suggestions are targeted and optional."],
            [Cpu, "Independent, local AI", "Reviews run on open-weight models on owner-controlled hardware — never a paid cloud AI API."],
            [ShieldCheck, "Private by design", "Your essays are visible only to you, never used to train shared models, and exportable or deletable at any time."],
          ].map(([I, t, d]: any) => (
            <motion.div key={t} {...fade} className="rounded-2xl border border-rule bg-card p-6">
              <I size={20} className="text-margin" strokeWidth={1.6} />
              <h3 className="mt-4 font-display text-xl">{t}</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-2">{d}</p>
            </motion.div>
          ))}
        </div>
      </section>

      <section className="bg-ink text-paper">
        <div className="mx-auto max-w-4xl px-6 py-20 text-center">
          <h2 className="font-display text-4xl tracking-tight md:text-5xl">Honest about what it is.</h2>
          <p className="mx-auto mt-5 max-w-2xl font-serif text-lg leading-relaxed text-paper/75">
            MARGIN is a writing tool, not an admissions office. Its scores are diagnostic, never predictions. A local model is slower than a commercial cloud service — a full review can take several minutes — and it can be wrong. Use it to see your draft more clearly, then trust your judgment.
          </p>
          <Button asChild size="lg" variant="accent" className="mt-9"><Link href={user ? "/dashboard" : "/register"}>Join the free beta</Link></Button>
        </div>
      </section>

      <footer className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-10 text-xs text-ink-3">
        <Logo className="text-base" />
        <p>Free beta. Not affiliated with any college or admissions organization.</p>
      </footer>
    </div>
  );
}
