"use client";
import { AnimatePresence, motion } from "framer-motion";
import { Eye, EyeOff } from "lucide-react";
import dynamic from "next/dynamic";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import Link from "@/components/link";
import { api, cn } from "@/lib/api";
import { missing } from "./three/missing";
import { useAuth } from "./auth";
import { Choices } from "./pick";
import { Logo, Page } from "./shell";
import { Button, ErrorNote, Field, Input, useTab } from "./ui";

const HeroScene = dynamic(() => import("./hero-scene").catch(missing), { ssr: false });
type Mode = "login" | "register" | "new-password";

/** The address a new-password link was made for. Only to show it: the server checks the signature. */
const addressIn = (key: string): string => { try { return JSON.parse(atob(key.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).email || ""; } catch { return ""; } };

/** A field that appears or leaves when the form changes. */
const Row = ({ children }: { children: React.ReactNode }) => (
  <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.3, ease: [0.2, 0.8, 0.2, 1] }} className="-mx-1 overflow-hidden px-1"><div className="pb-5">{children}</div></motion.div>);

/** What a new password needs. Each part is marked as soon as it is there. */
function Needs({ of }: { of: string }) {
  const has: [string, boolean][] = [["10 characters", of.length >= 10], ["letters", /[A-Za-z]/.test(of)], ["a number", /\d/.test(of)]];
  return <span className="flex flex-wrap gap-x-4 gap-y-1 px-1 pt-1 text-sm text-ink-3">{has.map(([what, ok]) => <span key={what}><span className={cn("pick [--pen:var(--color-sage)]", ok && "on")}>{what}</span></span>)}</span>;
}

