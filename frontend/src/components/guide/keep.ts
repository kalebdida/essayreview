"use client";
import { api } from "@/lib/api";
import { Saver, useSaver } from "../saver";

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

/** What a student writes on the way to a draft: only what has changed is sent. */
class Kept extends Saver {
  guide: Guide | null = null;
  private puts = new Map<string, Put>();
  private fields: Fields = {};
  constructor(readonly id: string) { super("guide"); }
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

  private sent: [string, Put][] = [];
  protected async send() {
    const puts = this.sent = [...this.puts.entries()].slice(0, 60), fields = this.fields, body = JSON.stringify({ ...fields, put: puts.map(([, p]) => ({ ...p, id: p.id ?? null })) });
    await api(`/guides/${this.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body, stay: true, keepalive: body.length < 15000 });
    for (const [k, p] of puts) if (this.puts.get(k) === p) this.puts.delete(k); // unless it was changed again meanwhile
    for (const k of Object.keys(fields) as (keyof Fields)[]) if (this.fields[k] === fields[k]) { this.fields = { ...this.fields }; delete this.fields[k]; }
  }
  protected refused() { for (const [k] of this.sent) this.puts.delete(k); }
  drop() { this.puts.clear(); this.fields = {}; this.stop(); }
}

export const useKept = (id: string) => useSaver(`guide/${id}`, () => new Kept(id), (k) => k.guide);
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
