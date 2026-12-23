"use client";
import * as React from "react";
import { api, ApiError } from "@/lib/api";
import { notice } from "../notice";

export type Question = { id: string; ask: string; hint: string; sample: string; lead: boolean; fact: boolean };
export type Part = { id: string; name: string; share: number; job: string; notes: string[]; ways: string[]; care: string; lesson: string; cards: string[] };
export type Shape = { id: string; name: string; line: string; draw: string; fits: string[]; parts: Part[] };
export type Test = { id: string; ask: string; yes: string; no: string };
export type Asked = { words: string; question: string };
export type Looked = Asked & { why: string; at: string };
export type Thread = { from: string[]; seen: string; question: string };
type Texts = Record<string, string>;
export type Data = { answers?: Texts; skipped?: Record<string, boolean>; topic?: { from?: string[]; text?: string; /** all that were compared, the strongest first */ rank?: string[]; /** a thread that MARGIN found */ seen?: string }; tests?: Texts; dig?: Texts; asked?: Record<string, Asked>; replies?: Texts; shape?: string | null;
  slips?: Record<string, string[]>; used?: Record<string, string[]>; parts?: Texts; looks?: Record<string, Looked>; threads?: Thread[]; title?: string | null };
export type Step = "task" | "collect" | "choose" | "dig" | "shape" | "write" | "read";
export type Guide = { id: number; kind: string; institution: string; prompt: string; word_limit: number | null; step: Step; data: Data; essay_id: number | null; ai: { paused: string | null };
  plan: { kind: string; name: string; line: string; limit: number; need: number; steps: Step[]; tests: Test[]; stuck: string[]; collect: Question[]; dig: Question[]; shapes: Shape[] } };
type Put = { key: keyof Data; id?: string; value: unknown };
type Fields = Partial<Pick<Guide, "institution" | "prompt" | "word_limit" | "step">>;

/** What a student writes on the way to a draft, on its way to the server: only what has changed, one save at a time, again and again until it has worked.
 *  It lives outside the page, so nothing is lost by going to another one, and in memory only, so nothing stays on the device. (draft.ts does the same for an essay.) */
class Kept {
  guide: Guide | null = null;
  failed = false;
  private puts = new Map<string, Put>();
  private fields: Fields = {};
  private timer: any = null;
  private busy: Promise<boolean> | null = null;
  private tries = 0;
  private ears = new Set<() => void>();
  constructor(readonly id: string) {}

  listen = (f: () => void) => { this.ears.add(f); return () => { this.ears.delete(f); }; };
  private say() { this.ears.forEach((f) => f()); }
  private later(ms: number) { clearTimeout(this.timer); this.timer = setTimeout(this.save, ms); }
  get open() { return this.puts.size > 0 || Object.keys(this.fields).length > 0; }

  /** What came from the server, with everything on top that isn't there yet. */
  took(g: Guide) {
    this.guide = { ...g, ...this.fields };
    for (const p of this.puts.values()) this.lay(p);
    this.say();
  }
  private lay({ key, id, value }: Put) {
    const g = this.guide!, data: any = { ...g.data };
    if (!id) data[key] = value;
    else { data[key] = { ...(data[key] ?? {}) }; if (value === null) delete data[key][id]; else data[key][id] = value; }
    this.guide = { ...g, data };
  }

  /** Something was written or chosen. null takes it away. */
  put = (key: keyof Data, id: string | undefined, value: unknown) => { const p = { key, id, value }; this.puts.set(`${key}/${id ?? ""}`, p); this.lay(p); this.say(); this.later(900); };
  set = (f: Fields) => { this.fields = { ...this.fields, ...f }; this.guide = { ...this.guide!, ...f }; this.say(); this.later(300); };
  /** What the server wrote itself, such as a question of the AI. */
  got = (key: keyof Data, id: string | undefined, value: unknown) => { this.lay({ key, id, value }); this.say(); };

