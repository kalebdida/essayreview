"use client";
import { Check, Copy } from "lucide-react";
import { motion } from "framer-motion";
import * as React from "react";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Select } from "@/components/pick";
import { Badge, Button, Card, Input, PageHeader, Spinner, WideTable } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";
import { useSome } from "@/components/browse";
import { notice } from "@/components/notice";

export default function Users() {
  const { data, reload } = useFetch<any[]>("/admin/users"), people = useSome(data || [], 12);
  const patch = async (id: number, body: any) => { try { await api(`/admin/users/${id}`, { method: "PATCH", json: body }); } catch (e: any) { notice("action", { text: e.message }); } reload(); };
  const [link, setLink] = React.useState<{ who: string; url: string; hours: number; copied?: boolean } | null>(null);
  const newPassword = async (u: any) => {
    try { const r = await api<any>(`/admin/users/${u.id}/password-link`, { method: "POST" }); setLink({ who: u.name || u.email, url: window.location.origin + r.path, hours: r.hours }); window.scrollTo({ top: 0, behavior: "smooth" }); } catch (e: any) { notice("action", { text: e.message }); }
  };
  const copy = async () => { try { await navigator.clipboard.writeText(link!.url); setLink({ ...link!, copied: true }); } catch { (document.getElementById("password-link") as HTMLInputElement | null)?.select(); } };
  return (
    <AppShell admin wide>
      <PageHeader title="Users & quotas">Per-user quota overrides the global default. Leave blank to use the default.</PageHeader>
      {link && <motion.div key={link.url} initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}><Card className="mb-6 space-y-3 p-5">
        <h2 className="font-display text-xl font-bold">New password for {link.who}</h2>
        <p className="text-sm leading-relaxed text-ink-2">Send them this link in a private message. It works once, within {link.hours} hours, and whoever opens it gets into this account. Until then the old password keeps working.</p>
        <div className="flex flex-wrap gap-2"><Input id="password-link" readOnly value={link.url} onFocus={(e) => e.target.select()} aria-label="Link for choosing a new password" className="min-w-0 flex-1" />
          <Button onClick={copy}>{link.copied ? <><Check size={20} /> Copied</> : <><Copy size={20} /> Copy link</>}</Button></div>
      </Card></motion.div>}
      {!data ? <Spinner /> : (
        <WideTable label="Users">
          <thead className="text-left text-xs text-ink-3"><tr><th>User</th><th>Role</th><th>Essays</th><th>Reviews (30d)</th><th>Quota override</th><th>Active</th><th>Joined</th><th>Forgot password?</th></tr></thead>
          <tbody>{people.some.map((u) => (
            <tr key={u.id} className="border-t border-rule">
              <td className="py-3"><p className="font-medium">{u.name || "—"}</p><p className="text-xs text-ink-3">{u.email}</p></td>
              <td><Select aria-label={`Role of ${u.email}`} className="min-w-28" value={u.role} onChange={(e) => patch(u.id, { role: e.target.value })}><option>student</option><option>admin</option></Select></td>
              <td>{u.essays}</td><td>{u.usage.used}/{u.usage.limit}</td>
              <td><Input aria-label={`Reviews in 30 days for ${u.email}`} className="min-w-24" type="number" defaultValue={u.review_quota ?? ""} placeholder="default" onBlur={(e) => patch(u.id, e.target.value === "" ? { clear_quota: true } : { review_quota: Number(e.target.value) })} /></td>
              <td><button className="focus-ring rounded-full" title={u.is_active ? "Disable this account" : "Enable this account"} onClick={() => patch(u.id, { is_active: !u.is_active })}><Badge tone={u.is_active ? "green" : "red"}>{u.is_active ? "active" : "disabled"}</Badge></button></td>
              <td className="whitespace-nowrap text-xs text-ink-3">{fmtDate(u.created_at)}</td>
              <td><Button size="sm" className="whitespace-nowrap" variant="outline" disabled={!u.is_active} onClick={() => newPassword(u)}>Make a link</Button></td>
            </tr>))}</tbody></WideTable>)}
      {people.more}
    </AppShell>
  );
}
