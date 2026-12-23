"use client";
/** What someone sees who opens MARGIN for the first time: on their own (/welcome), or with the owner's invitation (/join). */
import { motion } from "framer-motion";
import dynamic from "next/dynamic";
import { useRouter } from "next/navigation";
import * as React from "react";
import Link from "@/components/link";
import { useAuth } from "./auth";
import { Logo, Page } from "./shell";
import { missing } from "./three/missing";
import { Button, useTab } from "./ui";

const HeroScene = dynamic(() => import("./hero-scene").catch(missing), { ssr: false });

/** What a tester does. The owner sees the same list on the page they invite people from. */
export const STEPS: [string, string][] = [
  ["Create your account", "Your name, your email and a password you choose. There is nothing to confirm in your inbox."],
  ["Write an essay, or paste one", "MARGIN asks you questions until there’s a draft. An old essay works too. Only you can open it."],
  ["Read your notes", "MARGIN marks the exact sentences and says why. Tell the person who invited you what helped and what didn’t."],
];
export function Steps({ from = 0.35 }: { from?: number }) {
  return (
    <ol className="space-y-6">{STEPS.map(([t, d], i) => (
      <motion.li key={t} className="flex gap-4" initial={{ opacity: 0, x: 44 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: from + i * 0.16, type: "spring", stiffness: 240, damping: 26 }}>
        <span className="relative mt-0.5 h-9 w-9 shrink-0 text-center font-display text-xl font-extrabold leading-9 text-paper" aria-hidden>
          <motion.span className="absolute inset-0 origin-left -rotate-2 rounded-[5px] bg-hi" initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ delay: from + 0.12 + i * 0.16, duration: 0.3, ease: [0.6, 0, 0.3, 1] }} /><span className="relative">{i + 1}</span></span>
        <span><span className="block font-display text-[1.2rem] font-bold leading-snug">{t}</span><span className="mt-1 block leading-relaxed text-ink-2">{d}</span></span>
      </motion.li>))}</ol>);
}

const EXAMPLE = <Link href="/example" className="focus-ring mx-auto w-fit rounded-lg px-1 py-2 text-base font-semibold text-ink-2 underline decoration-rule decoration-2 underline-offset-[6px] transition hover:text-ink">See what a review looks like</Link>;

export function Welcome({ invited }: { invited?: boolean }) {
  const { user } = useAuth(), router = useRouter();
  useTab(invited ? "You’re invited" : "Welcome");
  React.useEffect(() => { if (user && !invited) router.replace("/dashboard"); }, [user, invited, router]);
  return (
    <Page><div className="mx-auto grid min-h-[100dvh] max-w-7xl grid-rows-[auto_1fr] px-6 py-7 md:px-10">
      <header><Logo className="w-fit" /></header>
      <div className="grid items-center gap-x-16 lg:grid-cols-[1fr_1fr] lg:pt-8">
        <div className={`relative -mx-6 min-h-[150px] lg:order-2 ${invited ? "h-[20dvh] lg:h-[62dvh]" : "h-[31dvh] lg:h-[68dvh]"}`} aria-hidden><HeroScene /></div>
        <main className="mx-auto flex w-full max-w-md flex-col self-end pb-2 lg:mx-0 lg:max-w-xl lg:self-center">
          {/* On a phone the buttons stand at the bottom of the screen; on a computer right below the first words. */}
          {invited ? <>
            <h1 className="font-display text-[2.35rem] font-extrabold leading-[1.04] tracking-[-.03em] md:text-6xl"><span className="hl-under [--hl:rgb(255_225_77/.85)]">You’re invited</span> to try MARGIN.</h1>
            <p className="mb-7 mt-4 text-lg leading-relaxed text-ink-2 lg:mb-6">It helps you write a college essay, and reads it like a demanding editor. Someone you know is testing it and would like your honest opinion.</p>
          </> : <>
            <h1 className="font-display text-[clamp(2.1rem,10.4vw,2.7rem)] font-extrabold leading-[1.02] tracking-[-.035em] md:text-7xl">
              <motion.span className="block" initial={{ opacity: 0, y: 36 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }}><span className="hl-under [--hl:rgb(255_225_77/.85)] [animation-delay:550ms]">Write with intention.</span></motion.span>
              <motion.span className="mt-1 block" initial={{ opacity: 0, y: 36 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, delay: 0.12, ease: [0.2, 0.8, 0.2, 1] }}><span className="hl-under [--hl:rgb(255_111_174/.85)] [animation-delay:950ms]">Revise with purpose.</span></motion.span></h1>
            <p className="mt-4 text-lg leading-relaxed text-ink-2">MARGIN asks you questions until there’s a draft. Then it marks the sentences that work and the ones that don’t, and says why.</p>
          </>}
          <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: invited ? 0.8 : 0.45, duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }} className={`grid gap-2.5 ${invited ? "sticky bottom-0 z-10 -mx-6 mt-6 border-t border-rule/60 bg-paper px-6 pb-[calc(.75rem+env(safe-area-inset-bottom))] pt-3.5 max-lg:order-last lg:static lg:mx-0 lg:mb-9 lg:mt-0 lg:border-0 xl:grid-cols-2 lg:bg-transparent lg:p-0" : "mt-6"}`}>
            {user ? <Button asChild size="lg" className="h-14 text-lg"><Link href="/dashboard">Open MARGIN</Link></Button> : <>
              <Button asChild size="lg" className="h-14 text-lg"><Link href="/register">Create my account</Link></Button>
              <Button asChild size="lg" variant="ghost" className="h-14 bg-paper-2/70 text-lg !text-ink"><Link href="/login">I already have an account</Link></Button></>}
            {!invited && EXAMPLE}
          </motion.div>
          {invited && <><Steps /><p className="mt-6 lg:[&>a]:mx-0">{EXAMPLE}</p></>}
        </main>
      </div>
    </div></Page>);
}
