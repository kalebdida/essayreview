"use client";
/** Questions MARGIN has to ask before it does something. They look like MARGIN, not like the browser's own boxes. */
import * as React from "react";
import { Sheet } from "./sheet";
import { Button, Field, Input } from "./ui";

type Asked = { title: string; text?: string; yes: string; no: string; danger?: boolean; field?: string; done: (answer: string | null) => void };
let asked: Asked | null = null;
const ears = new Set<() => void>();
const put = (q: Asked | null) => { asked = q; ears.forEach((f) => f()); };

/** Is that really meant? `yes` says what will happen, such as "Delete the essay". */
export const sure = (title: string, yes: string, text?: string, no = "Cancel") => new Promise<boolean>((ok) => put({ title, text, yes, no, danger: true, done: (a) => ok(a !== null) }));
/** A line of text, or null if it was called off. */
export const ask = (title: string, yes: string, field: string, text?: string) => new Promise<string | null>((ok) => put({ title, text, yes, no: "Cancel", field, done: ok }));

export function Questions() {
  const q = React.useSyncExternalStore((f) => { ears.add(f); return () => { ears.delete(f); }; }, () => asked, () => null);
  const last = React.useRef<Asked | null>(null); // while it leaves, it still says what it said
  if (q) last.current = q;
  const shown = q ?? last.current;
  const close = React.useCallback(() => { const now = asked; put(null); now?.done(null); }, []);
  const yes = (e: React.FormEvent<HTMLFormElement>) => { e.preventDefault(); const text = String(new FormData(e.currentTarget).get("answer") ?? ""), now = asked; put(null); now?.done(text); };
  return (
    <Sheet open={!!q} close={close} label={shown?.title ?? ""} high={!!shown?.field}>
      {shown && <form onSubmit={yes} className="px-6 pb-6 pt-3 md:pt-6">
        <p className="font-display text-[1.45rem] font-bold leading-snug tracking-[-.01em]">{shown.title}</p>
        {shown.text && <p className="mt-2 leading-relaxed text-ink-2">{shown.text}</p>}
        {shown.field && <Field label={shown.field} className="mt-4"><Input name="answer" data-first autoComplete="off" /></Field>}
        <div className="mt-6 flex flex-col gap-2 md:flex-row-reverse md:justify-start">
          <Button type="submit" variant={shown.danger ? "accent" : "primary"} size="lg" className="md:h-10 md:px-5 md:text-sm">{shown.yes}</Button>
          <Button type="button" variant="ghost" size="lg" onClick={close} className="md:h-10 md:px-5 md:text-sm">{shown.no}</Button>
        </div>
      </form>}
    </Sheet>);
}
