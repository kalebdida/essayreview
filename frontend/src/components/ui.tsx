"use client";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import * as React from "react";
import { cn } from "@/lib/api";

const button = cva(
  "focus-ring inline-flex items-center justify-center gap-2 rounded-full text-sm font-medium transition-all disabled:opacity-50 disabled:pointer-events-none whitespace-nowrap",
  {
    variants: {
      variant: {
        primary: "bg-ink text-paper hover:bg-ink/85 shadow-[0_1px_0_rgba(0,0,0,.2)]",
        accent: "bg-margin text-white hover:bg-margin/90",
        outline: "border border-rule bg-card hover:border-ink-3 hover:bg-paper-2/60",
        ghost: "hover:bg-paper-2 text-ink-2 hover:text-ink",
        danger: "border border-margin/40 text-margin hover:bg-margin-soft",
      },
      size: { sm: "h-8 px-3", md: "h-10 px-5", lg: "h-12 px-7 text-base", icon: "h-9 w-9" },
    },
    defaultVariants: { variant: "primary", size: "md" },
  },
);

export function Button({ className, variant, size, asChild, ...props }: React.ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof button> & { asChild?: boolean }) {
  const C = asChild ? Slot : "button";
  return <C className={cn(button({ variant, size }), className)} {...props} />;
}

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(({ className, ...p }, ref) => (
  <input ref={ref} className={cn("focus-ring h-10 w-full rounded-lg border border-rule bg-card px-3 text-sm placeholder:text-ink-3 focus:border-ink-3", className)} {...p} />
));
Input.displayName = "Input";

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(({ className, ...p }, ref) => (
  <textarea ref={ref} className={cn("focus-ring w-full rounded-lg border border-rule bg-card px-3 py-2 text-sm leading-relaxed placeholder:text-ink-3 focus:border-ink-3", className)} {...p} />
));
Textarea.displayName = "Textarea";

export function Select({ className, children, ...p }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cn("focus-ring h-10 w-full rounded-lg border border-rule bg-card px-3 text-sm", className)} {...p}>{children}</select>;
}

export function Field({ label, hint, children, className }: { label: string; hint?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <label className={cn("block space-y-1.5", className)}>
      <span className="text-xs font-semibold uppercase tracking-[.12em] text-ink-2">{label}</span>
      {children}
      {hint && <span className="block text-xs text-ink-3">{hint}</span>}
    </label>
  );
}

export function Card({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-2xl border border-rule bg-card shadow-[0_1px_0_rgba(28,26,22,.04),0_8px_24px_-16px_rgba(28,26,22,.18)]", className)} {...p} />;
}

export function Badge({ className, tone = "neutral", ...p }: React.HTMLAttributes<HTMLSpanElement> & { tone?: "neutral" | "red" | "green" | "ochre" | "ink" }) {
  const tones = { neutral: "bg-paper-2 text-ink-2", red: "bg-margin-soft text-margin", green: "bg-sage-soft text-sage", ochre: "bg-ochre-soft text-ochre", ink: "bg-ink text-paper" };
  return <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider", tones[tone], className)} {...p} />;
}

export function Spinner({ className }: { className?: string }) {
  return <span className={cn("inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent", className)} aria-label="Loading" />;
}

export function PageHeader({ eyebrow, title, children, actions }: { eyebrow?: string; title: string; children?: React.ReactNode; actions?: React.ReactNode }) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4 border-b border-rule pb-6">
      <div className="max-w-2xl">
        {eyebrow && <p className="mb-2 text-xs font-semibold uppercase tracking-[.18em] text-margin">{eyebrow}</p>}
        <h1 className="font-display text-4xl font-medium tracking-tight md:text-5xl">{title}</h1>
        {children && <div className="mt-3 text-ink-2">{children}</div>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export function Empty({ title, children, action }: { title: string; children?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-dashed border-rule px-6 py-14 text-center">
      <p className="font-display text-xl">{title}</p>
      {children && <div className="mx-auto mt-2 max-w-md text-sm text-ink-2">{children}</div>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorNote({ error }: { error?: string | null }) {
  if (!error) return null;
  return <div role="alert" className="rounded-lg border border-margin/30 bg-margin-soft/60 px-3 py-2 text-sm text-margin">{error}</div>;
}

export function Stat({ label, value, hint }: { label: string; value: React.ReactNode; hint?: React.ReactNode }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-[.14em] text-ink-3">{label}</p>
      <p className="mt-1 font-display text-3xl">{value}</p>
      {hint && <p className="text-xs text-ink-3">{hint}</p>}
    </div>
  );
}

export function PriorityBadge({ p }: { p: string }) {
  const t = p === "critical" ? "red" : p === "important" ? "ochre" : "neutral";
  return <Badge tone={t as any}>{p}</Badge>;
}
