"use client";
import { BookOpen, FileText, FolderKanban, GraduationCap, LayoutDashboard, Library, LogOut, Menu, Settings, Shield, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as React from "react";
import { cn } from "@/lib/api";
import { useRequireAuth } from "./auth";
import { Spinner } from "./ui";

export function Logo({ className }: { className?: string }) {
  return (
    <Link href="/" className={cn("group inline-flex items-baseline gap-1.5 font-display text-xl tracking-tight", className)}>
      <span className="relative">MARGIN<span className="absolute -right-2 top-0 h-full w-px bg-margin transition-all group-hover:-right-3" /></span>
      <span className="ml-2 text-xs font-sans font-semibold tracking-[.2em] text-margin">AI</span>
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

export function AppShell({ children, admin = false, wide = false }: { children: React.ReactNode; admin?: boolean; wide?: boolean }) {
  const { user, loading, logout } = useRequireAuth({ admin });
  const path = usePathname();
  const [open, setOpen] = React.useState(false);
  if (loading || !user || (admin && user.role !== "admin")) {
    return <div className="flex min-h-screen items-center justify-center text-ink-3"><Spinner /></div>;
  }
  const nav = (
    <nav className="flex flex-col gap-0.5">
      {NAV.map(({ href, label, icon: I }) => (
        <Link key={href} href={href} onClick={() => setOpen(false)}
          className={cn("focus-ring flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition", path.startsWith(href) ? "bg-ink text-paper" : "text-ink-2 hover:bg-paper-2 hover:text-ink")}>
          <I size={16} strokeWidth={1.75} /> {label}
        </Link>
      ))}
      {user.role === "admin" && (
        <div className="mt-6">
          <p className="mb-2 flex items-center gap-2 px-3 text-[10px] font-semibold uppercase tracking-[.2em] text-margin"><Shield size={12} /> Administration</p>
          {ADMIN_NAV.map(([href, label]) => (
            <Link key={href} href={href} onClick={() => setOpen(false)}
              className={cn("block rounded-lg px-3 py-1.5 text-[13px]", path === href || (href !== "/admin" && path.startsWith(href)) ? "bg-paper-2 font-medium text-ink" : "text-ink-2 hover:text-ink")}>{label}</Link>
          ))}
        </div>
      )}
    </nav>
  );
  return (
    <div className="min-h-screen md:grid md:grid-cols-[240px_1fr]">
      <aside className="sticky top-0 hidden h-screen flex-col border-r border-rule bg-paper/80 px-4 py-6 backdrop-blur md:flex">
        <Logo className="mb-8 px-3" />
        <div className="flex-1 overflow-y-auto">{nav}</div>
        <div className="mt-4 border-t border-rule pt-4 px-3 text-xs text-ink-3">
          <p className="truncate font-medium text-ink-2">{user.name || user.email}</p>
          <p className="mt-0.5">Free beta · {user.usage.remaining}/{user.usage.limit} reviews left</p>
          <button onClick={logout} className="mt-3 inline-flex items-center gap-1.5 hover:text-margin"><LogOut size={13} /> Sign out</button>
        </div>
      </aside>
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-rule bg-paper/90 px-4 py-3 backdrop-blur md:hidden">
        <Logo />
        <button aria-label="Open menu" onClick={() => setOpen(true)} className="focus-ring rounded-md p-2"><Menu size={20} /></button>
      </header>
      {open && (
        <div className="fixed inset-0 z-40 bg-ink/30 md:hidden" onClick={() => setOpen(false)}>
          <div className="h-full w-72 overflow-y-auto bg-paper p-5" onClick={(e) => e.stopPropagation()}>
            <div className="mb-6 flex items-center justify-between"><Logo /><button aria-label="Close menu" onClick={() => setOpen(false)}><X size={20} /></button></div>
            {nav}
            <button onClick={logout} className="mt-6 inline-flex items-center gap-1.5 px-3 text-sm text-ink-2"><LogOut size={14} /> Sign out</button>
          </div>
        </div>
      )}
      <main className={cn("px-4 py-8 md:px-10 md:py-10", wide ? "" : "mx-auto w-full max-w-6xl")}>{children}</main>
    </div>
  );
}
