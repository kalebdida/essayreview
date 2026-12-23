"use client";
/** Paper: sheets to write on, and the slips that what was written becomes. */
import { motion } from "framer-motion";
import * as React from "react";
import { cn } from "@/lib/api";
import { dropFrom } from "@/lib/water";

const fine = () => window.matchMedia("(pointer: fine)").matches;
const LIES = [-1.6, 1.1, -0.7, 1.7, -1.2, 0.8, -1.9, 1.4];
/** Every slip lies a little differently, and always the same way. */
export const lie = (id: string) => LIES[[...id].reduce((n, c) => n + c.charCodeAt(0), 0) % LIES.length];

/** A sheet to write on. It grows with the text. `onEnter`: what Enter does with a keyboard; Shift and Enter begin a new line. */
export const Paper = React.forwardRef<HTMLTextAreaElement, { value: string; onChange: (t: string) => void; onEnter?: () => void; label: string; lines?: number; placeholder?: string; focus?: boolean; className?: string; children?: React.ReactNode }>(
  function Paper({ value, onChange, onEnter, label, lines = 4, placeholder, focus, className, children }, out) {
    const box = React.useRef<HTMLTextAreaElement>(null);
    React.useImperativeHandle(out, () => box.current!);
    React.useLayoutEffect(() => { const b = box.current!, y = window.scrollY; b.style.height = "0"; b.style.height = `${b.scrollHeight}px`; if (window.scrollY !== y) window.scrollTo(0, y); }, [value]);
    React.useEffect(() => { const again = () => { const b = box.current; if (b) { b.style.height = "0"; b.style.height = `${b.scrollHeight}px`; } }; window.addEventListener("resize", again); document.fonts?.ready.then(again); return () => window.removeEventListener("resize", again); }, []);
    React.useEffect(() => { if (focus) { const b = box.current!; b.focus({ preventScroll: true }); b.setSelectionRange(b.value.length, b.value.length); } }, [focus]);
    return (
      <div className={cn("sheet", className)}>
        {children}
        <textarea ref={box} value={value} aria-label={label} placeholder={placeholder} spellCheck maxLength={13_000} style={{ minHeight: `calc(var(--line) * ${lines} + 1.4rem)` }} onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => { if (onEnter && e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing && fine()) { e.preventDefault(); onEnter(); } }} />
      </div>);
  });

/** A slip of paper. `name`: what a press on it does, for people who can’t see it. `lands`: it has just fallen into the water. */
export function Slip({ id, q, children, onClick, name, className, used, lands, float, lines = 3 }: { id: string; q?: string; children: string; onClick?: () => void; name?: string; className?: string; used?: boolean; lands?: boolean; float?: boolean; lines?: number }) {
  const at = React.useRef<HTMLDivElement>(null), C: any = onClick ? "button" : "div";
  React.useEffect(() => { if (!lands) return; const t = setTimeout(() => dropFrom(at.current, 1.5), 380); return () => clearTimeout(t); }, [lands]);
  return (
    <motion.div ref={at} layoutId={`slip-${id}`} transition={{ type: "spring", stiffness: 260, damping: 28 }} className={className}>
      <C {...(onClick ? { type: "button", onClick } : {})} style={{ "--lie": `${lie(id)}deg`, "--late": `${-(lie(id) + 2) * 1.7}s` } as React.CSSProperties}
        className={cn("slip block w-full px-4 pb-4 pt-3 text-left", onClick && "focus-ring", used && "used", float && "bob")}>
        {name && <span className="sr-only">{name}: </span>}
        {q && <span className="q mb-0.5 block text-xs font-medium leading-snug">{q}</span>}
        <span className="block overflow-hidden whitespace-pre-line text-base leading-snug" style={{ display: "-webkit-box", WebkitBoxOrient: "vertical", WebkitLineClamp: lines }}>{children}</span>
      </C>
    </motion.div>);
}

/** A line that is said word by word. */
export function Said({ children, className, as: As = "h1" }: { children: string; className?: string; as?: "h1" | "h2" | "p" }) {
  return (
    <As className={className}><span className="sr-only">{children}</span><span aria-hidden>{children.split(" ").map((w, i) => (
      <React.Fragment key={`${children}-${i}`}><motion.span className="inline-block" initial={{ opacity: 0, y: "0.5em", rotate: 2 }} animate={{ opacity: 1, y: 0, rotate: 0 }} transition={{ delay: Math.min(i, 24) * 0.028, duration: 0.42, ease: [0.2, 0.9, 0.2, 1] }}>{w}</motion.span>{" "}</React.Fragment>))}</span></As>);
}
