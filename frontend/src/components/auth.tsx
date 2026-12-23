"use client";
import { useRouter } from "next/navigation";
import * as React from "react";
import { api, ApiError, entrance } from "@/lib/api";
import { saveDrafts } from "./draft";
import { saveGuides } from "./guide/keep";
import { couldNotLoad, Notices } from "./notice";
import { keepInTouch } from "./waking";
import { Questions, sure } from "./questions";
import { LikeAnApp } from "./touch";

export type User = { id: number; email: string; name: string; role: string; onboarded: boolean; profile_consent: boolean; preferences: Record<string, string>; usage: { used: number; limit: number; remaining: number } };
type Ctx = { user: User | null; loading: boolean; refresh: () => Promise<void>; logout: () => Promise<void> };
const AuthCtx = React.createContext<Ctx>({ user: null, loading: true, refresh: async () => {}, logout: async () => {} });

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = React.useState<User | null>(null);
  const [loading, setLoading] = React.useState(true);
  const refresh = React.useCallback(async () => {
    // The static preview build has no backend: skip the session check entirely.
    if (process.env.NEXT_PUBLIC_PREVIEW === "1") { setLoading(false); return; }
    try { setUser(await api<User>("/auth/me")); setLoading(false); couldNotLoad(refresh, null); }
    catch (e) { if (lost(e)) couldNotLoad(refresh, (e as Error).message); else { setUser(null); setLoading(false); } } // no connection doesn't mean signed out
  }, []);
  React.useEffect(() => { refresh(); }, [refresh]);
  React.useEffect(() => process.env.NEXT_PUBLIC_PREVIEW === "1" ? undefined : keepInTouch(), []);
  React.useEffect(() => { // installable app + offline page; the worker caches no private data (see public/sw.js)
    if (process.env.NODE_ENV === "production" && process.env.NEXT_PUBLIC_PREVIEW !== "1" && "serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
  }, []);
  const logout = async () => {
    if (!(await Promise.all([saveDrafts(), saveGuides()])).every(Boolean) && !(await sure("Sign out anyway?", "Sign out", "Your last changes couldn’t be saved yet. They would be lost."))) return;
    await api("/auth/logout", { method: "POST" }); setUser(null); window.location.href = "/";
  };
  return <AuthCtx.Provider value={{ user, loading, refresh, logout }}>{children}<Notices /><Questions /><LikeAnApp /></AuthCtx.Provider>;
}

export const useAuth = () => React.useContext(AuthCtx);

export function useRequireAuth(opts: { admin?: boolean } = {}) {
  const ctx = useAuth();
  const router = useRouter();
  React.useEffect(() => {
    if (ctx.loading) return;
    if (!ctx.user) router.replace(entrance());
    else if (opts.admin && ctx.user.role !== "admin") router.replace("/dashboard");
    else if (!ctx.user.onboarded && !window.location.pathname.startsWith("/onboarding")) router.replace("/onboarding");
  }, [ctx.loading, ctx.user, opts.admin, router]);
  return ctx;
}

/** Nobody answered, so asking again may help. */
const lost = (e: unknown) => e instanceof ApiError && (!e.status || e.status >= 500);

/** `loading` stays true while something couldn't be loaded for the first time: "nothing here" would be wrong. `error` is a refusal, such as "not found". */
export function useFetch<T>(path: string | null, deps: unknown[] = []) {
  const [data, setData] = React.useState<T | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(true);
  const has = React.useRef(false);
  const load = React.useCallback(async () => {
    if (!path) return;
    setLoading(true);
    try { setData(await api<T>(path)); has.current = true; setError(null); setLoading(false); couldNotLoad(load, null); }
    catch (e: any) { if (lost(e)) { couldNotLoad(load, e.message); if (has.current) setLoading(false); } else { setError(e.message); setLoading(false); couldNotLoad(load, null); } }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, ...deps]);
  React.useEffect(() => { load(); return () => couldNotLoad(load, null); }, [load]);
  return { data, error, loading, reload: load, setData };
}

const UNDER_WAY = ["queued", "running"];

/** Keep a review that is under way up to date. The server answers as soon as it has something new, so notes appear at once and nobody asks every second. */
export function useLiveReview(r: any, set: React.Dispatch<React.SetStateAction<any>>, over?: (r: any) => void) {
  const id = r?.id, on = !!r && UNDER_WAY.includes(r.status);
  const then = React.useRef(over); then.current = over;
  React.useEffect(() => {
    if (!on) return;
    let looking = true, seen = -1;
    const pause = (ms: number) => new Promise((ok) => setTimeout(ok, ms));
    (async () => {
      while (looking) {
        try {
          const now = await api<any>(`/reviews/${id}/live?seen=${seen}`);
          if (now.status === "over") {
            const whole = await api<any>(`/reviews/${id}`);
            if (looking && !UNDER_WAY.includes(whole.status)) { set(whole); then.current?.(whole); return; }
            await pause(1000);
          } else {
            seen = now.n;
            if (looking) set((old: any) => ({ ...old, ...now }));
            await pause(350); // notes that come close together are shown together
          }
        } catch { await pause(2000); } // the connection was lost for a moment
      }
    })();
    return () => { looking = false; };
  }, [id, on, set]);
}

const FORGOTTEN = 5 * 60_000;

/** Ask again every few seconds, but only while someone is looking. A forgotten tab would keep a free server awake all day, on hours it shares with other sites. */
export function usePoll(ask: () => void, on: boolean, every = 4000) {
  React.useEffect(() => {
    if (!on) return;
    let seen = Date.now();
    const back = () => { const away = Date.now() - seen > FORGOTTEN; seen = Date.now(); if (away) ask(); };
    const shown = () => { if (!document.hidden) { seen = Date.now(); ask(); } };
    const t = setInterval(() => { if (!document.hidden && Date.now() - seen < FORGOTTEN) ask(); }, every);
    const signs = ["pointermove", "pointerdown", "keydown", "wheel"] as const;
    signs.forEach((e) => window.addEventListener(e, back, { passive: true }));
    document.addEventListener("visibilitychange", shown);
    return () => { clearInterval(t); signs.forEach((e) => window.removeEventListener(e, back)); document.removeEventListener("visibilitychange", shown); };
  }, [ask, on, every]);
}
