"use client";
import { AnimatePresence, motion, useMotionValueEvent, useScroll } from "framer-motion";
import { ArrowLeft, ChevronDown, FileText, FolderKanban, GraduationCap, LayoutDashboard, Library, LogOut, Menu, PenLine, Settings, Shield, UserPlus } from "lucide-react";
import dynamic from "next/dynamic";
import { usePathname } from "next/navigation";
import * as React from "react";
import Link, { useGoing } from "@/components/link";
import { cn } from "@/lib/api";
import { useCalm } from "@/lib/calm";
import { arrive, begin, popped } from "@/lib/place";
import { essay, inside, travelled, up } from "@/lib/ways";
import { Sheet } from "./sheet";
import { Alive } from "./alive";
import { missing } from "./three/missing";
import { type User, useAuth, useRequireAuth } from "./auth";
import { Button, Spinner } from "./ui";

const InkField = dynamic(() => import("./three/ink-field").catch(missing), { ssr: false });
const PREVIEW = process.env.NEXT_PUBLIC_PREVIEW === "1";

/** The way back at the top of a page. On a phone it stands in the bar already. */
export function Back({ href, children, phone }: { href: string; children: React.ReactNode; /** Leads somewhere else than the arrow in the bar */ phone?: boolean }) {
  return <Link href={href} transitionTypes={["back"]} className={cn("no-print focus-ring mb-5 inline-flex min-h-11 items-center gap-2 rounded-lg text-base font-medium text-ink-2 transition-[color,translate] hover:-translate-x-1 hover:text-ink", !phone && "max-lg:hidden")}><ArrowLeft size={21} /> {children}</Link>;
}

/** The ink behind every page. There is one, and it flows on while the pages change. */
export function Backdrop() {
  const path = usePathname();
  const tint = path.startsWith("/admin") ? "#ff6fae" : NAV.find((n) => path.startsWith(n.href))?.color ?? (path.startsWith("/reviews") ? "#ff6fae" : "#ffe14d");
  return <><Alive /><InkField intensity={/^\/(welcome|join)?$/.test(path) ? 1.35 : 1} tint={tint} /></>;
}

export function Logo({ className }: { className?: string }) {
  const { user } = useAuth();
  return (
    <Link href={user?.onboarded ? "/dashboard" : "/"} className={cn("group inline-flex min-h-11 items-center gap-2 font-display text-[1.35rem] font-extrabold tracking-[-.03em]", className)} aria-label="MARGIN AI home">
      <span className="relative">
        <span className="relative z-10">margin</span>
        <span className="absolute -inset-x-1 bottom-[.12em] z-0 h-[.42em] origin-left rounded-sm bg-hi/90 transition-transform duration-500 group-hover:scale-x-[1.12]" />
      </span>{" "}
      <span className="rounded-md border border-hi/50 px-1.5 py-px text-xs font-bold tracking-normal text-hi">AI</span>
    </Link>
  );
}

const WAYS = { forward: "page-forward", back: "page-back", right: "page-right", left: "page-left", still: "none", default: "page-fade" };
/** A whole page. It leaves and arrives like a sheet of paper, in the direction that lib/ways.ts gives. */
export function Page({ children }: { children: React.ReactNode }) {
  return <React.ViewTransition enter={WAYS} exit={WAYS} default="none">{children}</React.ViewTransition>;
}

