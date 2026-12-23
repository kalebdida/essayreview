import type { Looked } from "../guide/keep";

export type Row = { id: number; slug: string; track: string; title: string; summary: string; order: number; published: boolean; minutes: number; completed: boolean; written: boolean; quiz_score: number | null; touched: string | null; /** For the owner: MARGIN's own lesson, not one they wrote */ ours?: boolean };
export type Pair = { weak: string; strong: string; note: string };
export type Mistake = { what: string; instead: string };
export type Question = { q: string; options: string[]; answer: number; explanation: string };
export type Reading = { title: string; url: string; note: string };
/** `job`, `cards`, `words`: only the owner sees them. They tell the AI what the piece is for, and which principles belong to the lesson. */
export type Prompt = { title: string; minutes: number; ask: string; steps: string[]; start: string; look: string[]; job?: string; cards?: string[]; words?: string };
export type Principle = { id: number; name: string; guidance: string; description: string; source_label: string; source_ref: string };
export type Lesson = Omit<Row, "completed" | "written" | "touched"> & { body_md: string; examples: Pair[]; mistakes: Mistake[]; exercises: string[]; quiz: Question[]; reading: Reading[]; practice: Partial<Prompt>; library: Principle[];
  next: Pick<Row, "slug" | "title" | "summary" | "track"> | null; completed: boolean; mine: { text: string; coached: Looked | null }; ai: { paused: string | null }; changed?: boolean };
