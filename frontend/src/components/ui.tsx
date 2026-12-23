"use client";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { ChevronDown } from "lucide-react";
import * as React from "react";
import { cn } from "@/lib/api";

const button = cva(
  "focus-ring relative inline-flex items-center justify-center gap-2 rounded-full text-sm font-semibold transition-all duration-200 active:scale-[.96] disabled:opacity-45 disabled:pointer-events-none whitespace-nowrap",
  {
    variants: {
      variant: {
        primary: "bg-hi text-paper hover:bg-[#fff0a0] hover:-translate-y-px",
        accent: "bg-margin text-paper hover:bg-[#ff8fc0] hover:-translate-y-px",
        outline: "border border-rule bg-card/60 text-ink hover:border-hi/60 hover:bg-paper-2",
        ghost: "text-ink-2 hover:bg-paper-2 hover:text-ink",
        danger: "border border-margin/40 text-margin hover:bg-margin-soft",
        dark: "bg-paper text-ink hover:bg-card hover:-translate-y-px", // on a yellow ground
      },
      size: { sm: "h-8 px-3.5 text-[13px]", md: "h-10 px-5", lg: "h-12 px-7 text-base", icon: "h-9 w-9" },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);

export function Button({ className, variant, size, asChild, ...props }: React.ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof button> & { asChild?: boolean }) {
  const C = asChild ? Slot : "button";
  return <C className={cn(button({ variant, size }), className)} {...props} />;
}

// 16 pixels on a phone: an iPhone zooms into fields with smaller letters.
export const field = "focus-ring w-full rounded-xl border border-rule bg-paper/60 text-base text-ink md:text-sm placeholder:text-ink-3 transition focus:border-hi/70 focus:bg-paper-2/60";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(({ className, ...p }, ref) => (
  <input ref={ref} className={cn(field, "h-11 px-3.5", className)} {...p} />
));
Input.displayName = "Input";

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(({ className, ...p }, ref) => (
  <textarea ref={ref} className={cn(field, "px-3.5 py-2.5 leading-relaxed", className)} {...p} />
));
Textarea.displayName = "Textarea";

/** What a field is called, for the pickers that stand in it (pick.tsx, date.tsx). */
export const InField = React.createContext<{ id: string; label: string } | null>(null);

/** What a field still needs. It is said under the field, in place of the browser's own bubble. */
const needs = (x: HTMLInputElement) => x.validity.valueMissing ? "This is still missing." : x.validity.typeMismatch ? `This isn’t a whole ${x.type === "email" ? "email" : "web"} address yet.` : x.validity.tooShort ? `At least ${x.minLength} characters.` : x.validationMessage;

export function Field({ label, hint, children, className }: { label: string; hint?: React.ReactNode; children: React.ReactNode; className?: string }) {
  const id = React.useId(), [wrong, setWrong] = React.useState("");
  const refused = (e: React.FormEvent) => {
    const x = e.target as HTMLInputElement;
    e.preventDefault(); setWrong(needs(x));
    if ([...(x.form?.elements ?? [])].find((y) => (y as HTMLInputElement).validity?.valid === false) === x) x.focus(); // the first one of the form
  };
  return (
    <label className={cn("block space-y-1.5", className)} onInvalid={refused} onInput={() => setWrong("")}>
      <span id={id} className="text-[13px] font-semibold text-ink-2">{label}</span>
      <InField.Provider value={React.useMemo(() => ({ id, label }), [id, label])}>{children}</InField.Provider>
      {wrong ? <span role="alert" className="block animate-rise text-[13px] font-semibold text-margin">{wrong}</span> : hint && <span className="block text-xs text-ink-3">{hint}</span>}
    </label>
  );
}

export function Card({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-2xl border border-rule/80 bg-card/85 shadow-[inset_0_1px_0_rgb(255_255_255/.04),0_20px_50px_-30px_rgb(0_0_0/.6)]", className)} {...p} />;
}

export function Badge({ className, tone = "neutral", ...p }: React.HTMLAttributes<HTMLSpanElement> & { tone?: "neutral" | "red" | "green" | "ochre" | "ink" | "hi" | "sky" }) {
  const tones = {
    neutral: "bg-paper-2 text-ink-2", red: "bg-margin-soft text-margin", green: "bg-sage-soft text-sage",
    ochre: "bg-ochre-soft text-ochre", ink: "bg-ink text-paper", hi: "bg-hi text-paper", sky: "bg-sky-soft text-sky",
  };
  return <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11.5px] font-semibold", tones[tone], className)} {...p} />;
}

/** Something not everybody needs: its heading, and the rest once it is opened. `open`: how it starts. */
export function Fold({ title, text, open: starts = false, children, className }: { title: string; text?: string; open?: boolean; children: React.ReactNode; className?: string }) {
  const [open, setOpen] = React.useState(starts), id = React.useId();
  return (
    <section className={className}>
      <button type="button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)} className="focus-ring group flex w-full items-center justify-between gap-4 rounded-xl py-2 text-left">
        <span><span className="block font-display text-xl font-bold">{title}</span>{text && <span className="mt-0.5 block text-sm leading-relaxed text-ink-3">{text}</span>}</span>
        <span className={cn("shrink-0 text-ink-2 transition-transform duration-300", open && "rotate-180")}><ChevronDown size={20} /></span>
      </button>
      <div id={id} className={cn("grid transition-[grid-template-rows,opacity] duration-[380ms] ease-[cubic-bezier(.2,.8,.2,1)]", open ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0")} inert={!open}>
        <div className="-mx-1 overflow-hidden px-1"><div className="pb-1 pt-4">{children}</div></div></div>
    </section>);
}

/** Loading, or why it can't be loaded. */
export function Spinner({ className, error }: { className?: string; error?: string | null }) {
  if (error) return <ErrorNote error={error} />;
  return (
    <span className={cn("inline-flex items-end gap-[3px]", className)} role="status" aria-label="Loading">
      {[0, 1, 2].map((i) => <span key={i} className="h-3 w-[3px] animate-bounce rounded-full bg-hi" style={{ animationDelay: `${i * 120}ms` }} />)}
    </span>
  );
}

/** What the browser's tab says. Pages behind the sign-in are named here: only the browser knows what is on them. */
export function useTab(name?: string) {
  React.useLayoutEffect(() => {
    if (!name) return;
    const before = document.title, mine = `${name} · MARGIN AI`.replace(/\s+/g, " "), say = () => { if (document.title !== mine) document.title = mine; };
    say();
    const watch = new MutationObserver(say); // the general name may arrive a little later than the page
    watch.observe(document.head, { childList: true, subtree: true, characterData: true });
    return () => { watch.disconnect(); if (document.title === mine) document.title = before; };
  }, [name]);
}

export function PageHeader({ eyebrow, title, children, actions }: { eyebrow?: string; title: string; children?: React.ReactNode; actions?: React.ReactNode }) {
  useTab(title);
  return (
    <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl animate-rise">
        {eyebrow && <p className="mb-3 text-sm font-medium text-ink-3">{eyebrow}</p>}
        <h1 className="font-display text-4xl font-bold leading-[1.05] tracking-[-.02em] md:text-[3.4rem]"><span className="hl-under [--hl:rgb(255_225_77/.9)]">{title}</span></h1>
        {children && <div className="mt-4 text-[15px] leading-relaxed text-ink-2">{children}</div>}
      </div>
      {actions && <div className="flex flex-wrap gap-2 animate-rise [animation-delay:120ms]">{actions}</div>}
    </div>
  );
}

/** For a layer that covers the page: the keyboard goes into it, stays in it, and returns to where it was; the page behind doesn't scroll (`still`).
 *  Escape closes it, and so does a phone's back button instead of leaving the page. Something marked data-first is where the keyboard starts. */
export function useLayer(open: boolean, close?: () => void, still = true) {
  const ref = React.useRef<HTMLDivElement>(null), shut = React.useRef(close);
  shut.current = close;
  React.useEffect(() => {
    const box = ref.current, before = document.activeElement as HTMLElement | null;
    if (!open || !box) return;
    (box.querySelector<HTMLElement>("[data-first]") || box).focus({ preventScroll: true });
    if (still) document.body.style.overflow = "hidden";
    const Watcher = (window as any).CloseWatcher, watcher = Watcher && shut.current ? new Watcher() : null;
    if (watcher) watcher.onclose = () => shut.current?.();
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !watcher) shut.current?.();
      if (e.key !== "Tab") return;
      const all = [...box.querySelectorAll<HTMLElement>("a[href], button:enabled, input:enabled, select:enabled, textarea:enabled, [tabindex='0']")].filter((x) => x.tabIndex >= 0 && x.getClientRects().length);
      const at = document.activeElement, out = !box.contains(at) || at === box;
      if (e.shiftKey ? out || at === all[0] : out || at === all[all.length - 1]) { e.preventDefault(); all[e.shiftKey ? all.length - 1 : 0]?.focus(); }
    };
    document.addEventListener("keydown", key);
    return () => { document.removeEventListener("keydown", key); watcher?.destroy(); if (still) document.body.style.overflow = ""; before?.focus({ preventScroll: true }); };
  }, [open, still]);
  return ref;
}

/** The button that was pressed is gone when the answer comes. With this, people who use a keyboard or a screen reader stay where they were, and hear the answer. */
export function useStay(busy: boolean) {
  const box = React.useRef<HTMLDivElement>(null), was = React.useRef(false);
  React.useEffect(() => { if (was.current && !busy && document.activeElement === document.body) box.current?.focus({ preventScroll: true }); was.current = busy; }, [busy]);
  return { ref: box, tabIndex: -1, "aria-live": "polite" as const };
}

/** A table that scrolls sideways inside its frame when the screen is narrower, with the keyboard too. */
export function WideTable({ label, children }: { label: string; children: React.ReactNode }) {
  return <div className="wide-table focus-ring" role="region" aria-label={label} tabIndex={0}><table className="w-full text-sm">{children}</table></div>;
}

export function Empty({ title, children, action }: { title: string; children?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="animate-rise rounded-3xl border border-dashed border-rule px-6 py-16 text-center">
      <div className="mx-auto mb-5 flex h-14 w-14 animate-float items-center justify-center rounded-2xl bg-hi-soft">
        <span className="h-1.5 w-7 rounded-full bg-hi" />
      </div>
      <p className="font-display text-xl font-semibold">{title}</p>
      {children && <div className="mx-auto mt-2 max-w-md text-sm text-ink-2">{children}</div>}
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

export function ErrorNote({ error }: { error?: string | null }) {
  if (!error) return null;
  return <div role="alert" className="animate-rise rounded-xl border border-margin/40 bg-margin-soft px-3.5 py-2.5 text-sm text-margin">{error}</div>;
}

export function Stat({ label, value, hint }: { label: string; value: React.ReactNode; hint?: React.ReactNode }) {
  return (
    <div>
      <p className="text-[13px] font-medium text-ink-3">{label}</p>
      <p className="mt-1 font-display text-3xl font-bold tabular-nums">{value}</p>
      {hint && <p className="text-xs text-ink-3">{hint}</p>}
    </div>
  );
}

export const PRIORITY_TONE: Record<string, "red" | "ochre" | "neutral"> = { critical: "red", important: "ochre", optional: "neutral", minor: "neutral" };
export function PriorityBadge({ p }: { p: string }) {
  const tone = PRIORITY_TONE[p] || "neutral";
  return (
    <Badge tone={tone} className="transition-transform hover:scale-105">
      {p === "critical" ? "Critical" : p === "important" ? "Important" : "Optional"}
    </Badge>
  );
}