export function AuthForm({ mode: opened }: { mode: Mode }) {
  const router = useRouter(), params = useSearchParams();
  const { user, refresh } = useAuth();
  const key = params.get("setup") || "";
  const [mode, setMode] = React.useState(opened);
  const [form, setForm] = React.useState({ email: "", password: "", name: "", invite_code: "", setup_code: key });
  const [cfg, setCfg] = React.useState<{ registration_open: boolean; invite_required: boolean; waiting_for_owner: boolean } | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false), [forgot, setForgot] = React.useState(false), [seen, setSeen] = React.useState(false);
  const goal = (u: { onboarded: boolean }) => { const next = params.get("next") || ""; return !u.onboarded ? "/onboarding" : /^\/(?![/\\])/.test(next) ? next : "/dashboard"; }; // only to a page of this site
  const there = user && !busy && opened !== "new-password" ? goal(user) : null;
  React.useEffect(() => { if (there) router.replace(there); }, [there, router]); // signed in already, so there is nothing to fill in here
  const [link, setLink] = React.useState<string | null>(null); // behind the #, so it is only known in the browser
  React.useEffect(() => {
    if (mode !== "new-password") return;
    const read = () => { setLink(window.location.hash.slice(1)); setError(null); };
    read(); window.addEventListener("hashchange", read); // the whole link pasted over a cut-off one doesn't load the page again
    return () => window.removeEventListener("hashchange", read);
  }, [mode]);
  const broken = mode === "new-password" && link !== null && !addressIn(link);
  React.useEffect(() => { if (opened !== "new-password") api("/auth/config").then(setCfg).catch(() => {}); }, [opened]);
  // The owner's link carries the setup word: greet its holder as the owner, also while the server is still answering.
  const owner = mode === "register" && !!key && (cfg ? cfg.waiting_for_owner : true);
  const early = mode === "register" && !owner && !!cfg?.waiting_for_owner, closed = mode === "register" && !!cfg && !cfg.registration_open;
  useTab(mode === "login" ? "Sign in" : mode === "register" ? "Create your account" : undefined);
  const other = (to: "login" | "register") => { setMode(to); setError(null); setForgot(false); window.history.replaceState(null, "", `/${to}${window.location.search}`); };
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      const r = await api<any>(`/auth/${mode}`, { method: "POST", json: mode === "login" ? { email: form.email, password: form.password } : mode === "register" ? form : { key: link, new_password: form.password } });
      try { localStorage.setItem("margin-known", "1"); } catch {} // next time this device is asked to sign in, not to sign up
      await refresh();
      router.push(goal(r.user), { transitionTypes: ["forward"] });
    } catch (err: any) { setError(err.message); setBusy(false); }
  };
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });
  const [title, text] = mode === "login" ? ["Welcome back.", "Sign in with the email and password you chose."]
    : mode === "new-password" ? ["Choose a new password.", "Your essays stay as they are. Every device signed in with the old password is signed out."]
      : owner ? ["MARGIN is yours.", "Make the owner’s account. It is the first one, and it runs MARGIN. Right after that you get a link to invite your testers."]
        : early ? ["Not open yet.", "The owner makes the first account, and then everyone else can join. If that is you, open your owner’s link again, or type the setup word from it below."]
          : ["Create your account.", "Your name, your email and a password you choose. There is nothing to confirm in your inbox."];
  return (
    <Page><div className="grid min-h-[100dvh] lg:grid-cols-2">
      <main className="flex flex-col px-6 py-7 md:px-14 md:py-8">
        <Logo className="w-fit" />
        <form onSubmit={submit} className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-9">
          {opened !== "new-password" && !owner && !early && <Choices strip label="Do you have an account?" value={mode === "login" ? "login" : "register"} onChange={other} items={[{ value: "register", label: "I’m new here" }, { value: "login", label: "I have an account" }]} className="mb-8" />}
          <div className="grid pb-7"><AnimatePresence initial={false} mode="popLayout">
            <motion.div key={title} initial={{ opacity: 0, x: mode === "login" ? 40 : -40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: mode === "login" ? -40 : 40 }} transition={{ duration: 0.32, ease: [0.2, 0.8, 0.2, 1] }}>
              <h1 className="font-display text-[2.35rem] font-bold leading-[1.08] tracking-[-.02em] md:text-[2.6rem]">{title}</h1>
              <p className="mt-3 leading-relaxed text-ink-2">{text}</p>
            </motion.div></AnimatePresence></div>
          {closed ? <ErrorNote error="MARGIN isn’t taking new accounts at the moment. Ask the person who told you about it." /> : <>
            <AnimatePresence initial={false}>
              {early && <Row key="setup"><Field label="Setup word"><Input required value={form.setup_code} onChange={set("setup_code")} autoComplete="off" autoCapitalize="none" /></Field></Row>}
              {mode === "register" && <Row key="name"><Field label="Name"><Input value={form.name} onChange={set("name")} autoComplete="name" enterKeyHint="next" placeholder="What MARGIN calls you" /></Field></Row>}
            </AnimatePresence>
            <div className="space-y-5">
              {mode === "new-password" ? !broken && <Field label="Email"><Input type="email" readOnly value={addressIn(link || "")} autoComplete="username" className="text-ink-2" /></Field>
                : <Field label="Email"><Input type="email" inputMode="email" autoCapitalize="none" required value={form.email} onChange={set("email")} autoComplete="email" enterKeyHint="next" /></Field>}
              <div className="relative">
                <Field label={mode === "new-password" ? "New password" : "Password"}>
                  <Input type={seen ? "text" : "password"} required minLength={mode === "login" ? undefined : 10} value={form.password} onChange={set("password")} autoComplete={mode === "login" ? "current-password" : "new-password"} autoCapitalize="none" className="pr-12" />
                </Field>
                <button type="button" onClick={() => setSeen(!seen)} aria-label={seen ? "Hide what I typed" : "Show what I typed"} aria-pressed={seen} className="focus-ring absolute right-0 top-[1.65rem] flex h-11 w-12 items-center justify-center rounded-xl text-ink-3 transition hover:text-ink">{seen ? <EyeOff size={23} /> : <Eye size={23} />}</button>
                {mode !== "login" && <Needs of={form.password} />}
              </div>
              {mode === "register" && cfg?.invite_required && !cfg.waiting_for_owner && <Field label="Invitation code" hint="It is in the message that invited you."><Input required value={form.invite_code} onChange={set("invite_code")} /></Field>}
              <ErrorNote error={broken ? "Part of this link is missing. Open it again from the message you got, or ask for a new one." : error} />
              <Button type="submit" size="lg" className="w-full" disabled={busy || broken}>{busy ? "One moment…" : mode === "login" ? "Sign in" : mode === "new-password" ? "Save and sign in" : "Create account"}</Button>
            </div></>}
          {mode === "login" && <div className="mt-5 text-center text-sm text-ink-2">
            <button type="button" onClick={() => setForgot(!forgot)} aria-expanded={forgot} className="focus-ring rounded-lg px-3 py-2 underline-offset-4 hover:text-ink hover:underline">Forgot your password?</button>
            <AnimatePresence>{forgot && <motion.p key="forgot" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} className="overflow-hidden text-left leading-relaxed"><span className="block pt-2">
              Ask the person who gave you MARGIN&rsquo;s address. They can make you a link for choosing a new password. Your essays stay as they are.</span></motion.p>}</AnimatePresence>
          </div>}
          {mode === "new-password" && <p className="mt-5 text-center text-sm text-ink-2">Remembered it after all? <Link className="font-semibold text-hi underline-offset-4 hover:underline" href="/login">Sign in</Link></p>}
        </form>
        <p className="text-xs leading-relaxed text-ink-3">Your essays are private to your account and never used to train a model. <Link href="/privacy" className="underline underline-offset-4 hover:text-ink">Privacy</Link></p>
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
    </div></Page>
  );
}
