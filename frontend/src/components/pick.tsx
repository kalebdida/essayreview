"use client";
/** Choosing something. What is chosen is marked the way an editor marks a line: the highlighter runs over the words (.pick in globals.css). */
import { motion } from "framer-motion";
import { ChevronDown } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";
import { Sheet, useWide } from "./sheet";
import { field, InField } from "./ui";

type Option = { value: string; label: string; off?: boolean; about?: string };
const element = (n: React.ReactNode) => (React.isValidElement(n) ? (n as React.ReactElement<any>) : null);
const words = (n: React.ReactNode): string => Array.isArray(n) ? n.map(words).join("") : element(n) ? words(element(n)!.props.children) : typeof n === "string" || typeof n === "number" ? String(n) : "";
const read = (of: React.ReactNode): Option[] => React.Children.toArray(of).flatMap((c) => {
  const x = element(c);
  if (x?.type !== "option") return x ? read(x.props.children) : [];
  const label = words(x.props.children);
  return [{ value: String(x.props.value ?? label), label, off: x.props.disabled, about: x.props["data-about"] }];
});

/** Takes <option>s like the browser's own list does, and shows them in MARGIN's way. `data-about` on an option: a line under its name. */
export function Select({ value, onChange, children, className, disabled, "aria-label": name }: {
  value?: string | number; onChange: (e: { target: { value: string } }) => void; children: React.ReactNode; className?: string; disabled?: boolean; "aria-label"?: string;
}) {
  const options = read(children), now = options.find((o) => o.value === String(value ?? "")) ?? options[0];
  const [open, setOpen] = React.useState(false), button = React.useRef<HTMLButtonElement>(null);
  const id = React.useId(), of = React.useContext(InField), label = name ?? of?.label ?? "";
  const close = React.useCallback(() => setOpen(false), []);
  return (<>
    <button ref={button} type="button" disabled={disabled} aria-haspopup="listbox" aria-expanded={open} {...(of && !name ? { "aria-labelledby": `${of.id} ${id}` } : { "aria-label": `${label}: ${now?.label ?? ""}` })}
      onClick={() => setOpen(true)} className={cn(field, "flex h-11 items-center justify-between gap-2 px-3.5 text-left disabled:opacity-45", className)}>
      <span id={id} className="block truncate first-letter:uppercase">{now?.label}</span>
      <motion.span animate={{ rotate: open ? 180 : 0 }} className="shrink-0 text-ink-3"><ChevronDown size={16} /></motion.span>
    </button>
    <Sheet open={open} close={close} label={label} at={button}>
      <List label={label} options={options} chosen={now?.value} choose={(v) => { if (v !== now?.value) onChange({ target: { value: v } }); }} close={close} />
    </Sheet>
  </>);
}

function List({ label, options, chosen, choose, close }: { label: string; options: Option[]; chosen?: string; choose: (v: string) => void; close: () => void }) {
  const id = React.useId(), big = useWide(), box = React.useRef<HTMLUListElement>(null), typed = React.useRef({ text: "", at: 0 });
  const [at, setAt] = React.useState(() => Math.max(0, options.findIndex((o) => o.value === chosen)));
  React.useEffect(() => { box.current?.children[at]?.scrollIntoView({ block: "nearest" }); }, [at]);
  const take = (o?: Option) => { if (!o || o.off) return; choose(o.value); setTimeout(close, 240); }; // the stroke is seen before the list goes
  const step = (from: number, by: number) => { let i = Math.max(0, Math.min(options.length - 1, from)); while (options[i]?.off && options[i + by]) i += by; setAt(i); };
  const key = (e: React.KeyboardEvent) => {
    const to = ({ ArrowDown: [at + 1, 1], ArrowUp: [at - 1, -1], Home: [0, 1], End: [options.length - 1, -1], PageDown: [at + 6, 1], PageUp: [at - 6, -1] } as Record<string, [number, number]>)[e.key];
    if (to) step(...to);
    else if (e.key === "Enter" || e.key === " ") take(options[at]);
    else if (e.key.length === 1 && !e.ctrlKey && !e.metaKey) {
      const t = typed.current; t.text = e.timeStamp - t.at < 700 ? t.text + e.key.toLowerCase() : e.key.toLowerCase(); t.at = e.timeStamp;
      const i = options.findIndex((o) => !o.off && o.label.toLowerCase().startsWith(t.text)); if (i >= 0) setAt(i);
    } else return;
    e.preventDefault();
  };
  return (<>
    {!big && <p className="shrink-0 px-6 pb-2 pt-1 font-display text-xl font-bold" aria-hidden>{label}</p>}
    <ul ref={box} role="listbox" aria-label={label} data-first tabIndex={-1} aria-activedescendant={`${id}-${at}`} onKeyDown={key} className="overflow-y-auto overscroll-contain px-3 pb-4 outline-none md:p-1.5">
      {options.map((o, i) => (
        <motion.li key={o.value} id={`${id}-${i}`} role="option" aria-selected={o.value === chosen} aria-disabled={o.off} data-at={i === at} onClick={() => take(o)} onPointerMove={() => { if (i !== at && big && !o.off) setAt(i); }}
          initial={{ opacity: 0, y: big ? 4 : 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i, 9) * 0.022, duration: 0.24, ease: [0.2, 0.8, 0.2, 1] }}
          className={cn("flex min-h-[52px] cursor-pointer select-none items-center rounded-xl px-3 py-2 text-[17px] leading-snug md:min-h-10 md:text-[15px] md:data-[at=true]:bg-paper-2", o.off && "cursor-default opacity-40")}>
          <span><span className={cn("pick", o.about && "font-semibold")}>{o.label.charAt(0).toUpperCase() + o.label.slice(1)}</span>{o.about && <span className="mt-1 block text-[14px] leading-snug text-ink-3">{o.about}</span>}</span>
        </motion.li>))}
    </ul>
  </>);
}

