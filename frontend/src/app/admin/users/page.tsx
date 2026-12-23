"use client";
import { Check, Copy } from "lucide-react";
import { motion } from "framer-motion";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { useSome } from "@/components/browse";
import Link from "@/components/link";
import { notice } from "@/components/notice";
import { Select } from "@/components/pick";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, Input, PageHeader, Spinner, WideTable } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";

export default function People() {
  const { data, reload, error } = useFetch<any[]>("/admin/users"), people = useSome(data || [], 12);
  const patch = async (id: number, body: any) => { try { await api(`/admin/users/${id}`, { method: "PATCH", json: body }); } catch (e: any) { notice("action", { text: e.message }); } reload(); };
  const [link, setLink] = React.useState<{ who: string; url: string; hours: number; copied?: boolean } | null>(null);
  const newPassword = async (u: any) => {
    try { const r = await api<any>(`/admin/users/${u.id}/password-link`, { method: "POST" }); setLink({ who: u.name || u.email, url: window.location.origin + r.path, hours: r.hours }); window.scrollTo({ top: 0, behavior: "smooth" }); } catch (e: any) { notice("action", { text: e.message }); }
  };
  const copy = async () => { try { await navigator.clipboard.writeText(link!.url); setLink({ ...link!, copied: true }); } catch { (document.getElementById("password-link") as HTMLInputElement | null)?.select(); } };
  return (
    <AppShell admin wide>
      <PageHeader title="People">Everybody has the same number of reviews in 30 days, which you choose in <Link href="/admin/settings" className="font-semibold text-hi underline-offset-4 hover:underline">Settings</Link>. Write another number beside a name to give somebody more, or fewer.</PageHeader>
      {link && <motion.div key={link.url} initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}><Card className="mb-8 space-y-4 p-6 md:p-7">
        <h2 className="font-display text-2xl font-bold">New password for {link.who}</h2>
        <p className="max-w-3xl text-lg leading-relaxed text-ink-2">Send them this link in a private message. It works once, within {link.hours} hours, and whoever opens it gets into this account. Until then the old password keeps working.</p>
        <div className="flex flex-wrap gap-3"><Input id="password-link" readOnly value={link.url} onFocus={(e) => e.target.select()} aria-label="Link for choosing a new password" className="min-w-0 flex-1" />
          <Button onClick={copy}>{link.copied ? <><Check size={21} /> Copied</> : <><Copy size={21} /> Copy link</>}</Button></div>
      </Card></motion.div>}
      {!data ? <Spinner error={error} /> : (
        <WideTable label="People">
          <thead><tr><th>Name</th><th>Role</th><th>Essays</th><th>Reviews in 30 days</th><th>Their own limit</th><th>Account</th><th>Joined</th><th>Forgot the password?</th></tr></thead>
          <tbody>{people.some.map((u) => (
            <tr key={u.id}>
              <td className="py-4"><p className="text-lg font-semibold leading-snug">{u.name || "No name"}</p><p className="text-base text-ink-3">{u.email}</p></td>
              <td><Select aria-label={`Role of ${u.email}`} className="min-w-32" value={u.role} onChange={(e) => patch(u.id, { role: e.target.value })}><option value="student">Student</option><option value="admin">Admin</option></Select></td>
              <td className="tabular-nums">{u.essays}</td><td className="tabular-nums">{u.usage.used} of {u.usage.limit}</td>
              <td><Input aria-label={`Reviews in 30 days for ${u.email}`} className="min-w-28" type="number" min={0} defaultValue={u.review_quota ?? ""} placeholder="the same" onBlur={(e) => { const v = e.target.value; if (v !== String(u.review_quota ?? "")) patch(u.id, v === "" ? { clear_quota: true } : { review_quota: Number(v) }); }} /></td>
              <td><button className="focus-ring flex min-h-11 items-center rounded-full transition hover:brightness-125" title={u.is_active ? "Block this account" : "Open this account again"} onClick={() => patch(u.id, { is_active: !u.is_active })}><Badge tone={u.is_active ? "green" : "red"} className="!text-base">{u.is_active ? "Active" : "Blocked"}</Badge></button></td>
              <td className="whitespace-nowrap text-ink-3">{fmtDate(u.created_at)}</td>
              <td><Button size="sm" className="whitespace-nowrap" variant="outline" disabled={!u.is_active} onClick={() => newPassword(u)}>Make a link</Button></td>
            </tr>))}</tbody></WideTable>)}
      {people.more}
    </AppShell>
  );
}
