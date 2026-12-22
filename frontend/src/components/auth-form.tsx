"use client";
import { motion } from "framer-motion";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { api } from "@/lib/api";
import { missing } from "./three/missing";
import { useAuth } from "./auth";
import { InkField, Logo } from "./shell";

const HeroScene = dynamic(() => import("./hero-scene").catch(missing), { ssr: false });
import { Button, ErrorNote, Field, Input } from "./ui";

/** The address a new-password link was made for. Only to show it: the server checks the signature. */
const addressIn = (key: string): string => { try { return JSON.parse(atob(key.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).email || ""; } catch { return ""; } };

export function AuthForm({ mode }: { mode: "login" | "register" | "new-password" }) {
  const router = useRouter();
  const params = useSearchParams();
  const { refresh } = useAuth();
  const key = params.get("setup") || "";
  const [form, setForm] = React.useState({ email: "", password: "", name: "", invite_code: "", setup_code: key });
  const [cfg, setCfg] = React.useState<{ registration_open: boolean; invite_required: boolean; waiting_for_owner: boolean } | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  const [forgot, setForgot] = React.useState(false);
  const [link, setLink] = React.useState<string | null>(null); // behind the #, so it is only known in the browser
  React.useEffect(() => {
    if (mode !== "new-password") return;
    const read = () => { setLink(window.location.hash.slice(1)); setError(null); };
    read(); window.addEventListener("hashchange", read); // the whole link pasted over a cut-off one doesn't load the page again
    return () => window.removeEventListener("hashchange", read);
  }, [mode]);
  const broken = mode === "new-password" && link !== null && !addressIn(link);
  React.useEffect(() => { if (mode === "register") api("/auth/config").then(setCfg).catch(() => {}); }, [mode]);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const r = await api<any>(`/auth/${mode}`, { method: "POST", json: mode === "login" ? { email: form.email, password: form.password } : mode === "register" ? form : { key: link, new_password: form.password } });
      await refresh();
      const next = params.get("next") || "";
      router.push(!r.user.onboarded ? "/onboarding" : /^\/(?![/\\])/.test(next) ? next : "/dashboard"); // only to a page of this site
    } catch (err: any) { setError(err.message); } finally { setBusy(false); }
  };
  // The owner's link carries the setup word: greet its holder as the owner, also while the server is still answering.
  const owner = mode === "register" && !!key && (cfg ? cfg.waiting_for_owner : true);
  const early = mode === "register" && !owner && !!cfg?.waiting_for_owner;
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <InkField />
      <main className="flex flex-col justify-between px-6 py-8 md:px-14">
        <Logo />
        <form onSubmit={submit} className="stagger mx-auto w-full max-w-sm space-y-5 py-12">
          <div>
            <h1 className="font-display text-[2.6rem] font-bold leading-tight tracking-[-.02em]">{mode === "login" ? "Welcome back." : mode === "new-password" ? "Choose a new password." : owner ? "MARGIN is yours." : early ? "Not open yet." : "Join the free beta."}</h1>
            <p className="mt-2 text-ink-2">{mode === "login" ? "Sign in to your writing workspace." : mode === "new-password" ? "Your essays stay as they are. Every device signed in with the old password is signed out." : owner ? "Create your account first. It runs the site, and everyone else can join as soon as you have it." : early ? "Students can join once the owner has an account. If MARGIN is yours, create that account here." : "Create an account to start reviewing your essays."}</p>
          </div>
          {mode === "register" && cfg && !cfg.registration_open && <ErrorNote error="Registration is currently closed." />}
          {mode === "register" && <Field label="Name"><Input value={form.name} onChange={set("name")} autoComplete="name" /></Field>}
          {mode === "new-password" ? !broken && <Field label="Email"><Input type="email" readOnly value={addressIn(link || "")} autoComplete="username" className="text-ink-2" /></Field>
            : <Field label="Email"><Input type="email" required value={form.email} onChange={set("email")} autoComplete="email" /></Field>}
          <Field label={mode === "new-password" ? "New password" : "Password"} hint={mode !== "login" ? "At least 10 characters with letters and numbers." : undefined}>
            <Input type="password" required minLength={mode === "login" ? undefined : 10} value={form.password} onChange={set("password")} autoComplete={mode === "login" ? "current-password" : "new-password"} />
          </Field>
          {mode === "register" && cfg?.invite_required && !cfg.waiting_for_owner && <Field label="Invitation code"><Input required value={form.invite_code} onChange={set("invite_code")} /></Field>}
          {mode === "register" && cfg?.waiting_for_owner && <Field label="Setup word" hint={key && form.setup_code === key ? "Filled in from your link. Leave it as it is." : "The word set as MARGIN_SETUP_CODE when the site went online."}><Input required value={form.setup_code} onChange={set("setup_code")} autoComplete="off" /></Field>}
          <ErrorNote error={broken ? "Part of this link is missing. Open it again from the message you got, or ask for a new one." : error} />
          <Button type="submit" className="w-full" disabled={busy || broken}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : mode === "new-password" ? "Save and sign in" : "Create account"}</Button>
          {mode === "login" && <div className="text-center text-sm text-ink-2">
            <button type="button" onClick={() => setForgot(!forgot)} aria-expanded={forgot} className="underline-offset-4 hover:text-ink hover:underline">Forgot your password?</button>
            {forgot && <motion.p initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="mt-2 rounded-2xl border border-rule/70 bg-card/80 p-4 text-left leading-relaxed">
              Ask the person who gave you MARGIN&rsquo;s address. They can make you a link for choosing a new password. Your essays stay as they are.</motion.p>}
          </div>}
          <p className="text-center text-sm text-ink-2">
            {mode === "login" ? <>New here? <Link className="font-semibold text-hi underline-offset-4 hover:underline" href="/register">Create an account</Link></> :
              <>{mode === "new-password" ? "Remembered it after all?" : "Already registered?"} <Link className="font-semibold text-hi underline-offset-4 hover:underline" href="/login">Sign in</Link></>}
          </p>
        </form>
        <p className="text-xs text-ink-3">Your essays are private to your account and never used to train a model. <Link href="/privacy" className="underline underline-offset-4 hover:text-ink">Privacy</Link></p>
      </main>
      <aside aria-label="What notes look like" className="relative hidden overflow-hidden border-l border-rule/60 lg:block">
        <div className="absolute inset-0 opacity-60"><HeroScene /></div>
        <div className="relative flex h-full flex-col justify-center px-16 xl:px-24">
          <motion.div initial={{ opacity: 0, y: 30, rotate: -1.5 }} animate={{ opacity: 1, y: 0, rotate: -1 }} transition={{ duration: 0.9, ease: [0.2, 0.8, 0.2, 1] }}
            className="glass max-w-lg rounded-3xl border border-rule/70 p-8 font-serif text-xl leading-[2.2rem] text-ink-2 shadow-[0_40px_80px_-40px_rgb(0_0_0/.8)]">
            <p>My grandmother measures rice with the first knuckle of her index finger.</p>
            <p className="mt-5"><span className="hl [animation-delay:900ms] [--hl:#ffe14d]">For eleven years I believed this was a law of physics</span>, like gravity.</p>
            <p className="mt-5">Then I asked her <span className="hl [animation-delay:1500ms] [--hl:#ff6fae]">why it mattered so much</span>.</p>
          </motion.div>
          <motion.div initial={{ opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 1.9, type: "spring", stiffness: 160, damping: 18 }}
            className="relative z-10 ml-auto -mt-4 mr-4 max-w-xs rounded-2xl border border-sage/40 bg-paper p-4 font-sans text-sm leading-relaxed text-ink shadow-xl">
            <span className="font-semibold text-sage">Works: specificity, P1</span><br />The knuckle detail is concrete and a little funny, and it sets up the question the essay answers.
          </motion.div>
          <motion.div initial={{ opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 2.5, type: "spring", stiffness: 160, damping: 18 }}
            className="mt-3 ml-10 max-w-xs rounded-2xl border border-margin/40 bg-paper/90 p-4 font-sans text-sm leading-relaxed text-ink shadow-xl">
            <span className="font-semibold text-margin">Needs work: P2</span><br />&ldquo;why it mattered so much&rdquo; is vague. Quote what you actually asked her.
          </motion.div>
          <p className="mt-10 text-xs text-ink-3">Illustrative excerpt from a fictional sample essay. <Link href="/example" className="font-semibold text-ink-2 underline underline-offset-4 hover:text-ink">Read a whole, real review</Link></p>
        </div>
      </aside>
    </div>
  );
}
