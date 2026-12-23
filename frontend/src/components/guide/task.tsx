"use client";
/** What has to be written: the question, the college, the limit. */
import * as React from "react";
import { Button, Field, Input, Textarea } from "../ui";

export type Task = { institution: string; prompt: string; word_limit: number | null };

export function TaskForm({ kind, start, onDone, label, busy }: { kind: string; start: Task; onDone: (t: Task) => void; label: string; busy?: boolean }) {
  const [f, setF] = React.useState({ institution: start.institution, prompt: start.prompt, limit: String(start.word_limit ?? "") }), main = kind === "personal_statement";
  const set = (key: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [key]: e.target.value });
  return (
    <form className="space-y-5" onSubmit={(e) => { e.preventDefault(); onDone({ institution: f.institution.trim(), prompt: f.prompt.trim(), word_limit: Number(f.limit) || start.word_limit }); }}>
      {!main && <Field label={kind === "scholarship" ? "Which scholarship?" : "Which college?"}><Input value={f.institution} onChange={set("institution")} maxLength={200} data-first /></Field>}
      <Field label={main ? "The question, if you have to answer a certain one" : "The question, word for word"} hint={main ? "For the Common App you can leave this empty and choose the question at the end." : "Copied from the application. It says what they want, verb by verb."}>
        <Textarea rows={main ? 2 : 4} value={f.prompt} onChange={set("prompt")} maxLength={4000} /></Field>
      <Field label="Most words" className="max-w-40"><Input type="number" inputMode="numeric" min={10} max={10000} required value={f.limit} onChange={set("limit")} /></Field>
      <Button type="submit" size="lg" disabled={busy}>{busy ? "One moment" : label}</Button>
    </form>);
}
