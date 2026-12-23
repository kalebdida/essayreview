"use client";
import { AnimatePresence, motion } from "framer-motion";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useAi } from "@/components/ai";
import { useAuth, useRequireAuth } from "@/components/auth";
import Link from "@/components/link";
import { Logo, Page } from "@/components/shell";
import { Button, Spinner, useTab } from "@/components/ui";
import { type Prefs, Voice, Writer } from "@/components/voice";
import { api } from "@/lib/api";

const STEPS = 3;
/** The next step comes in from the right, the one before from the left. */
const SLIDE = { from: (by: number) => ({ x: by * 64, opacity: 0 }), here: { x: 0, opacity: 1 }, to: (by: number) => ({ x: by * -64, opacity: 0 }) };

export default function Onboarding() {
  const { user, loading } = useRequireAuth();
  useTab("Setting up");
  const { refresh } = useAuth();
  const router = useRouter();
  const ai = useAi();
  const [[step, by], go] = React.useState([0, 1]), top = React.useRef<HTMLHeadingElement>(null);
  const [prefs, setPrefs] = React.useState<Prefs>({ applicant_type: "domestic", tone: "balanced", editing_intensity: "moderate", english_variant: "american" });
  const [consent, setConsent] = React.useState(false), [busy, setBusy] = React.useState(false);
  if (loading || !user) return <div className="flex min-h-screen items-center justify-center"><Spinner /></div>;
  const owner = user.role === "admin";
  const to = (n: number) => { go([n, n > step ? 1 : -1]); window.scrollTo({ top: 0 }); };
  const finish = async () => {
    setBusy(true);
    try {
      await api("/me", { method: "PATCH", json: { onboarded: true, preferences: prefs, profile_consent: consent } });
      await refresh();
      router.push(owner ? "/dashboard" : "/essays/new", { transitionTypes: ["forward"] }); // the owner finds the link for the testers there
    } finally { setBusy(false); }
  };
  const title = "font-display text-[2.4rem] font-extrabold leading-[1.05] tracking-[-.03em] outline-none md:text-5xl";
  return (
    <Page><div className="mx-auto flex min-h-[100dvh] max-w-xl flex-col px-5 pt-7 md:px-8">
      <header><Logo className="w-fit" />
      <div className="mt-8 flex gap-2.5" role="progressbar" aria-label="Setting up" aria-valuemin={1} aria-valuemax={STEPS} aria-valuenow={step + 1} aria-valuetext={`Step ${step + 1} of ${STEPS}`}>
        {Array.from({ length: STEPS }, (_, i) => (
          <span key={i} className="h-2.5 flex-1 -rotate-[.6deg] overflow-hidden rounded-[3px] bg-paper-2"><motion.span className="block h-full origin-left rounded-[3px] bg-hi" initial={{ scaleX: 0 }} animate={{ scaleX: i <= step ? 1 : 0 }} transition={{ duration: 0.45, ease: [0.6, 0, 0.3, 1] }} /></span>))}
      </div></header>
      <main className="flex-1 overflow-x-clip pb-10 pt-9">
        <AnimatePresence mode="popLayout" initial={false} custom={by} onExitComplete={() => top.current?.focus({ preventScroll: true })}>
          <motion.div key={step} custom={by} variants={SLIDE} initial="from" animate="here" exit="to" transition={{ type: "spring", stiffness: 330, damping: 34, opacity: { duration: 0.2 } }}>
            {step === 0 && <>
              <h1 ref={top} tabIndex={-1} className={title}><span className="hl-under [--hl:rgb(255_225_77/.85)]">Welcome{user.name ? `, ${user.name}` : ""}.</span></h1>
              <p className="mb-8 mt-4 text-[17px] leading-relaxed text-ink-2">Three short steps and you can write. Everything here can be changed later in your settings.</p>
              <Writer prefs={prefs} onChange={setPrefs} />
            </>}
            {step === 1 && <>
              <h1 ref={top} tabIndex={-1} className={`${title} mb-5 !text-[2rem] md:!text-5xl`}>How should MARGIN talk to you?</h1>
              <Voice prefs={prefs} onChange={setPrefs} />
            </>}
            {step === 2 && <>
              <h1 ref={top} tabIndex={-1} className={title}>Your writing stays yours.</h1>
              <ul className="stagger mt-6 divide-y divide-rule/60 text-[16px] leading-relaxed text-ink-2 [&>li]:py-4">
                <li>No other student can open your essays.</li>
                {ai?.hosted && <li>When you ask for feedback on a draft, that draft is sent to {ai.by}, which runs the AI model for MARGIN. <Link href="/privacy" target="_blank" className="font-semibold text-hi underline-offset-4 hover:underline">What happens to it</Link></li>}
                <li>MARGIN never uses them to train a model.</li>
                <li>You can export or delete everything at any time from Settings.</li>
              </ul>
              <label className="mt-5 flex cursor-pointer items-start gap-4 rounded-2xl bg-card p-5">
                <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
                <span><span className="block font-semibold">Build my writing profile</span>
                  <span className="mt-1 block text-[15px] leading-relaxed text-ink-2">Not needed for reviews. MARGIN then collects patterns from your own reviews, such as phrases you repeat, and shows them to you alone. You can delete it at any time.</span></span>
              </label>
            </>}
          </motion.div>
        </AnimatePresence>
      </main>
      <div className="sticky bottom-0 -mx-5 flex gap-3 border-t border-rule/60 bg-paper px-5 pb-[calc(1rem+env(safe-area-inset-bottom))] pt-4 md:-mx-8 md:px-8">
        <AnimatePresence initial={false}>{step > 0 && <motion.div key="back" initial={{ width: 0, opacity: 0 }} animate={{ width: "auto", opacity: 1 }} exit={{ width: 0, opacity: 0 }} className="overflow-hidden"><Button size="lg" variant="ghost" onClick={() => to(step - 1)}>Back</Button></motion.div>}</AnimatePresence>
        {step < STEPS - 1 ? <Button size="lg" className="flex-1" onClick={() => to(step + 1)}>Continue</Button>
          : <Button size="lg" className="flex-1" disabled={busy} onClick={finish}>{owner ? "Open MARGIN" : "Start writing"}</Button>}
      </div>
    </div></Page>
  );
}
