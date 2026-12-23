"use client";
import { motion } from "framer-motion";
import { useFetch } from "@/components/auth";
import { useSome } from "@/components/browse";
import { ShareLink, usePeople } from "@/components/invite";
import Link from "@/components/link";
import { AppShell } from "@/components/shell";
import { PageHeader, Spinner } from "@/components/ui";
import { Steps } from "@/components/welcome";
import { api, fmtDate } from "@/lib/api";

const some = (n: number, what: string) => `${n || "no"} ${what}${n === 1 ? "" : "s"}`;

export default function Invite() {
  const people = usePeople(), few = useSome(people ?? [], 6);
  const { data: flags, setData } = useFetch<{ key: string; enabled: boolean }[]>("/admin/flags"), open = flags?.find((f) => f.key === "registration_open")?.enabled;
  const { data: entry } = useFetch<{ invite_required: boolean }>("/auth/config");
  const change = async (on: boolean) => {
    const put = (v: boolean) => setData((all) => all && all.map((f) => (f.key === "registration_open" ? { ...f, enabled: v } : f)));
    put(on); try { await api("/admin/flags/registration_open", { method: "PUT", json: { enabled: on } }); } catch (e) { put(!on); throw e; }
  };
  return (
    <AppShell admin>
      <PageHeader title="Invite testers">One link is all they need. It is the same for everybody, and it works on any phone or computer.</PageHeader>
      <div className="grid grid-cols-1 gap-x-14 gap-y-12 lg:grid-cols-[1.1fr_1fr]">
        <section><ShareLink className="rounded-3xl bg-card p-5 md:p-6" />
          {entry?.invite_required && <p className="mt-4 px-1 leading-relaxed text-ink-2"><span className="font-semibold text-ochre">Each of them needs a code as well,</span> because you asked for one. Make codes, or stop asking, under <Link href="/admin/settings" className="font-semibold text-hi underline-offset-4 hover:underline">Settings</Link>.</p>}
          {flags && <label className="mt-5 flex cursor-pointer items-start gap-4 px-1"><input type="checkbox" checked={!!open} onChange={(e) => change(e.target.checked)} />
            <span><span className="block font-semibold">New people can join</span><span className="block text-base leading-relaxed text-ink-2">Take the tick away once everyone you want is in. Those who have an account keep it.</span></span></label>}
        </section>
        <section className="lg:row-span-2"><h2 className="mb-6 font-display text-2xl font-bold">What they do</h2><Steps />
          <p className="mt-6 text-base text-ink-2">That is what the link shows them. <Link href="/join" className="font-semibold text-hi underline-offset-4 hover:underline">Open it yourself</Link></p></section>
        <section><h2 className="mb-2 font-display text-2xl font-bold">Who has joined</h2>
          {!people ? <Spinner /> : !people.length ? <p className="leading-relaxed text-ink-2">Nobody yet. Everyone who creates an account shows up here.</p> : (
            <ul>{few.some.map((p, i) => (
              <motion.li key={p.id} initial={{ opacity: 0, x: -24 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 * Math.min(i, 8), duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }} className="flex flex-wrap items-baseline justify-between gap-x-6 border-t border-rule/60 py-3.5 first:border-t-0">
                <span className="min-w-0"><span className="block truncate text-lg font-semibold">{p.name || p.email}</span>{p.name && <span className="block truncate text-base text-ink-3">{p.email}</span>}</span>
                <span className="text-base text-ink-3">joined {fmtDate(p.created_at)}, {some(p.essays, "essay")}, {some(p.usage.used, "review")}</span></motion.li>))}</ul>)}
          {few.more}
          {!!people?.length && <p className="mt-5 text-base text-ink-3">You see how many essays someone has, never what is in them. Allowances and new passwords are under <Link href="/admin/users" className="underline underline-offset-4 hover:text-ink">People</Link>.</p>}
        </section>
      </div>
    </AppShell>);
}