/* Each destination has its own highlighter colour. */
const NAV = [
  { href: "/dashboard", label: "Desk", icon: LayoutDashboard, color: "#cfd6ff" },
  { href: "/write", label: "Write", icon: PenLine, color: "#ffe14d" },
  { href: "/essays", label: "Essays", icon: FileText, color: "#ff6fae" },
  { href: "/projects", label: "Applications", icon: FolderKanban, color: "#7cc4ff" },
  { href: "/academy", label: "Academy", icon: GraduationCap, color: "#5fe8b5" },
  { href: "/library", label: "Library", icon: Library, color: "#ffa34d" },
];
const SETTINGS = { href: "/settings", label: "Settings", icon: Settings, color: "#b9a6ff" };
const INVITE = { href: "/invite", label: "Invite testers", icon: UserPlus, color: "#ffe14d" };
const ADMIN_NAV = [
  ["/admin/supply", "Send files"], ["/admin", "Overview"], ["/admin/knowledge", "Knowledge base"], ["/admin/principles", "Principles"], ["/admin/examples", "Example essays"],
  ["/admin/academy", "Academy content"], ["/admin/models", "AI model"], ["/admin/users", "People"], ["/admin/settings", "Site settings"],
  ["/admin/quality", "Review quality"], ["/admin/dataset", "Judged by people"], ["/admin/errors", "Errors"],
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

function NavPill({ item, on }: { item: (typeof NAV)[number]; on: boolean }) {
  const I = item.icon;
  return (
    <Link href={item.href} aria-current={on ? "page" : undefined}
      className={cn("focus-ring group relative flex items-center gap-2 rounded-full px-3 py-2 text-sm font-semibold transition-colors xl:px-3.5", on ? "text-ink" : "text-ink-2 hover:text-ink")}>
      {on && <motion.span layoutId="nav-top" className="absolute inset-0 rounded-full border" transition={{ type: "spring", stiffness: 420, damping: 34 }}
        style={{ background: `${item.color}22`, borderColor: `${item.color}66`}} />}
      <span className="relative flex items-center gap-2">
        <I size={20} strokeWidth={2.2} className="transition-transform group-hover:-rotate-6 group-hover:scale-110 max-xl:hidden" style={{ color: on ? item.color : undefined }} />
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
        <span className="relative flex items-center gap-2"><Shield size={19} className="text-margin" /> Admin
          <motion.span animate={{ rotate: open ? 180 : 0 }}><ChevronDown size={19} /></motion.span></span>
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
                    className={cn("group flex items-center gap-2.5 rounded-2xl px-3 py-2 text-sm transition", act ? "bg-margin/15 font-semibold text-ink" : "text-ink-2 hover:bg-paper-2 hover:text-ink")}>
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
              <p className="mt-2 text-xs text-ink-3">Free beta. Each bar is one review.</p>
            </div>
            {user.role === "admin" && <Link href="/invite" onClick={() => setOpen(false)} role="menuitem" className="group mt-3 flex items-center gap-2.5 rounded-xl px-2 py-2 text-sm font-semibold text-hi transition hover:bg-paper-2">
              <UserPlus size={20} /> Invite testers</Link>}
            <Link href="/settings" onClick={() => setOpen(false)} role="menuitem" className={cn("group flex items-center gap-2.5 rounded-xl px-2 py-2 text-sm text-ink-2 transition hover:bg-paper-2 hover:text-ink", user.role !== "admin" && "mt-3")}>
              <Settings size={20} className="transition-transform group-hover:rotate-45" /> Settings</Link>
            <button onClick={logout} role="menuitem" className="flex w-full items-center gap-2.5 rounded-xl px-2 py-2 text-sm text-ink-2 transition hover:bg-margin-soft hover:text-margin">
              <LogOut size={20} /> Sign out</button>
          </motion.div>)}
      </AnimatePresence>
    </div>
  );
}

/** The bar at the top: clear at the start of a page, solid as soon as something is scrolled under it. On a phone it makes room while someone reads on. */
function Bar({ children, stays }: { children: React.ReactNode; stays?: boolean }) {
  const { scrollY } = useScroll(), [at, setAt] = React.useState({ solid: false, away: false }), turn = React.useRef(0);
  useMotionValueEvent(scrollY, "change", (y) => {
    const was = scrollY.getPrevious() ?? 0;
    if (y > was !== turn.current > 0) turn.current = y > was ? Math.max(y, 1) : -Math.max(y, 1); // where the direction changed last
    const far = Math.abs(y - Math.abs(turn.current)) > 24, away = !stays && y > 120 && (far ? turn.current > 0 : at.away), solid = y > 8;
    if (away !== at.away || solid !== at.solid) setAt({ away, solid });
  });
  React.useEffect(() => { document.documentElement.style.setProperty("--bar", at.away && window.innerWidth < 1024 ? "8px" : "84px"); }, [at.away]);
  return (
    <header className={cn("no-print bar-top sticky top-0 z-40 px-3 pt-3 transition-transform duration-300 ease-[cubic-bezier(.2,.8,.2,1)] md:px-6", at.away && "max-lg:-translate-y-[120%]")}>
      {/* What is scrolled under the bar fades out before it gets there */}
      <span aria-hidden className={cn("pointer-events-none absolute inset-x-0 top-0 -z-10 h-[calc(100%+1.4rem)] bg-gradient-to-b from-paper/[.97] from-50% to-transparent transition-opacity duration-300", at.solid ? "opacity-100" : "opacity-0")} />
      <div className={cn("mx-auto flex max-w-[1440px] items-center justify-between gap-3 rounded-full border px-3 py-1.5 transition-all duration-300 md:pl-6",
        at.solid ? "border-rule/80 bg-paper/95" : "border-transparent")}>{children}</div>
    </header>);
}

