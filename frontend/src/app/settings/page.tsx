"use client";
import { Download } from "lucide-react";
import * as React from "react";
import { useAuth, useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Button, Card, ErrorNote, Field, Input, PageHeader, Select } from "@/components/ui";
import { api } from "@/lib/api";

export default function Settings() {
  const { user, refresh } = useAuth();
  const { data: profile, reload } = useFetch<any>("/me/writing-profile");
  const [name, setName] = React.useState(user?.name || "");
  const [prefs, setPrefs] = React.useState<Record<string, string>>(user?.preferences || {});
  const [msg, setMsg] = React.useState<string | null>(null);
  const [pw, setPw] = React.useState({ current_password: "", new_password: "" });
  const [del, setDel] = React.useState("");
  const [err, setErr] = React.useState<string | null>(null);
  React.useEffect(() => { if (user) { setName(user.name); setPrefs(user.preferences || {}); } }, [user]);
  if (!user) return <AppShell><span /></AppShell>;
  const save = async () => { await api("/me", { method: "PATCH", json: { name, preferences: prefs } }); await refresh(); setMsg("Saved."); };
  const consent = async (v: boolean) => { await api("/me", { method: "PATCH", json: { profile_consent: v } }); await refresh(); reload(); };
  const exportData = async () => {
    const data = await api("/me/export"); const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "margin-ai-export.json"; a.click();
  };
  const p = profile?.data;
  return (
    <AppShell>
      <PageHeader eyebrow="Account" title="Settings" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="space-y-4 p-6">
          <h2 className="font-display text-xl">Profile & feedback preferences</h2>
          <Field label="Name"><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
          <Field label="Email"><Input value={user.email} disabled /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Tone"><Select value={prefs.tone || "balanced"} onChange={(e) => setPrefs({ ...prefs, tone: e.target.value })}><option value="gentle">Gentle</option><option value="balanced">Balanced</option><option value="direct">Direct</option></Select></Field>
            <Field label="Editing intensity"><Select value={prefs.editing_intensity || "moderate"} onChange={(e) => setPrefs({ ...prefs, editing_intensity: e.target.value })}><option value="light">Light</option><option value="moderate">Moderate</option><option value="thorough">Thorough</option></Select></Field>
          </div>
          {msg && <p className="text-sm text-sage">{msg}</p>}
          <Button onClick={save}>Save</Button>
          <p className="text-xs text-ink-3">Usage: {user.usage.used} of {user.usage.limit} reviews in the last 30 days (free beta).</p>
        </Card>
        <Card className="space-y-4 p-6">
          <h2 className="font-display text-xl">Personal writing profile</h2>
          <p className="text-sm text-ink-2">Built only from your own reviews, only with your consent, visible only to you, and never used to train shared models.</p>
          <label className="flex items-center gap-3 text-sm"><input type="checkbox" className="accent-[#b83a26]" checked={user.profile_consent} onChange={(e) => consent(e.target.checked)} /> Allow MARGIN to build my writing profile</label>
          {user.profile_consent && p && (
            <div className="space-y-3 rounded-xl bg-paper-2/60 p-4 text-sm">
              <p>Based on {p.reviews_analysed} review(s){p.avg_sentence_length ? ` · average sentence length ${p.avg_sentence_length} words` : ""}.</p>
              {p.recurring_phrases?.length > 0 && <p><span className="font-semibold">Recurring phrases:</span> {p.recurring_phrases.map((x: any) => x.phrase).join(", ")}</p>}
              {p.frequently_repeated_words?.length > 0 && <p><span className="font-semibold">Words you often repeat:</span> {p.frequently_repeated_words.map((x: any) => x.word).join(", ")}</p>}
              {p.recurring_mechanics?.length > 0 && <p><span className="font-semibold">Recurring mechanics flags:</span> {p.recurring_mechanics.map((x: any) => `${x.issue} (${x.count})`).join(", ")}</p>}
              {p.dimensions_often_flagged?.length > 0 && <p><span className="font-semibold">Often flagged:</span> {p.dimensions_often_flagged.map((x: any) => x.dimension).join(", ")}</p>}
              <p className="text-xs text-ink-3">{p.note}</p>
            </div>)}
          {user.profile_consent && <Button variant="danger" size="sm" onClick={async () => { await api("/me/writing-profile", { method: "DELETE" }); await refresh(); reload(); }}>Delete profile & withdraw consent</Button>}
        </Card>
        <Card className="space-y-4 p-6">
          <h2 className="font-display text-xl">Password</h2>
          <Field label="Current password"><Input type="password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} /></Field>
          <Field label="New password"><Input type="password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></Field>
          <Button variant="outline" onClick={async () => { try { await api("/auth/password", { method: "POST", json: pw }); setPw({ current_password: "", new_password: "" }); setErr(null); setMsg("Password changed."); } catch (e: any) { setErr(e.message); } }}>Change password</Button>
        </Card>
        <Card className="space-y-4 p-6">
          <h2 className="font-display text-xl">Your data</h2>
          <Button variant="outline" onClick={exportData}><Download size={15} /> Export everything (JSON)</Button>
          <div className="border-t border-rule pt-4">
            <p className="text-sm font-semibold text-margin">Delete account</p>
            <p className="mt-1 text-sm text-ink-2">Permanently deletes your essays, versions, reviews, projects and profile.</p>
            <div className="mt-3 flex gap-2"><Input type="password" placeholder="Confirm password" value={del} onChange={(e) => setDel(e.target.value)} />
              <Button variant="danger" onClick={async () => { if (!confirm("Delete your account permanently?")) return; try { await api("/me/delete-account", { method: "POST", json: { password: del } }); window.location.href = "/"; } catch (e: any) { setErr(e.message); } }}>Delete</Button></div>
          </div>
          <ErrorNote error={err} />
        </Card>
      </div>
    </AppShell>
  );
}
