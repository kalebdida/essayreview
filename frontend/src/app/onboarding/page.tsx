"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useAi } from "@/components/ai";
import { useAuth, useRequireAuth } from "@/components/auth";
import { Logo } from "@/components/shell";
import { Button, Card, Field, Select, Spinner, useTab } from "@/components/ui";
import { api, cn } from "@/lib/api";

const STEPS = ["About you", "Feedback style", "Privacy"];

export default function Onboarding() {
  const { user, loading } = useRequireAuth();
  useTab("Welcome");
  const { refresh } = useAuth();
  const router = useRouter();
  const ai = useAi();
  const [step, setStep] = React.useState(0);
  const [prefs, setPrefs] = React.useState({ applicant_type: "domestic", grade: "12", tone: "balanced", editing_intensity: "moderate", english_variant: "american" });
  const [consent, setConsent] = React.useState(false);
  if (loading || !user) return <div className="flex min-h-screen items-center justify-center"><Spinner /></div>;
  const finish = async () => {
    await api("/me", { method: "PATCH", json: { onboarded: true, preferences: prefs, profile_consent: consent } });
    await refresh();
    router.push("/essays/new");
  };
  const opt = (k: keyof typeof prefs, items: [string, string][]) => (
    <Select value={prefs[k]} onChange={(e) => setPrefs({ ...prefs, [k]: e.target.value })}>{items.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Select>
  );
  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col px-6 py-10">
      <Logo />
      <div className="mt-14 flex gap-2">{STEPS.map((s, i) => <div key={s} className={cn("h-1 flex-1 rounded-full", i <= step ? "bg-margin" : "bg-rule")} />)}</div>
      <p className="mt-3 text-xs font-semibold text-ink-3">Step {step + 1} of 3 · {STEPS[step]}</p>
      <Card className="mt-6 p-8">
        {step === 0 && (<div className="space-y-5">
          <h1 className="font-display text-3xl">Welcome{user.name ? `, ${user.name}` : ""}.</h1>
          <p className="text-ink-2">A little context helps MARGIN calibrate its feedback. You can change all of this later.</p>
          <Field label="I am applying as">{opt("applicant_type", [["domestic", "A domestic applicant"], ["international", "An international applicant"], ["transfer", "A transfer applicant"], ["scholarship", "A scholarship applicant"]])}</Field>
          <Field label="Current grade">{opt("grade", [["10", "Grade 10"], ["11", "Grade 11"], ["12", "Grade 12"], ["gap", "Gap year / other"]])}</Field>
          <Field label="English spelling">{opt("english_variant", [["american", "American"], ["british", "British"], ["other", "No preference"]])}</Field>
        </div>)}
        {step === 1 && (<div className="space-y-5">
          <h1 className="font-display text-3xl">How should we talk to you?</h1>
          <Field label="Tone">{opt("tone", [["gentle", "Gentle and encouraging"], ["balanced", "Balanced"], ["direct", "Direct and blunt"]])}</Field>
          <Field label="Editing intensity" hint="Light editing focuses on the biggest issues; thorough editing flags more line-level detail.">{opt("editing_intensity", [["light", "Light"], ["moderate", "Moderate"], ["thorough", "Thorough"]])}</Field>
        </div>)}
        {step === 2 && (<div className="space-y-5">
          <h1 className="font-display text-3xl">Your writing, your data.</h1>
          <ul className="divide-y divide-rule/60 border-y border-rule/60 text-sm text-ink-2 [&>li]:py-3">
            <li>No other student can open your essays.</li>
            {ai?.hosted && <li>When you ask for feedback on a draft, that draft is sent to {ai.by}, which runs the AI model for MARGIN. <Link href="/privacy" target="_blank" className="underline underline-offset-4 hover:text-ink">What happens to it</Link></li>}
            <li>MARGIN never uses them to train a model.</li>
            <li>You can export or delete everything at any time from Settings.</li>
          </ul>
          <label className="flex items-start gap-3 rounded-xl border border-rule p-4">
            <input type="checkbox" className="mt-1 accent-hi" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
            <span className="text-sm"><span className="font-semibold">Build my personal writing profile (optional).</span><br />
              <span className="text-ink-2">MARGIN will summarise patterns from your own reviews — recurring phrases, sentence length, common issues — visible only to you. Turn it off and delete it any time.</span></span>
          </label>
        </div>)}
        <div className="mt-8 flex justify-between">
          <Button variant="ghost" onClick={() => setStep(Math.max(0, step - 1))} disabled={step === 0}>Back</Button>
          {step < 2 ? <Button onClick={() => setStep(step + 1)}>Continue</Button> : <Button variant="accent" onClick={finish}>Start writing</Button>}
        </div>
      </Card>
    </main>
  );
}