/** The stroke along the top edge while a page is on its way. */
function OnItsWay() {
  const going = useGoing();
  return <AnimatePresence>{going && <motion.div key="going" aria-hidden className="no-print fixed inset-x-0 top-0 z-[90] h-1 origin-left bg-hi" initial={{ scaleX: 0, opacity: 1 }} animate={{ scaleX: 0.85 }} exit={{ scaleX: 1, opacity: 0 }} transition={{ scaleX: { duration: going ? 5 : 0.2, ease: [0.1, 0.7, 0.2, 1] }, opacity: { duration: 0.35 } }} />}</AnimatePresence>;
}

/** What stays where it is while the pages change: the bar at the top, and on a phone the one at the bottom. */
export function Frame() {
  const still = useCalm();
  const { user, logout } = useAuth(), path = usePathname(), back = up(path), last = React.useRef(path), returned = React.useRef(""), shown = React.useRef(path);
  last.current = path;
  React.useEffect(() => {
    const first = (e: PopStateEvent) => { popped(); returned.current = travelled(last.current, window.location.pathname, (e as any).hasUAVisualTransition)[0] ?? ""; };
    const then = () => { const how = returned.current; if (how) React.startTransition(() => React.addTransitionType(how)); };
    window.addEventListener("popstate", first, true);
    const t = setTimeout(() => window.addEventListener("popstate", then)); // after the router's own: a page that has to be fetched first is told as well
    return () => { clearTimeout(t); window.removeEventListener("popstate", first, true); window.removeEventListener("popstate", then); };
  }, []);
  React.useLayoutEffect(() => { if (shown.current !== path) arrive(path); shown.current = path; }, [path]);
  React.useLayoutEffect(() => begin(last.current), []);
  // With the back button React puts a page that it still has in place at once, without a view transition. Then the page comes in by itself.
  React.useLayoutEffect(() => {
    const how = returned.current, from = ({ back: -30, left: -38, forward: 72, right: 38 } as Record<string, number>)[how]; returned.current = "";
    if (from && !(document as any).activeViewTransition) document.querySelector("main")?.animate([{ transform: still ? "none" : `translateX(${from}%)`, opacity: 0 }, { transform: "none", opacity: 1 }], { duration: still ? 240 : 420, easing: "cubic-bezier(.16,1,.3,1)" });
  }, [path]); // eslint-disable-line react-hooks/exhaustive-deps
  const on = !!user?.onboarded && inside(path);
  return (<>
    <OnItsWay />
    {on && <Bar>
      <div className="flex h-11 items-center lg:hidden"><AnimatePresence mode="popLayout" initial={false}>
        <motion.div key={back?.href ?? "logo"} initial={{ opacity: 0, x: back ? 22 : -22 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: back ? -22 : 22 }} transition={{ duration: 0.26, ease: [0.2, 0.8, 0.2, 1] }}>
          {back ? <Link href={back.href} transitionTypes={["back"]} className="focus-ring flex h-11 items-center gap-2 rounded-full pr-4 font-display text-lg font-bold"><ArrowLeft size={25} /> {back.label}</Link> : <Logo className="pl-1" />}
        </motion.div></AnimatePresence></div>
      <Logo className="max-lg:!hidden" />
      <nav className="hidden items-center rounded-full border border-rule/60 bg-paper/65 p-1 lg:flex xl:gap-0.5" aria-label="Main">
        {NAV.map((n) => <NavPill key={n.href} item={n} on={path.startsWith(n.href)} />)}
        {user.role === "admin" && <AdminMenu path={path} />}
      </nav>
      <div className="hidden lg:block"><UserMenu user={user} logout={logout} /></div>
    </Bar>}
    {on && !essay(path) && <TabBar user={user} logout={logout} path={path} />}
  </>);
}

