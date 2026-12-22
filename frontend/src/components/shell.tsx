"use client";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, FileText, FolderKanban, GraduationCap, LayoutDashboard, Library, LogOut, Menu, Settings, Shield, X } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as React from "react";
import { cn } from "@/lib/api";
import { missing } from "./three/missing";
import { useAuth, useRequireAuth } from "./auth";
import { Button, Spinner, useLayer } from "./ui";

export const InkField = dynamic(() => import("./three/ink-field").catch(missing), { ssr: false });

export function Logo({ className }: { className?: string }) {
  return (
    <Link href="/" className={cn("group inline-flex items-center gap-2 font-display text-[1.35rem] font-extrabold tracking-[-.03em]", className)} aria-label="MARGIN AI home">
      <span className="relative">
        <span className="relative z-10">margin</span>
        <span className="absolute -inset-x-1 bottom-[.12em] z-0 h-[.42em] origin-left rounded-sm bg-hi/90 transition-transform duration-500 group-hover:scale-x-[1.12]" />
      </span>{" "}
      <span className="rounded-md border border-hi/50 px-1.5 py-px text-[10px] font-bold tracking-normal text-hi">AI</span>
    </Link>
  );
}

/* Each destination has its own highlighter colour, used for its dot and its active pill. */
const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, color: "#ffe14d" },
  { href: "/essays", label: "Essays", icon: FileText, color: "#ff6fae" },
  { href: "/projects", label: "Applications", icon: FolderKanban, color: "#7cc4ff" },
  { href: "/academy", label: "Academy", icon: GraduationCap, color: "#5fe8b5" },
  { href: "/library", label: "Library", icon: Library, color: "#ffa34d" },
];
const ADMIN_NAV = [
  ["/admin/supply", "Send files"], ["/admin", "Overview"], ["/admin/knowledge", "Knowledge base"], ["/admin/principles", "Principle Cards"], ["/admin/examples", "Example essays"],
  ["/admin/academy", "Academy content"], ["/admin/models", "AI model"], ["/admin/users", "Users & quotas"], ["/admin/settings", "Settings & flags"],
  ["/admin/quality", "Review quality"], ["/admin/dataset", "Annotation dataset"], ["/admin/errors", "Errors"],
];

function useOutside(open: boolean, close: () => void) {
  const ref = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => {
    if (!open) return;
    const h = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) close(); };
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    document.addEventListener("mousedown", h); document.addEventListener("keydown", k);
    return () => { document.removeEventListener("mousedown", h); document.removeEventListener("keydown", k); };
  }, [open, close]);
  return ref;
}

function NavPill({ item, on, onClick, idp }: { item: (typeof NAV)[number]; on: boolean; onClick?: () => void; idp: string }) {
  const I = item.icon;
  return (
    <Link href={item.href} onClick={onClick} aria-current={on ? "page" : undefined}
      className={cn("focus-ring group relative flex items-center gap-2 rounded-full px-3.5 py-2 text-sm font-semibold transition-colors", on ? "text-ink" : "text-ink-2 hover:text-ink")}>
      {on && <motion.span layoutId={`nav-${idp}`} className="absolute inset-0 rounded-full border" transition={{ type: "spring", stiffness: 420, damping: 34 }}
        style={{ background: `${item.color}22`, borderColor: `${item.color}66`}} />}
      <span className="relative flex items-center gap-2">
        <I size={15} strokeWidth={2.2} className="transition-transform group-hover:-rotate-6 group-hover:scale-110" style={{ color: on ? item.color : undefined }} />
        {item.label}
      </span>
    </Link>
  );
}

function UsageRing({ used, limit }: { used: number; limit: number }) {
  const r = 15, c = 2 * Math.PI * r, pct = limit ? used / limit : 0;
  const color = pct > 0.85 ? "#ff6fae" : pct > 0.6 ? "#ffa34d" : "#5fe8b5";
  return (
    <svg viewBox="0 0 36 36" className="absolute inset-0 -rotate-90" aria-hidden>
      <circle cx="18" cy="18" r={r} fill="none" stroke="#2c3672" strokeWidth="2.5" />
      <motion.circle cx="18" cy="18" r={r} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeDasharray={c}
        initial={{ strokeDashoffset: c }} animate={{ strokeDashoffset: c * (1 - pct) }} transition={{ duration: 1.2, ease: [0.2, 0.8, 0.2, 1] }} />
    </svg>
  );
}

