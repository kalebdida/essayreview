"use client";
import { useFetch } from "@/components/auth";
import { AppShell } from "@/components/shell";
import { Badge, Input, PageHeader, Select, Spinner } from "@/components/ui";
import { api, fmtDate } from "@/lib/api";

export default function Users() {
  const { data, reload } = useFetch<any[]>("/admin/users");
  const patch = async (id: number, body: any) => { try { await api(`/admin/users/${id}`, { method: "PATCH", json: body }); } catch (e: any) { alert(e.message); } reload(); };
  return (
    <AppShell admin>
      <PageHeader eyebrow="Administration" title="Users & quotas">Per-user quota overrides the global default. Leave blank to use the default.</PageHeader>
      {!data ? <Spinner /> : (
        <div className="overflow-x-auto rounded-2xl border border-rule bg-card"><table className="w-full text-sm">
          <thead className="text-left text-xs uppercase tracking-wider text-ink-3"><tr><th className="px-4 py-3">User</th><th>Role</th><th>Essays</th><th>Reviews (30d)</th><th>Quota override</th><th>Active</th><th>Joined</th></tr></thead>
          <tbody>{data.map((u) => (
            <tr key={u.id} className="border-t border-rule">
              <td className="px-4 py-3"><p className="font-medium">{u.name || "—"}</p><p className="text-xs text-ink-3">{u.email}</p></td>
              <td><Select className="h-8 w-28" value={u.role} onChange={(e) => patch(u.id, { role: e.target.value })}><option>student</option><option>admin</option></Select></td>
              <td>{u.essays}</td><td>{u.usage.used}/{u.usage.limit}</td>
              <td><Input className="h-8 w-20" type="number" defaultValue={u.review_quota ?? ""} placeholder="default" onBlur={(e) => patch(u.id, e.target.value === "" ? { clear_quota: true } : { review_quota: Number(e.target.value) })} /></td>
              <td><button onClick={() => patch(u.id, { is_active: !u.is_active })}><Badge tone={u.is_active ? "green" : "red"}>{u.is_active ? "active" : "disabled"}</Badge></button></td>
              <td className="text-xs text-ink-3">{fmtDate(u.created_at)}</td>
            </tr>))}</tbody></table></div>)}
    </AppShell>
  );
}