export const TAB = "focus-ring relative flex h-full flex-1 flex-col items-center justify-center gap-1 rounded-xl text-xs font-bold";
/** One place in the bar at the bottom of a phone. The highlighter slides over the name of the page that is open. */
export function TabFace({ icon: I, label, on, bar, count }: { icon: typeof Menu; label: string; on: boolean; bar: string; count?: number }) {
  return (<>
    <motion.span animate={on ? { y: [0, -5, 0], rotate: [0, -9, 0] } : { y: 0, rotate: 0 }} transition={{ duration: 0.38, ease: "easeOut" }} className={cn("relative transition-colors", on ? "text-hi" : "text-ink-3")}><I size={25} strokeWidth={on ? 2.4 : 2} />
      <AnimatePresence>{!!count && <motion.span key={count} initial={{ scale: 0.4, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} exit={{ scale: 0.4, opacity: 0 }} className="absolute -right-3 -top-1.5 min-w-[17px] rounded-[5px] bg-margin px-1 text-center text-xs font-extrabold leading-[16px] text-paper">{count}</motion.span>}</AnimatePresence></motion.span>
    <span className={cn("relative px-1.5 leading-[1.35] transition-colors duration-200", on ? "text-paper" : "text-ink-2")}>
      {on && <motion.span layoutId={bar} className="absolute inset-0 -rotate-1 rounded-[4px] bg-hi" transition={{ type: "spring", stiffness: 480, damping: 36 }} />}<span className="relative">{label}</span></span>
  </>);
}
export const BOTTOM = "no-print bar-tabs fixed inset-x-0 bottom-0 z-40 border-t border-rule/70 bg-[#0b1029] pb-[env(safe-area-inset-bottom)]";

function TabBar({ user, logout, path }: { user: User; logout: () => void; path: string }) {
  const [more, setMore] = React.useState(false), close = React.useCallback(() => setMore(false), []);
  const at = path.startsWith("/reviews") ? "/essays" : path, pen = path === "/essays/new" || path.startsWith("/write"), on = (href: string) => at.startsWith(href) && !pen;
  const tab = (n: (typeof NAV)[number], label = n.label) => <Link key={n.href} href={n.href} aria-current={on(n.href) ? "page" : undefined} className={TAB}><TabFace icon={n.icon} label={label} on={on(n.href)} bar="tab-marker" /></Link>;
  const rest = !pen && !NAV.some((n) => n.href !== "/projects" && n.href !== "/academy" && on(n.href));
  const row = "focus-ring flex min-h-[54px] items-center gap-4 rounded-2xl px-3 text-lg font-semibold";
  return (<>
    <motion.nav aria-label="Main" className={cn(BOTTOM, "lg:hidden")} initial={{ y: 90 }} animate={{ y: 0 }} transition={{ type: "spring", stiffness: 380, damping: 36, delay: 0.1 }}>
      <div className="mx-auto flex h-[66px] max-w-lg items-stretch px-1.5 py-1">
        {tab(NAV[0])}{tab(NAV[2])}
        <Link href="/write" aria-label="Write" aria-current={pen ? "page" : undefined} className="focus-ring group relative mx-1 flex w-[62px] shrink-0 items-center justify-center rounded-2xl">
          <motion.span whileTap={{ rotate: -16, scale: 0.9 }} animate={pen ? { rotate: -6, y: -2 } : { rotate: 0, y: -8 }} transition={{ type: "spring", stiffness: 420, damping: 18 }} className="flex h-[54px] w-[54px] items-center justify-center rounded-[1.1rem] bg-hi text-paper"><PenLine size={28} strokeWidth={2.3} /></motion.span></Link>
        {tab(NAV[5])}
        <button type="button" aria-haspopup="dialog" aria-expanded={more} onClick={() => setMore(true)} className={TAB}><TabFace icon={Menu} label="More" on={rest} bar="tab-marker" /></button>
      </div>
    </motion.nav>
    <Sheet open={more} close={close} label="More">
      <div className="overflow-y-auto overscroll-contain px-4 pb-5">
        <div className="flex items-center justify-between gap-4 px-3 pb-3 pt-1"><p className="min-w-0"><span className="block truncate font-display text-xl font-bold">{user.name || user.email}</span><span className="block truncate text-sm text-ink-3">{user.name ? user.email : ""}</span></p>
          <p className="shrink-0 text-right text-sm leading-snug text-ink-3"><span className="font-display text-xl font-bold text-ink">{user.usage.remaining}</span><br />reviews left</p></div>
        <nav aria-label="More" className="stagger grid">
          {[...(user.role === "admin" ? [INVITE] : []), NAV[3], NAV[4], SETTINGS].map((n) => (
            <Link key={n.href} href={n.href} onClick={close} aria-current={on(n.href) ? "page" : undefined} className={row}><n.icon size={26} style={{ color: n.color }} /><span className={cn("pick", on(n.href) && "on")}>{n.label}</span></Link>))}
        </nav>
        {user.role === "admin" && <details className="group mt-1 rounded-2xl"><summary className={cn(row, "cursor-pointer list-none text-ink-2")}><Shield size={26} className="text-margin" /> Owner&rsquo;s pages <ChevronDown size={23} className="ml-auto transition-transform group-open:rotate-180" /></summary>
          <div className="grid grid-cols-2 gap-x-2 pb-2 pl-[3.1rem]">{ADMIN_NAV.map(([href, label]) => <Link key={href} href={href} onClick={close} className={cn("py-2.5 text-base", path === href ? "font-semibold text-hi" : "text-ink-2")}>{label}</Link>)}</div></details>}
        <button type="button" onClick={logout} className={cn(row, "w-full text-ink-2")}><LogOut size={26} className="text-ink-3" /> Sign out</button>
      </div>
    </Sheet>
  </>);
}

/** Where a visitor can go from a page that everyone may read. */
export function Visitor() {
  const { user } = useAuth();
  if (PREVIEW) return <span className="rounded-full border border-hi/50 px-3 py-1.5 text-xs font-semibold text-hi">Preview</span>;
  return user ? <Button asChild size="sm"><Link href="/dashboard">Open workspace</Link></Button> : (<>
    <Link href="/login" className="whitespace-nowrap px-3 py-2 text-ink-2 transition hover:text-ink">Sign in</Link>
    <Button asChild size="sm"><Link href="/register"><span className="max-[389px]:hidden">Create account</span><span className="min-[390px]:hidden">Join</span></Link></Button></>);
}

export function PublicShell({ children }: { children: React.ReactNode }) {
  return (
    <Page><div className="min-h-screen">
      <Bar stays><Logo className="pl-2 md:pl-0" /><nav className="flex items-center gap-2 text-sm"><Visitor /></nav></Bar>
      <main className="mx-auto w-full max-w-[1500px] px-4 pb-12 pt-8 md:px-10 md:pt-10">{children}</main>
    </div></Page>);
}

/** A page of the workspace. The bars around it are in Frame. */
export function AppShell({ children, admin = false, wide = false }: { children: React.ReactNode; admin?: boolean; wide?: boolean }) {
  const { user, loading } = useRequireAuth({ admin });
  if (loading || !user || (admin && user.role !== "admin")) return <div className="flex min-h-[80dvh] items-center justify-center text-ink-3"><Spinner /></div>;
  return <Page><main className={cn("mx-auto w-full min-w-0 px-4 pb-32 pt-6 md:px-10 md:pt-10 lg:pb-12", wide ? "max-w-[1500px]" : "max-w-6xl")}>{children}</main></Page>;
}