function AdminMenu({ path }: { path: string }) {
  const [open, setOpen] = React.useState(false);
  const ref = useOutside(open, () => setOpen(false));
  const on = path.startsWith("/admin");
  return (
    <div ref={ref} className="relative">
      <button onClick={() => setOpen(!open)} aria-expanded={open} aria-haspopup="menu"
        className={cn("focus-ring group relative flex items-center gap-2 rounded-full px-3.5 py-2 text-sm font-semibold transition-colors", on ? "text-ink" : "text-ink-2 hover:text-ink")}>
        {on && <motion.span layoutId="nav-top" className="absolute inset-0 rounded-full border border-margin/60 bg-margin/15" />}
        <span className="relative flex items-center gap-2"><Shield size={14} className="text-margin" /> Admin
          <motion.span animate={{ rotate: open ? 180 : 0 }}><ChevronDown size={14} /></motion.span></span>
      </button>
      <AnimatePresence>
        {open && (
          <motion.div role="menu" initial={{ opacity: 0, y: -8, scale: 0.96 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -8, scale: 0.96 }} transition={{ duration: 0.18 }}
            className="absolute right-0 top-full z-50 mt-3 grid w-[420px] grid-cols-2 gap-1 rounded-3xl border border-rule/80 bg-paper/95 p-2 shadow-2xl">
            {ADMIN_NAV.map(([href, label], i) => {
              const act = path === href || (href !== "/admin" && path.startsWith(href));
              return (
                <motion.div key={href} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.02 }}>
                  <Link href={href} role="menuitem" onClick={() => setOpen(false)}
                    className={cn("group flex items-center gap-2.5 rounded-2xl px-3 py-2 text-[13px] transition", act ? "bg-margin/15 font-semibold text-ink" : "text-ink-2 hover:bg-paper-2 hover:text-ink")}>
                    {label}
                  </Link>
                </motion.div>);
            })}
          </motion.div>)}
      </AnimatePresence>
    </div>
  );
}

function UserMenu({ user, logout }: { user: any; logout: () => void }) {
  const [open, setOpen] = React.useState(false);
  const ref = useOutside(open, () => setOpen(false));
  const used = user.usage.limit - user.usage.remaining;
  const initial = (user.name || user.email || "?").trim()[0]?.toUpperCase();
  return (
    <div ref={ref} className="relative">
      <button onClick={() => setOpen(!open)} aria-expanded={open} aria-haspopup="menu" aria-label="Account menu"
        className="focus-ring group relative flex h-11 w-11 items-center justify-center rounded-full transition-transform hover:scale-105 active:scale-95">
        <UsageRing used={used} limit={user.usage.limit} />
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-paper-2 font-display text-sm font-extrabold text-ink transition-colors group-hover:bg-hi group-hover:text-paper">{initial}</span>
      </button>
      <AnimatePresence>
        {open && (
          <motion.div role="menu" initial={{ opacity: 0, y: -8, scale: 0.96 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -8, scale: 0.96 }} transition={{ duration: 0.18 }}
            className="absolute right-0 top-full z-50 mt-3 w-72 rounded-3xl border border-rule/80 bg-paper/95 p-4 shadow-2xl">
            <p className="truncate font-semibold text-ink">{user.name || user.email}</p>
            <p className="truncate text-xs text-ink-3">{user.email}</p>
            <div className="mt-4 rounded-2xl bg-paper-2/60 p-3">
              <p className="flex justify-between text-xs text-ink-2"><span>Reviews this month</span><span className="font-bold tabular-nums text-ink">{used} of {user.usage.limit}</span></p>
              <div className="mt-2 flex flex-wrap gap-[5px]">
                {Array.from({ length: Math.min(user.usage.limit, 40) }, (_, i) => (
                  <motion.span key={i} initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ delay: i * 0.012, type: "spring", stiffness: 500, damping: 20 }}
                    className="h-3 w-1.5 rounded-sm" style={{ background: i < used ? "#ffe14d" : "#2c3672" }} />))}
              </div>
              <p className="mt-2 text-[11px] text-ink-3">Free beta. Each bar is one review.</p>
            </div>
            <Link href="/settings" onClick={() => setOpen(false)} role="menuitem" className="group mt-3 flex items-center gap-2.5 rounded-xl px-2 py-2 text-sm text-ink-2 transition hover:bg-paper-2 hover:text-ink">
              <Settings size={15} className="transition-transform group-hover:rotate-45" /> Settings</Link>
            <button onClick={logout} role="menuitem" className="flex w-full items-center gap-2.5 rounded-xl px-2 py-2 text-sm text-ink-2 transition hover:bg-margin-soft hover:text-margin">
              <LogOut size={15} /> Sign out</button>
          </motion.div>)}
      </AnimatePresence>
    </div>
  );
}

/** The bar at the top: clear at the start of a page, solid as soon as something is scrolled under it. */
function Bar({ children }: { children: React.ReactNode }) {
  const [scrolled, setScrolled] = React.useState(false);
  React.useEffect(() => {
    const f = () => setScrolled(window.scrollY > 8);
    f(); window.addEventListener("scroll", f, { passive: true });
    return () => window.removeEventListener("scroll", f);
  }, []);
  return (
    <motion.header initial={{ y: -30, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }} className="no-print sticky top-0 z-40 px-3 pt-3 md:px-6">
      <div className={cn("mx-auto flex max-w-[1440px] items-center justify-between gap-3 rounded-full border px-3 py-1.5 transition-all duration-300 md:pl-6",
        scrolled ? "bg-paper/95 border-rule/80" : "border-transparent")}>{children}</div>
    </motion.header>);
}