export type Choice<T extends string> = { value: T; label: string; text?: string };

/** A few choices that are all in sight. `strip`: short ones beside each other, and the marker slides from one to the next. */
export function Choices<T extends string>({ label, value, onChange, items, strip, columns, className }: { label: string; value?: T; onChange: (v: T) => void; items: Choice<T>[]; strip?: boolean; columns?: string; className?: string }) {
  const box = React.useRef<HTMLDivElement>(null), id = React.useId();
  const key = (e: React.KeyboardEvent) => {
    const by = ({ ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 } as Record<string, number>)[e.key];
    if (!by) return;
    e.preventDefault();
    const i = (Math.max(0, items.findIndex((x) => x.value === value)) + by + items.length) % items.length;
    onChange(items[i].value); (box.current?.children[i] as HTMLElement)?.focus();
  };
  return (
    <div ref={box} role="radiogroup" aria-label={label} onKeyDown={key} className={cn(strip ? "grid gap-1 rounded-2xl bg-paper-2/60 p-1" : "grid", strip && (columns ?? "auto-cols-fr grid-flow-col"), className)}>
      {items.map((x, i) => {
        const on = x.value === value;
        return (
          <button key={x.value} type="button" role="radio" aria-checked={on} tabIndex={on || (!items.some((y) => y.value === value) && i === 0) ? 0 : -1} onClick={() => onChange(x.value)}
            className={cn("focus-ring relative", strip ? cn("min-h-11 rounded-xl px-2 py-2 text-center text-[15px] font-semibold leading-tight transition-colors", on ? "text-paper" : "text-ink-2 hover:text-ink")
              : "group flex items-center gap-4 border-t border-rule/60 py-4 text-left first:border-t-0")}>
            {strip ? <>{on && <motion.span layoutId={`marker-${id}`} className="absolute inset-0 rounded-xl bg-hi" transition={{ type: "spring", stiffness: 480, damping: 36 }} />}<span className="relative">{x.label}</span></> : <>
              <span className="min-w-0 flex-1"><span className="pick font-display text-[1.2rem] font-bold leading-snug">{x.label}</span>
                {x.text && <span className={cn("mt-1 block text-[14.5px] leading-relaxed transition-colors", on ? "text-ink" : "text-ink-3 group-hover:text-ink-2")}>{x.text}</span>}</span>
              <Tick on={on} /></>}
          </button>);
      })}
    </div>);
}

/** A tick drawn by hand. */
export function Tick({ on, className }: { on: boolean; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={cn("h-7 w-7 shrink-0 text-hi", className)} fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <motion.path d="M3.5 13.2c2.4 1.5 4 3.4 5.3 6 2.2-6.6 6-11.6 11.9-15.4" initial={false} animate={{ pathLength: on ? 1 : 0, opacity: on ? 1 : 0 }} transition={{ pathLength: { duration: on ? 0.34 : 0.12, ease: [0.4, 0, 0.2, 1], delay: on ? 0.08 : 0 }, opacity: { duration: 0.05, delay: on ? 0.08 : 0 } }} />
    </svg>);
}
