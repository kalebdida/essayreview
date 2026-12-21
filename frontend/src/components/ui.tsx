"use client";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import * as React from "react";
import { cn } from "@/lib/api";

const button = cva(
  "focus-ring relative inline-flex items-center justify-center gap-2 rounded-full text-sm font-semibold transition-all duration-200 active:scale-[.96] disabled:opacity-45 disabled:pointer-events-none whitespace-nowrap",
  {
    variants: {
      variant: {
        primary: "bg-hi text-paper hover:shadow-[0_0_0_4px_rgb(255_225_77/.18),0_10px_30px_-10px_rgb(255_225_77/.6)] hover:-translate-y-px",
        accent: "bg-margin text-paper hover:shadow-[0_0_0_4px_rgb(255_111_174/.2),0_10px_30px_-10px_rgb(255_111_174/.6)] hover:-translate-y-px",
        outline: "border border-rule bg-card/60 text-ink hover:border-hi/60 hover:bg-paper-2",
        ghost: "text-ink-2 hover:bg-paper-2 hover:text-ink",
        danger: "border border-margin/40 text-margin hover:bg-margin-soft",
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

const field = "focus-ring w-full rounded-xl border border-rule bg-paper/60 text-sm text-ink placeholder:text-ink-3 transition focus:border-hi/70 focus:bg-paper-2/60 focus:shadow-[0_0_0_4px_rgb(255_225_77/.08)]";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(({ className, ...p }, ref) => (
  <input ref={ref} className={cn(field, "h-11 px-3.5", className)} {...p} />
));
Input.displayName = "Input";

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(({ className, ...p }, ref) => (
  <textarea ref={ref} className={cn(field, "px-3.5 py-2.5 leading-relaxed", className)} {...p} />
));
Textarea.displayName = "Textarea";

export function Select({ className, children, ...p }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cn(field, "h-11 px-3", className)} {...p}>{children}</select>;
}

export function Field({ label, hint, children, className }: { label: string; hint?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <label className={cn("block space-y-1.5", className)}>
      <span className="text-[13px] font-semibold text-ink-2">{label}</span>
      {children}
      {hint && <span className="block text-xs text-ink-3">{hint}</span>}
    </label>
  );
}

export function Card({ className, ...p }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-2xl border border-rule/80 bg-card/80 shadow-[inset_0_1px_0_rgb(255_255_255/.04),0_20px_50px_-30px_rgb(0_0_0/.6)] backdrop-blur-sm", className)} {...p} />;
}

export function Badge({ className, tone = "neutral", ...p }: React.HTMLAttributes<HTMLSpanElement> & { tone?: "neutral" | "red" | "green" | "ochre" | "ink" | "hi" | "sky" }) {
  const tones = {
    neutral: "bg-paper-2 text-ink-2", red: "bg-margin-soft text-margin", green: "bg-sage-soft text-sage",
    ochre: "bg-ochre-soft text-ochre", ink: "bg-ink text-paper", hi: "bg-hi text-paper", sky: "bg-sky-soft text-sky",
  };
  return <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11.5px] font-semibold", tones[tone], className)} {...p} />;
}

export function Spinner({ className }: { className?: string }) {
  return (
    <span className={cn("inline-flex items-end gap-[3px]", className)} role="status" aria-label="Loading">
      {[0, 1, 2].map((i) => <span key={i} className="h-3 w-[3px] animate-bounce rounded-full bg-hi" style={{ animationDelay: `${i * 120}ms` }} />)}
    </span>
  );
}

export function PageHeader({ eyebrow, title, children, actions }: { eyebrow?: string; title: string; children?: React.ReactNode; actions?: React.ReactNode }) {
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

/** A bright, glowing status dot. Grows and rings on hover of its nearest `.group`, and can pulse to draw attention. */
export function Dot({ color, size = 9, pulse = false, active = false, className }: { color: string; size?: number; pulse?: boolean; active?: boolean; className?: string }) {
  return (
    <span className={cn("relative inline-flex shrink-0 items-center justify-center", className)} style={{ width: size, height: size }} aria-hidden>
      {(pulse || active) && <span className="absolute inset-0 animate-ping rounded-full" style={{ background: color, opacity: 0.55 }} />}
      <span className="absolute -inset-[3px] scale-50 rounded-full opacity-0 transition-all duration-300 group-hover:scale-100 group-hover:opacity-100" style={{ boxShadow: `0 0 0 1.5px ${color}` }} />
      <span className="relative h-full w-full rounded-full transition-transform duration-300 ease-out group-hover:scale-125 group-active:scale-90"
        style={{ background: `radial-gradient(circle at 35% 30%, #fff8 0, ${color} 45%)`, boxShadow: `0 0 8px 1px ${color}cc, 0 0 18px 2px ${color}55` }} />
    </span>
  );
}

export const TONE_COLOR: Record<string, string> = { red: "#ff6fae", green: "#5fe8b5", ochre: "#ffa34d", hi: "#ffe14d", sky: "#7cc4ff", neutral: "#a7b0e0", ink: "#f4f0e6" };

export const PRIORITY_TONE: Record<string, "red" | "ochre" | "neutral"> = { critical: "red", important: "ochre", optional: "neutral", minor: "neutral" };
export function PriorityBadge({ p }: { p: string }) {
  const tone = PRIORITY_TONE[p] || "neutral";
  return (
    <Badge tone={tone} className="group gap-1.5 pl-2 transition-transform hover:scale-105">
      <Dot color={TONE_COLOR[tone]} size={7} pulse={p === "critical"} />
      {p === "critical" ? "Critical" : p === "important" ? "Important" : "Optional"}
    </Badge>
  );
}