  save = (): Promise<boolean> => (this.busy ??= this.once().finally(() => { this.busy = null; }));
  private async once(): Promise<boolean> {
    clearTimeout(this.timer);
    if (!this.open) return true;
    const puts = [...this.puts.entries()].slice(0, 60), fields = this.fields, body = JSON.stringify({ ...fields, put: puts.map(([, p]) => ({ ...p, id: p.id ?? null })) });
    try {
      await api(`/guides/${this.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body, stay: true, keepalive: body.length < 15000 });
      for (const [k, p] of puts) if (this.puts.get(k) === p) this.puts.delete(k); // unless it was changed again meanwhile
      for (const k of Object.keys(fields) as (keyof Fields)[]) if (this.fields[k] === fields[k]) { this.fields = { ...this.fields }; delete this.fields[k]; }
      this.tries = 0; this.failed = false; notice("guide", null); this.say();
      if (this.open) this.later(400);
      return true;
    } catch (e: any) {
      const status = e instanceof ApiError ? e.status : 0, again = !status || [401, 408, 429].includes(status) || status >= 500;
      this.failed = true; this.say();
      if (again) this.later(Math.min(30, 3 * 2 ** this.tries++) * 1000);
      else for (const [k] of puts) this.puts.delete(k); // it stays on the page, and is sent again with the next change
      notice("guide", { stay: true, text: status === 401 ? "You were signed out. What you wrote is still here and is saved once you sign in again."
        : status === 404 ? "This was deleted on another device or in another window. Copy your text now if you still need it."
        : again ? `${status ? "MARGIN can’t save right now." : "No connection."} What you wrote is still here and is saved as soon as it works again.` : `Your last change isn’t saved. ${e.message}`,
        link: status === 401 ? ["Sign in", "/login"] : undefined });
      return false;
    }
  }
  /** Everything is with the server. False: some of it couldn't be saved. */
  flush = async () => { while (this.open) if (!(await this.save())) return false; return this.busy ? this.busy : true; };
  drop() { this.puts.clear(); this.fields = {}; clearTimeout(this.timer); notice("guide", null); }
}

const all = new Map<string, Kept>();
export const saveGuides = async () => (await Promise.all([...all.values()].filter((k) => k.open).map((k) => k.flush()))).every(Boolean);
if (typeof window !== "undefined") {
  window.addEventListener("beforeunload", (e) => { if ([...all.values()].some((k) => k.open)) { saveGuides(); e.preventDefault(); } });
  window.addEventListener("online", () => { saveGuides(); });
  document.addEventListener("visibilitychange", () => { saveGuides(); });
}

export function useKept(id: string) {
  const [k] = React.useState(() => { const k = all.get(id) ?? new Kept(id); if (typeof window !== "undefined") all.set(id, k); return k; });
  React.useSyncExternalStore(k.listen, () => k.guide, () => null);
  React.useSyncExternalStore(k.listen, () => k.failed, () => false);
  React.useSyncExternalStore(k.listen, () => k.open, () => false);
  React.useEffect(() => () => { k.save(); }, [k]);
  return k;
}
export type { Kept };

export const full = (t?: string | null) => !!t && t.trim().length > 0;
export const answered = (g: Guide) => g.plan.collect.filter((q) => full(g.data.answers?.[q.id]));
export const dug = (g: Guide) => g.plan.dig.filter((q) => full(g.data.dig?.[q.id]));
export const shapeOf = (g: Guide) => g.plan.shapes.find((s) => s.id === g.data.shape);
export const textOf = (g: Guide, s: Shape, p: Part) => g.data.parts?.[`${s.id}.${p.id}`] ?? "";
/** An answer from either round, with the question it belongs to and what came after when MARGIN asked further. */
export function noteOf(g: Guide, id: string) {
  const q = g.plan.dig.find((x) => x.id === id) ?? g.plan.collect.find((x) => x.id === id);
  const said = g.data.dig?.[id] ?? g.data.answers?.[id], more = g.data.replies?.[id];
  return q && full(said) ? { id, ask: q.ask, text: said!.trim(), more: full(more) ? more!.trim() : "" } : null;
}
/** How many words a part may take. */
export const room = (g: Guide, p: Part) => Math.max(5, Math.round(((g.word_limit ?? g.plan.limit) * p.share) / 100 / 5) * 5);

/** Why a step can't be opened yet, or "". */
export function shut(g: Guide, step: Step): string {
  const n = answered(g).length;
  if (step === "choose" && n < g.plan.need) return `Answer ${g.plan.need} questions first. You have ${n}.`;
  if (step === "dig" && !full(g.data.topic?.text)) return "Choose what to write about first.";
  if (step === "shape" && (!full(g.data.topic?.text) || dug(g).length < 2)) return "Answer two of the questions about your subject first.";
  if (step === "write" && !g.data.shape) return "Choose a shape first.";
  if (step === "read") { const s = shapeOf(g); if (!s || !s.parts.some((p) => full(textOf(g, s, p)))) return "Write one part first."; }
  return "";
}
