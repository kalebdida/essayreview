"use client";
/** Where one is in the lesson. The highlighter moves on by itself while the page is read. */
import * as React from "react";
import { cn } from "@/lib/api";
import { drop } from "@/lib/water";

export type Stop = [id: string, name: string];

export function Way({ stops, done }: { stops: Stop[]; done: boolean }) {
  const [at, setAt] = React.useState(stops[0][0]), [stuck, setStuck] = React.useState(false), i = stops.findIndex(([id]) => id === at), box = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => {
    const look = () => {
      setAt(stops.reduce((now, [id]) => ((document.getElementById(id)?.getBoundingClientRect().top ?? Infinity) < window.innerHeight * 0.45 ? id : now), stops[0][0]));
      setStuck((box.current?.getBoundingClientRect().top ?? 999) < 100);
    };
    look(); window.addEventListener("scroll", look, { passive: true }); window.addEventListener("resize", look);
    return () => { window.removeEventListener("scroll", look); window.removeEventListener("resize", look); };
  }, [stops]);
  return (
    <div ref={box} className="no-print sticky top-[calc(var(--bar,84px)+.2rem)] z-30 mb-9 w-fit max-w-full transition-[top] duration-300 md:mb-12">
      {/* The text fades out before it runs under the bar */}
      <span aria-hidden className={cn("pointer-events-none absolute -left-[50vw] -top-24 bottom-[-1.6rem] -z-10 w-[200vw] bg-gradient-to-b from-paper/[.97] from-70% to-transparent transition-opacity duration-300", stuck ? "opacity-100" : "opacity-0")} />
      <nav aria-label="In this lesson" className="overflow-x-auto rounded-full border border-rule/80 bg-paper/95 px-3 py-1.5 md:px-4">
        <div className="flex items-center gap-1 md:gap-2">{stops.map(([id, name], n) => (
          <button key={id} type="button" aria-current={id === at ? "step" : undefined} onClick={(e) => { document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" }); drop(e.clientX || 80, e.clientY || 80, 1); }}
            className={cn("way focus-ring min-h-10 shrink-0 rounded-[.3rem] px-2.5 text-base font-bold md:px-3.5 md:text-lg", (n < i || done) && "done", id !== at && "text-ink-2 hover:text-ink")}>{name}</button>))}</div>
      </nav>
    </div>);
}
