"use client";
import { animate, motion, MotionConfig, useInView, useMotionValue, useSpring, useTransform } from "framer-motion";
import * as React from "react";
import { cn } from "@/lib/api";
import { useCalm } from "@/lib/calm";

/** For people who have asked for less motion: things fade in where they belong instead of moving there. (globals.css does the same for CSS.) */
export function Calm({ children }: { children: React.ReactNode }) {
  const calm = useCalm();
  React.useEffect(() => { document.documentElement.dataset.motion = calm ? "calm" : "full"; }, [calm]);
  return <MotionConfig reducedMotion={calm ? "always" : "never"}>{children}</MotionConfig>;
}

/** Counts up to a number when it scrolls into view. */
export function AnimatedNumber({ value, className, duration = 1.1 }: { value: number; className?: string; duration?: number }) {
  const ref = React.useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const reduce = useCalm();
  const [shown, setShown] = React.useState(0); // also with reduced motion: the server, which doesn't know about it, has drawn a 0
  React.useEffect(() => {
    if (reduce) { setShown(value); return; }
    if (!inView) return;
    const c = animate(0, value, { duration, ease: [0.2, 0.8, 0.2, 1], onUpdate: (v) => setShown(Math.round(v)) });
    return () => c.stop();
  }, [inView, value, duration, reduce]);
  return <span ref={ref} data-count={value} className={cn("tabular-nums", className)}><span>{shown}</span></span>;
}

/** Fades content up as it enters the viewport. */
export function Reveal({ children, className, delay = 0, y = 18 }: { children: React.ReactNode; className?: string; delay?: number; y?: number }) {
  return (
    <motion.div className={className} initial={{ opacity: 0, y, filter: "blur(6px)" }} whileInView={{ opacity: 1, y: 0, filter: "blur(0px)" }}
      viewport={{ once: true, margin: "-60px" }} transition={{ duration: 0.6, delay, ease: [0.2, 0.8, 0.2, 1] }}>
      {children}
    </motion.div>
  );
}

/** Card that tilts toward the pointer. */
export function Tilt({ children, className, max = 6 }: { children: React.ReactNode; className?: string; max?: number }) {
  const x = useMotionValue(0.5), y = useMotionValue(0.5);
  const rx = useSpring(useTransform(y, [0, 1], [max, -max]), { stiffness: 200, damping: 18 });
  const ry = useSpring(useTransform(x, [0, 1], [-max, max]), { stiffness: 200, damping: 18 });
  const reduce = useCalm();
  return (
    <motion.div className={className} style={reduce ? undefined : { rotateX: rx, rotateY: ry, transformPerspective: 900 }}
      onPointerMove={(e) => { const r = e.currentTarget.getBoundingClientRect(); x.set((e.clientX - r.left) / r.width); y.set((e.clientY - r.top) / r.height); }}
      onPointerLeave={() => { x.set(0.5); y.set(0.5); }}>
      {children}
    </motion.div>
  );
}

/** Horizontal bar that fills when visible. */
export function FillBar({ value, max = 1, className, color = "bg-hi", delay = 0 }: { value: number; max?: number; className?: string; color?: string; delay?: number }) {
  return (
    <div className={cn("h-2 overflow-hidden rounded-full bg-paper-2", className)}>
      <motion.div className={cn("h-full rounded-full", color)} initial={{ width: 0 }} whileInView={{ width: `${Math.max(0, Math.min(1, value / max)) * 100}%` }}
        viewport={{ once: true }} transition={{ duration: 1, delay, ease: [0.2, 0.8, 0.2, 1] }} />
    </div>
  );
}

/** Semi-circular gauge. */
export function Gauge({ value, max = 4, color = "#ffe14d", size = 120, label }: { value: number; max?: number; color?: string; size?: number; label?: React.ReactNode }) {
  const r = 46, c = Math.PI * r;
  return (
    <div className="relative" style={{ width: size, height: size * 0.62 }}>
      <svg viewBox="0 0 110 62" className="h-full w-full">
        <path d="M9 56 A46 46 0 0 1 101 56" fill="none" stroke="#1d2558" strokeWidth="9" strokeLinecap="round" />
        <motion.path d="M9 56 A46 46 0 0 1 101 56" fill="none" stroke={color} strokeWidth="9" strokeLinecap="round"
          strokeDasharray={c} initial={{ strokeDashoffset: c }} animate={{ strokeDashoffset: c * (1 - value / max) }} transition={{ duration: 1.4, ease: [0.2, 0.8, 0.2, 1], delay: 0.2 }} />
      </svg>
      {label && <div className="absolute inset-x-0 bottom-0 text-center">{label}</div>}
    </div>
  );
}
