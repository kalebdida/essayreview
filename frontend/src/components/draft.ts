"use client";
import * as React from "react";
import { api, ApiError } from "@/lib/api";
import { notice } from "./notice";

type State = "saved" | "waiting" | "saving" | "failed";

/** The text of one essay on its way to the server: one save at a time, the newest text last, again and again until it has worked.
 *  It lives outside the page, so nothing is lost by going to another one, and in memory only, so nothing stays on the device. */
class Draft {
  state: State = "saved";
  text: string | null = null; // written here and not saved yet
  seen = ""; // the server's name for the text shown here
  onSaved: (essay: any) => void = () => {};
  private timer: any = null;
  private busy: Promise<boolean> | null = null;
  private tries = 0;
  private ears = new Set<() => void>();
  constructor(private id: string) {}

  listen = (f: () => void) => { this.ears.add(f); return () => { this.ears.delete(f); }; };
  private is(state: State) { this.state = state; this.ears.forEach((f) => f()); }
  private later(ms: number) { clearTimeout(this.timer); this.timer = setTimeout(this.save, ms); }

  /** Something was typed. */
  write(text: string) { this.text = text; if (this.state === "saved") this.is("waiting"); this.later(1200); }

  /** The essay was deleted here: there is nothing left to save. */
  drop() { this.text = null; clearTimeout(this.timer); this.is("saved"); notice("draft", null); }

  /** Show a text that came from the server. */
  took(essay: { mark: string }) { this.seen = essay.mark; }

  /** Save now. False: it didn't work, and is tried again by itself. */
  save = (): Promise<boolean> => (this.busy ??= this.once().finally(() => { this.busy = null; }));
  private async once() {
    clearTimeout(this.timer);
    const text = this.text;
    if (text === null) return true;
    if (this.state !== "failed") this.is("saving");
    try {
      const essay = await api<any>(`/essays/${this.id}`, { method: "PATCH", json: { content_html: text, autosave: true, seen: this.seen || undefined }, stay: true,
        keepalive: text.length < 15000 }); // goes through even if the page is closed at this moment
      this.seen = essay.mark; this.tries = 0; notice("draft", null);
      if (this.text === text) { this.text = null; this.is("saved"); } else { this.is("waiting"); this.later(1200); }
      if (essay.elsewhere) notice("elsewhere", { good: true, text: "This essay was also changed on another device or in another window. That text is kept under History." });
      this.onSaved(essay);
      return true;
    } catch (e: any) {
      if (this.text === null) return true; // deleted meanwhile
      const status = e instanceof ApiError ? e.status : 0, later = !status || [401, 408, 429].includes(status) || status >= 500;
      this.is("failed");
      if (later) this.later(Math.min(30, 3 * 2 ** this.tries++) * 1000); // anything else is tried again when the text changes
      notice("draft", { stay: true, text: status === 401 ? "You were signed out. Your last changes are still here and are saved once you sign in again."
        : status === 404 ? "This essay was deleted on another device or in another window. Copy your text now if you still need it."
        : later ? `${status ? "MARGIN can't save right now." : "No connection."} Your last changes are still here and are saved as soon as it works again.` : `Your last changes aren't saved. ${e.message}`,
        link: status === 401 ? ["Sign in", "/login"] : undefined });
      return false;
    }
  }

  /** Save everything there is. False: some of it couldn't be saved. */
  flush = async () => { while (this.text !== null) if (!(await this.save())) return false; return true; };
}

const drafts = new Map<string, Draft>();
const unsaved = () => [...drafts.values()].filter((d) => d.text !== null);
export const saveDrafts = async () => (await Promise.all(unsaved().map((d) => d.flush()))).every(Boolean);

if (typeof window !== "undefined") {
  window.addEventListener("beforeunload", (e) => { if (unsaved().length) { saveDrafts(); e.preventDefault(); } });
  window.addEventListener("online", () => { saveDrafts(); });
  document.addEventListener("visibilitychange", () => { saveDrafts(); }); // a phone may end a page as soon as it is out of sight
}

export function useDraft(id: string): Draft {
  const [d] = React.useState(() => {
    const d = drafts.get(id) ?? new Draft(id);
    if (typeof window !== "undefined") drafts.set(id, d); // the server draws this page for everyone and remembers nothing
    return d;
  });
  React.useSyncExternalStore(d.listen, () => d.state, () => "saved" as State);
  React.useEffect(() => () => { d.save(); }, [d]);
  return d;
}
