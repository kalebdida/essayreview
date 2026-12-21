"use client";
import { AnimatePresence, motion } from "framer-motion";
import { FileText, FolderKanban, GraduationCap, LayoutDashboard, Library, LogOut, Menu, Settings, Shield, X } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as React from "react";
import { cn } from "@/lib/api";
import { useRequireAuth } from "./auth";
import { Spinner } from "./ui";

export const InkField = dynamic(() => import("./three/ink-field"), { ssr: false });

export function Logo({ className }: { className?: string }) {
  return (
    <Link href="/" className={cn("group inline-flex items-center gap-2 font-display text-[1.35rem] font-extrabold tracking-[-.03em]", className)} aria-label="MARGIN AI home">
      <span className="relative">
        <span className="relative z-10">margin</span>
        <span className="absolute -inset-x-1 bottom-[.12em] z-0 h-[.42em] origin-left scale-x-100 rounded-sm bg-hi/90 transition-transform duration-500 group-hover:scale-x-[1.12]" />
      </span>
      <span className="rounded-md border border-hi/50 px-1.5 py-px text-[10px] font-bold tracking-normal text-hi">AI</span>
    </Link>
  );
}

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/essays", label: "Essays", icon: FileText },
  { href: "/projects", label: "Applications", icon: FolderKanban },
  { href: "/academy", label: "Writing Academy", icon: GraduationCap },
  { href: "/library", label: "Library", icon: Library },
  { href: "/settings", label: "Settings", icon: Settings },
];
const ADMIN_NAV = [
  ["/admin", "Overview"], ["/admin/knowledge", "Knowledge base"], ["/admin/principles", "Principle Cards"], ["/admin/examples", "Example essays"],
  ["/admin/academy", "Academy content"], ["/admin/models", "Local AI & models"], ["/admin/users", "Users & quotas"], ["/admin/settings", "Settings & flags"],
  ["/admin/quality", "Review quality"], ["/admin/dataset", "Annotation dataset"], ["/admin/errors", "Errors"],
];

function Nav({ path, admin, onNavigate, idp }: { path: string; admin: boolean; onNavigate: () => void; idp: string }) {
  return (
    <nav className="flex flex-col gap-0.5">
      {NAV.map(({ href, label, icon: I }) => {
        const on = path.startsWith(href);
        return (
          <Link key={href} href={href} onClick={onNavigate}
            className={cn("focus-ring group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors", on ? "text-paper" : "text-ink-2 hover:text-ink")}>
            {on && <motion.span layoutId={`nav-pill-${idp}`} className="absolute inset-0 rounded-xl bg-hi shadow-[0_8px_24px_-10px_rgb(255_225_77/.7)]" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
            {!on && <span className="absolute inset-0 rounded-xl bg-paper-2/0 transition group-hover:bg-paper-2/70" />}
            <I size={17} strokeWidth={2} className="relative transition-transform group-hover:scale-110" /> <span className="relative">{label}</span>
          </Link>
        );
      })}
      {admin && (
        <div className="mt-7">
          <p className="mb-2 flex items-center gap-2 px-3 text-xs font-semibold text-margin"><Shield size={13} /> Administration</p>
          {ADMIN_NAV.map(([href, label]) => {
            const on = path === href || (href !== "/admin" && path.startsWith(href));
            return (
              <Link key={href} href={href} onClick={onNavigate} className={cn("relative block rounded-lg px-3 py-1.5 text-[13px] transition-colors", on ? "font-semibold text-ink" : "text-ink-3 hover:text-ink")}>
                {on && <motion.span layoutId={`admin-pill-${idp}`} className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-full bg-margin" />}
                {label}
              </Link>
            );
          })}
        </div>
      )}
    </nav>
  );
}

export function AppShell({ children, admin = false, wide = false }: { children: React.ReactNode; admin?: boolean; wide?: boolean }) {
  const { user, loading, logout } = useRequireAuth({ admin });
  const path = usePathname();
  const [open, setOpen] = React.useState(false);
  if (loading || !user || (admin && user.role !== "admin")) {
    return <div className="flex min-h-screen items-center justify-center text-ink-3"><InkField /><Spinner /></div>;
  }
  const usedPct = user.usage.limit ? 1 - user.usage.remaining / user.usage.limit : 0;
  return (
    <div className="min-h-screen md:grid md:grid-cols-[256px_1fr]">
      <InkField />
      <aside className="glass sticky top-0 hidden h-screen flex-col border-r border-rule/70 px-4 py-6 md:flex">
        <Logo className="mb-9 px-3" />
        <div className="flex-1 overflow-y-auto pr-1"><Nav path={path} admin={user.role === "admin"} onNavigate={() => {}} idp="side" /></div>
        <div className="mt-4 rounded-2xl border border-rule/70 bg-paper/50 p-4 text-xs text-ink-3">
          <p className="truncate text-sm font-semibold text-ink">{user.name || user.email}</p>
          <p className="mt-2 flex justify-between"><span>Reviews this month</span><span className="tabular-nums text-ink-2">{user.usage.limit - user.usage.remaining}/{user.usage.limit}</span></p>
          <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-paper-2">
            <motion.div className="h-full rounded-full bg-hi" initial={{ width: 0 }} animate={{ width: `${usedPct * 100}%` }} transition={{ duration: 1, ease: [0.2, 0.8, 0.2, 1] }} />
          </div>
          <button onClick={logout} className="mt-3 inline-flex items-center gap-1.5 transition hover:text-margin"><LogOut size={13} /> Sign out</button>
        </div>
      </aside>
      <header className="glass sticky top-0 z-30 flex items-center justify-between border-b border-rule/70 px-4 py-3 md:hidden">
        <Logo />
        <button aria-label="Open menu" onClick={() => setOpen(true)} className="focus-ring rounded-lg p-2 text-ink"><Menu size={20} /></button>
      </header>
      <AnimatePresence>
        {open && (
          <motion.div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm md:hidden" onClick={() => setOpen(false)} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <motion.div className="h-full w-72 overflow-y-auto border-r border-rule bg-paper p-5" onClick={(e) => e.stopPropagation()}
              initial={{ x: -300 }} animate={{ x: 0 }} exit={{ x: -300 }} transition={{ type: "spring", stiffness: 380, damping: 36 }}>
              <div className="mb-6 flex items-center justify-between"><Logo /><button aria-label="Close menu" onClick={() => setOpen(false)}><X size={20} /></button></div>
              <Nav path={path} admin={user.role === "admin"} onNavigate={() => setOpen(false)} idp="drawer" />
              <button onClick={logout} className="mt-6 inline-flex items-center gap-1.5 px-3 text-sm text-ink-2"><LogOut size={14} /> Sign out</button>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
      <motion.main key={path} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }}
        className={cn("min-w-0 px-4 py-8 md:px-10 md:py-12", wide ? "" : "mx-auto w-full max-w-6xl")}>{children}</motion.main>
    </div>
  );
}
