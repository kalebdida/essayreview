"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { api } from "@/lib/api";
import { useAuth } from "./auth";
import { Logo } from "./shell";
import { Button, ErrorNote, Field, Input } from "./ui";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const params = useSearchParams();
  const { refresh } = useAuth();
  const [form, setForm] = React.useState({ email: "", password: "", name: "", invite_code: "" });
  const [cfg, setCfg] = React.useState<{ registration_open: boolean; invite_required: boolean } | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  React.useEffect(() => { if (mode === "register") api("/auth/config").then(setCfg).catch(() => {}); }, [mode]);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const r = await api<any>(`/auth/${mode}`, { method: "POST", json: mode === "login" ? { email: form.email, password: form.password } : form });
      await refresh();
      router.push(!r.user.onboarded ? "/onboarding" : params.get("next") || "/dashboard");
    } catch (err: any) { setError(err.message); } finally { setBusy(false); }
  };
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="flex flex-col justify-between px-6 py-8 md:px-14">
        <Logo />
        <form onSubmit={submit} className="mx-auto w-full max-w-sm space-y-5 py-12">
          <div>
            <h1 className="font-display text-4xl tracking-tight">{mode === "login" ? "Welcome back." : "Join the free beta."}</h1>
            <p className="mt-2 text-ink-2">{mode === "login" ? "Sign in to your writing workspace." : "Create an account to start reviewing your essays."}</p>
          </div>
          {mode === "register" && cfg && !cfg.registration_open && <ErrorNote error="Registration is currently closed." />}
          {mode === "register" && <Field label="Name"><Input value={form.name} onChange={set("name")} autoComplete="name" /></Field>}
          <Field label="Email"><Input type="email" required value={form.email} onChange={set("email")} autoComplete="email" /></Field>
          <Field label="Password" hint={mode === "register" ? "At least 10 characters with letters and numbers." : undefined}>
            <Input type="password" required value={form.password} onChange={set("password")} autoComplete={mode === "login" ? "current-password" : "new-password"} />
          </Field>
          {mode === "register" && cfg?.invite_required && <Field label="Invitation code"><Input required value={form.invite_code} onChange={set("invite_code")} /></Field>}
          <ErrorNote error={error} />
          <Button type="submit" className="w-full" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</Button>
          <p className="text-center text-sm text-ink-2">
            {mode === "login" ? <>New here? <Link className="text-margin underline-offset-4 hover:underline" href="/register">Create an account</Link></> :
              <>Already registered? <Link className="text-margin underline-offset-4 hover:underline" href="/login">Sign in</Link></>}
          </p>
        </form>
        <p className="text-xs text-ink-3">Your essays are private to your account and never used to train shared models.</p>
      </div>
      <div className="relative hidden overflow-hidden border-l border-rule bg-card lg:block">
        <div className="absolute inset-y-0 left-24 w-px bg-margin/60" />
        <div className="flex h-full flex-col justify-center px-32 font-serif text-2xl leading-[2.4rem] text-ink-2">
          <p>My grandmother measures rice with the first knuckle of her index finger.</p>
          <p className="mt-6"><span className="bg-ochre-soft decoration-ochre underline decoration-2 underline-offset-4">For eleven years I believed this was a law of physics</span>, like gravity.</p>
          <p className="mt-10 max-w-md border-l-2 border-margin pl-4 font-sans text-sm leading-relaxed text-ink">
            <span className="font-semibold text-margin">Margin note · Specificity</span><br />This detail does real work: it&rsquo;s concrete, a little funny, and sets up the essay&rsquo;s question.
          </p>
          <p className="mt-8 text-xs font-sans text-ink-3">Illustrative excerpt from a fictional sample essay.</p>
        </div>
      </div>
    </div>
  );
}
