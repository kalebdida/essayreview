"use client";
/** What a student writes, on its way to the server: after a pause in the typing, one save at a time, again and again until it has worked.
 *  It lives outside the page, so nothing is lost by going to another one, and in memory only, so nothing stays on the device. (draft.ts does the same for an essay.) */
import * as React from "react";
import { ApiError } from "@/lib/api";
import { notice } from "./notice";

export abstract class Saver {
  failed = false;
  private timer: any = null;
  private busy: Promise<boolean> | null = null;
  private tries = 0;
  private ears = new Set<() => void>();
  /** `name`: of the notice when something can't be saved */
  constructor(private readonly name: string) {}

  listen = (f: () => void) => { this.ears.add(f); return () => { this.ears.delete(f); }; };
  protected say() { this.ears.forEach((f) => f()); }
  protected later(ms: number) { clearTimeout(this.timer); this.timer = setTimeout(this.save, ms); }

  /** Something isn't with the server yet. */
  abstract get open(): boolean;
  /** Sends what is open, and crosses off what has arrived. */
  protected abstract send(): Promise<void>;
  /** The server doesn't take it as it is. It stays on the page, and is sent again with the next change. */
  protected abstract refused(): void;

  save = (): Promise<boolean> => (this.busy ??= this.once().finally(() => { this.busy = null; }));
  private async once(): Promise<boolean> {
    clearTimeout(this.timer);
    if (!this.open) return true;
    try {
      await this.send();
      this.tries = 0; this.failed = false; notice(this.name, null); this.say();
      if (this.open) this.later(400);
      return true;
    } catch (e: any) {
      const status = e instanceof ApiError ? e.status : 0, again = !status || [401, 408, 429].includes(status) || status >= 500;
      this.failed = true;
      if (again) this.later(Math.min(30, 3 * 2 ** this.tries++) * 1000); else this.refused();
      this.say();
      notice(this.name, { stay: true, text: status === 401 ? "You were signed out. What you wrote is still here and is saved once you sign in again."
        : status === 404 ? "This was deleted on another device or in another window. Copy your text now if you still need it."
        : again ? `${status ? "MARGIN can’t save right now." : "No connection."} What you wrote is still here and is saved as soon as it works again.` : `Your last change isn’t saved. ${e.message}`,
        link: status === 401 ? ["Sign in", "/login"] : undefined });
      return false;
    }
  }
  /** Everything is with the server. False: some of it couldn't be saved. */
  flush = async () => { while (this.open) if (!(await this.save())) return false; return this.busy ? this.busy : true; };
  protected stop() { clearTimeout(this.timer); notice(this.name, null); }
}

const all = new Map<string, Saver>(), unsaved = () => [...all.values()].filter((s) => s.open);
export const saveWritten = async () => (await Promise.all(unsaved().map((s) => s.flush()))).every(Boolean);
if (typeof window !== "undefined") {
  window.addEventListener("beforeunload", (e) => { if (unsaved().length) { saveWritten(); e.preventDefault(); } });
  window.addEventListener("online", () => { saveWritten(); });
  document.addEventListener("visibilitychange", () => { saveWritten(); });
}

/** The one that stands for `key`. The page follows what it holds (`seen`), and saves when it is left. */
export function useSaver<S extends Saver>(key: string, make: () => S, seen: (s: S) => unknown): S {
  const [s] = React.useState(() => { const s = (all.get(key) as S | undefined) ?? make(); if (typeof window !== "undefined") all.set(key, s); return s; });
  React.useSyncExternalStore(s.listen, () => seen(s), () => null);
  React.useSyncExternalStore(s.listen, () => s.failed, () => false);
  React.useSyncExternalStore(s.listen, () => s.open, () => false);
  React.useEffect(() => () => { s.save(); }, [s]);
  return s;
}
