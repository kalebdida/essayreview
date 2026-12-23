"use client";
import { Download } from "lucide-react";
import * as React from "react";
import { useAuth, useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { type Depth, useDepth } from "@/components/three/depth";
import { Choices, Select } from "@/components/pick";
import { Button, Card, ErrorNote, Field, Input, PageHeader } from "@/components/ui";
import { type Prefs, Voice, Writer } from "@/components/voice";
import { api } from "@/lib/api";
import { type Moves, useMotionChoice } from "@/lib/calm";
import { sure } from "@/components/questions";

const DEPTH = { "3d": "They follow your cursor and move while a review is written.", off: "Flat pictures use less battery.",
  slow: "This device would draw 3D slowly, so MARGIN shows flat pictures. Always turns 3D on anyway.", none: "This browser can’t draw 3D, so MARGIN shows flat pictures." };

/** Kept on this device and not in the account: a phone and a computer can differ. */
function ThisDevice() {
  const { choice, how, choose } = useDepth(), moves = useMotionChoice();
  return (
    <Card className="space-y-6 p-5 md:p-6">
      <h2 className="font-display text-xl">This device</h2>
      <div><h3 className="mb-2 text-base font-semibold text-ink-2">Animations</h3>
        <Choices<Moves> strip label="Animations" value={moves.choice} onChange={moves.choose} items={[{ value: "auto", label: "Automatic" }, { value: "full", label: "On" }, { value: "calm", label: "Off" }]} />
        <p className="mt-2 text-base leading-relaxed text-ink-2">{moves.choice === "full" ? "Everything moves, whatever this device asks for." : moves.choice === "calm" ? "Things appear where they belong, without moving." : moves.asked ? "This device asks apps to keep still, so MARGIN does. Choose On to see everything move anyway." : "Everything moves, unless this device asks for less."}</p></div>
      <Field label="Pictures in 3D" hint={DEPTH[how]}>
        <Select value={choice} onChange={(e) => choose(e.target.value as Depth)}><option value="auto">When the device is fast enough</option><option value="always">Always</option><option value="never">Never</option></Select>
      </Field>
    </Card>);
}

export default function Settings() {
  const { user, refresh } = useAuth();
  const { data: profile, reload } = useFetch<any>("/me/writing-profile");
  const [name, setName] = React.useState(user?.name || "");
  const [prefs, setPrefs] = React.useState<Prefs>(user?.preferences || {});
  const [said, setSaid] = React.useState<{ at: string; text: string; bad?: boolean } | null>(null);
  const [pw, setPw] = React.useState({ current_password: "", new_password: "" });
  const [del, setDel] = React.useState("");
  React.useEffect(() => { if (user) { setName(user.name); setPrefs(user.preferences || {}); } }, [user]);
  if (!user) return <AppShell><span /></AppShell>;
  // Whatever a button does, how it went is said next to that button.
  const attempt = (at: string, text: string, what: () => Promise<unknown>) => async (e?: React.FormEvent) => {
    e?.preventDefault(); setSaid(null);
    try { await what(); setSaid({ at, text }); } catch (x: any) { setSaid({ at, text: x.message, bad: true }); }
  };
  const note = (at: string) => said?.at !== at || !said.text ? null : said.bad ? <ErrorNote error={said.text} /> : <p role="status" className="animate-rise text-base font-medium text-sage">{said.text}</p>;
  const save = attempt("you", "Saved.", async () => { await api("/me", { method: "PATCH", json: { name } }); await refresh(); });
  const saveReviews = attempt("reviews", "Saved. Your next review will sound like this.", async () => { await api("/me", { method: "PATCH", json: { preferences: prefs } }); await refresh(); });
  const consent = (v: boolean) => attempt("profile", "", async () => { await api("/me", { method: "PATCH", json: { profile_consent: v } }); await refresh(); reload(); })();
  const forget = attempt("profile", "Deleted.", async () => { await api("/me/writing-profile", { method: "DELETE" }); await refresh(); reload(); });
  const changePassword = attempt("password", "Password changed. Your other devices are signed out.", async () => { await api("/auth/password", { method: "POST", json: pw }); setPw({ current_password: "", new_password: "" }); });
  const exportData = attempt("data", "Saved to your downloads as margin-ai-export.json.", async () => {
    const data = await api("/me/export"); const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "margin-ai-export.json"; a.click();
  });
  const leave = async (e: React.FormEvent) => { e.preventDefault(); if (await sure("Delete your account?", "Delete everything", "Your essays, versions, reviews and projects are deleted for good.")) attempt("leave", "", async () => { await api("/me/delete-account", { method: "POST", json: { password: del } }); window.location.href = "/"; })(); };
  const p = profile?.data;
  return (
    <AppShell>
      <PageHeader title="Settings" />
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <div className="space-y-6"><Card className="p-5 md:p-6">
          <h2 className="mb-5 font-display text-xl">Your reviews</h2>
          <Voice prefs={prefs} onChange={setPrefs} />
          <div className="mt-8"><Writer prefs={prefs} onChange={setPrefs} /></div>
          <Button size="lg" className="mb-3 mt-7 w-full" onClick={() => saveReviews()}>Save for my next reviews</Button>
          {note("reviews")}
        </Card>
        <ThisDevice /></div>
        <div className="space-y-6">
        <Card className="space-y-4 p-5 md:p-6">
          <h2 className="font-display text-xl">Your account</h2>
          <Field label="Name"><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
          <Field label="Email"><Input value={user.email} disabled /></Field>
          <Button onClick={() => save()}>Save</Button>
          {note("you")}
          <p className="text-base text-ink-3">{user.usage.used} of {user.usage.limit} reviews used in the last 30 days (free beta).</p>
        </Card>
        <Card className="space-y-4 p-5 md:p-6">
          <h2 className="font-display text-xl">Personal writing profile</h2>
          <p className="text-base text-ink-2">Built only from your own reviews, only with your consent, visible only to you, and never used to train shared models.</p>
          <label className="flex cursor-pointer items-center gap-3 text-base"><input type="checkbox" checked={user.profile_consent} onChange={(e) => consent(e.target.checked)} /> Allow MARGIN to build my writing profile</label>
          {user.profile_consent && p && (
            <div className="space-y-3 rounded-xl bg-paper-2/60 p-4 text-base">
              <p>Based on {p.reviews_analysed} {p.reviews_analysed === 1 ? "review" : "reviews"}{p.avg_sentence_length ? `, with ${p.avg_sentence_length} words in an average sentence` : ""}.</p>
              {p.recurring_phrases?.length > 0 && <p><span className="font-semibold">Recurring phrases:</span> {p.recurring_phrases.map((x: any) => x.phrase).join(", ")}</p>}
              {p.frequently_repeated_words?.length > 0 && <p><span className="font-semibold">Words you often repeat:</span> {p.frequently_repeated_words.map((x: any) => x.word).join(", ")}</p>}
              {p.recurring_mechanics?.length > 0 && <p><span className="font-semibold">Recurring mechanics flags:</span> {p.recurring_mechanics.map((x: any) => `${x.issue} (${x.count})`).join(", ")}</p>}
              {p.dimensions_often_flagged?.length > 0 && <p><span className="font-semibold">Often flagged:</span> {p.dimensions_often_flagged.map((x: any) => x.dimension).join(", ")}</p>}
              <p className="text-sm text-ink-3">{p.note}</p>
            </div>)}
          {user.profile_consent && <Button variant="danger" size="sm" onClick={() => forget()}>Delete profile & withdraw consent</Button>}
          {note("profile")}
        </Card>
        <Card className="p-5 md:p-6"><form onSubmit={changePassword} className="space-y-4">
          <h2 className="font-display text-xl">Password</h2>
          <Field label="Current password"><Input type="password" required autoComplete="current-password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} /></Field>
          <Field label="New password" hint="At least 10 characters with letters and numbers."><Input type="password" required minLength={10} autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></Field>
          <Button type="submit" variant="outline">Change password</Button>
          {note("password")}
        </form></Card></div>
        <Card className="grid gap-6 p-5 md:p-6 lg:col-span-2 lg:grid-cols-2">
          <div className="space-y-4">
            <h2 className="font-display text-xl">Your data</h2>
            <Button variant="outline" onClick={() => exportData()}><Download size={20} /> Export everything (JSON)</Button>
            {note("data")}
          </div>
          <div className="border-t border-rule pt-5 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-1">
            <p className="text-base font-semibold text-margin">Delete account</p>
            <p className="mt-1 text-base text-ink-2">Permanently deletes your essays, versions, reviews, projects and profile.</p>
            <form onSubmit={leave} className="mb-3 mt-3 flex gap-2"><Input type="password" required autoComplete="current-password" placeholder="Confirm password" value={del} onChange={(e) => setDel(e.target.value)} />
              <Button type="submit" variant="danger">Delete</Button></form>
            {note("leave")}
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