/** Where a visitor can go from a page that everyone may read. */
export function Visitor() {
  const { user } = useAuth();
  if (process.env.NEXT_PUBLIC_PREVIEW === "1") return <span className="rounded-full border border-hi/50 px-3 py-1.5 text-xs font-semibold text-hi">Preview</span>;
  return user ? <Button asChild size="sm"><Link href="/dashboard">Open workspace</Link></Button> : (<>
    <Link href="/login" className="whitespace-nowrap px-3 py-2 text-ink-2 transition hover:text-ink">Sign in</Link>
    <Button asChild size="sm"><Link href="/register">Join the free beta</Link></Button></>);
}

export function PublicShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen">
      <InkField />
      <Bar><Logo className="pl-2 md:pl-0" /><nav className="flex items-center gap-2 text-sm"><Visitor /></nav></Bar>
      <main className="mx-auto w-full max-w-[1500px] px-4 pb-12 pt-8 md:px-10 md:pt-10">{children}</main>
    </div>);
}

export function AppShell({ children, admin = false, wide = false }: { children: React.ReactNode; admin?: boolean; wide?: boolean }) {
  const { user, loading, logout } = useRequireAuth({ admin });
  const path = usePathname();
  const [open, setOpen] = React.useState(false);
  const menu = useLayer(open, () => setOpen(false));
  if (loading || !user || (admin && user.role !== "admin")) {
    return <div className="flex min-h-screen items-center justify-center text-ink-3"><InkField /><Spinner /></div>;
  }
  return (
    <div className="min-h-screen">
      <InkField />
      <Bar>
        <Logo />
        <nav className="hidden items-center gap-0.5 rounded-full border border-rule/60 bg-paper/65 p-1 lg:flex" aria-label="Main">
          {NAV.map((n) => <NavPill key={n.href} item={n} on={path.startsWith(n.href)} idp="top" />)}
          {user.role === "admin" && <AdminMenu path={path} />}
        </nav>
        <div className="flex items-center gap-1">
          <div className="hidden lg:block"><UserMenu user={user} logout={logout} /></div>
          <button aria-label="Open menu" onClick={() => setOpen(true)} className="focus-ring rounded-full p-2.5 text-ink transition hover:bg-paper-2 lg:hidden"><Menu size={20} /></button>
        </div>
      </Bar>

      <AnimatePresence>
        {open && (
          <motion.div className="fixed inset-0 z-50 bg-black/70 lg:hidden" onClick={() => setOpen(false)} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <motion.div ref={menu} role="dialog" aria-modal="true" aria-label="Menu" tabIndex={-1} className="absolute inset-x-3 top-3 outline-none max-h-[calc(100vh-1.5rem)] overflow-y-auto rounded-[2rem] border border-rule bg-paper p-5" onClick={(e) => e.stopPropagation()}
              initial={{ y: -40, opacity: 0, scale: 0.97 }} animate={{ y: 0, opacity: 1, scale: 1 }} exit={{ y: -40, opacity: 0, scale: 0.97 }} transition={{ type: "spring", stiffness: 380, damping: 32 }}>
              <div className="mb-5 flex items-center justify-between"><Logo /><button aria-label="Close menu" onClick={() => setOpen(false)} className="focus-ring rounded-full p-2 hover:bg-paper-2"><X size={20} /></button></div>
              <nav className="grid gap-1" aria-label="Main">
                {[...NAV, { href: "/settings", label: "Settings", icon: Settings, color: "#b9a6ff" }].map((n, i) => (
                  <motion.div key={n.href} initial={{ opacity: 0, x: -12 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.04 * i }}>
                    <NavPill item={n} on={path.startsWith(n.href)} onClick={() => setOpen(false)} idp="drawer" />
                  </motion.div>))}
              </nav>
              {user.role === "admin" && (
                <div className="mt-5 border-t border-rule pt-4">
                  <p className="mb-2 flex items-center gap-2 px-2 text-xs font-semibold text-margin"><Shield size={13} /> Administration</p>
                  <div className="grid grid-cols-2 gap-1">{ADMIN_NAV.map(([href, label]) => (
                    <Link key={href} href={href} onClick={() => setOpen(false)} className={cn("group flex items-center gap-2 rounded-xl px-2 py-1.5 text-[13px]", path === href ? "bg-margin/15 text-ink" : "text-ink-2")}>
                      {label}</Link>))}</div>
                </div>)}
              <div className="mt-5 flex items-center justify-between border-t border-rule pt-4 text-sm">
                <span className="text-ink-2">{user.usage.limit - user.usage.remaining} of {user.usage.limit} reviews used</span>
                <button onClick={logout} className="inline-flex items-center gap-1.5 text-ink-2 hover:text-margin"><LogOut size={14} /> Sign out</button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <motion.main key={path} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }}
        className={cn("min-w-0 px-4 pb-12 pt-8 md:px-10 md:pt-10", wide ? "mx-auto w-full max-w-[1500px]" : "mx-auto w-full max-w-6xl")}>{children}</motion.main>
    </div>
  );
}
