"use client";
import { AnimatePresence, motion, useDragControls, useIsPresent } from "framer-motion";
import * as React from "react";
import { createPortal } from "react-dom";
import { cn } from "@/lib/api";
import { useLayer } from "./ui";

const never = () => () => {}, media = (px: number) => window.matchMedia(`(min-width: ${px}px)`);
/** Whether the window is this wide. From 768 on, a tablet or a computer, things open beside their button; on a phone they come up from the bottom. */
export function useWide(px = 768) {
  const listen = React.useCallback((f: () => void) => { const m = media(px); m.addEventListener("change", f); return () => m.removeEventListener("change", f); }, [px]);
  return React.useSyncExternalStore(listen, () => media(px).matches, () => true);
}

/** Where something opens beside its button: under it, or above it where there is more room. `was`: which of the two it is already. */
function beside(button?: HTMLElement | null, was?: boolean) {
  const b = button?.getBoundingClientRect();
  if (!b) return undefined;
  const below = window.innerHeight - b.bottom, over = was ?? (below < 280 && b.top > below), w = Math.max(b.width, 220);
  const side = b.left + Math.max(w, 340) > window.innerWidth ? { right: Math.max(12, window.innerWidth - b.right) } : { left: Math.max(12, b.left) }; // a calendar is wider than its field
  return { over, away: b.bottom < 0 || b.top > window.innerHeight, style: { ...side, minWidth: w, maxHeight: Math.max(180, Math.min(440, (over ? b.top : below) - 20)), transformOrigin: over ? "bottom" : "top", ...(over ? { bottom: window.innerHeight - b.top + 6 } : { top: b.bottom + 6 }) } };
}

type Props = { label: string; close: () => void; children: React.ReactNode; at?: React.RefObject<HTMLElement | null>; high?: boolean; className?: string };

/** Something to choose or to answer. On a phone it comes up from the bottom, and goes when it is pulled down, at a tap beside it or with the back button.
 *  On a computer it opens beside its button (`at`) or in the middle. `high`: near the top of a phone, for a question that is answered with the keyboard. */
export function Sheet({ open, ...p }: Props & { open: boolean }) {
  const drawn = React.useSyncExternalStore(never, () => true, () => false); // the server has no page to put it on
  return drawn ? createPortal(<AnimatePresence>{open && <Open key="sheet" {...p} />}</AnimatePresence>, document.body) : null;
}

function Open({ label, close, children, at, high, className }: Props) {
  const big = useWide(), near = big && !!at, up = !big && !high, grip = useDragControls();
  const layer = useLayer(useIsPresent(), close, !near);
  const [place, setPlace] = React.useState(() => beside(at?.current)), over = place?.over;
  React.useEffect(() => { window.addEventListener("popstate", close); return () => window.removeEventListener("popstate", close); }, [close]); // where the back button isn't asked first (useLayer), it leaves the page
  React.useEffect(() => { // it stays with its button when the page moves; on a slow device the page may still be moving when it opens
    if (!near) return;
    const follow = (e: Event) => {
      if (e.target instanceof Node && layer.current?.contains(e.target)) return;
      const now = beside(at?.current, over);
      if (!now || now.away) close(); else setPlace(now);
    };
    window.addEventListener("scroll", follow, { capture: true, passive: true }); window.addEventListener("resize", follow);
    return () => { window.removeEventListener("scroll", follow, { capture: true }); window.removeEventListener("resize", follow); };
  }, [near, over, at, close, layer]);
  const from = up ? { y: "100%" } : near ? { opacity: 0, scaleY: 0.92, y: -4 } : { opacity: 0, scale: 0.94, y: 14 }, to = up ? { y: 0 } : near ? { opacity: 1, scaleY: 1, y: 0 } : { opacity: 1, scale: 1, y: 0 };
  return (
    <motion.div className={cn("no-print fixed inset-0 z-[80] text-ink", !near && "bg-[#060922]/70", !near && !up && "flex justify-center px-4", high && !big ? "items-start pt-[14dvh]" : "items-center")}
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: near ? 0.1 : 0.22 }} onClick={close}>
      <motion.div ref={layer} role="dialog" aria-modal="true" aria-label={label} tabIndex={-1} onClick={(e) => e.stopPropagation()} style={near ? place?.style : undefined}
        initial={from} animate={to} exit={from} transition={up ? { type: "spring", stiffness: 460, damping: 42 } : { duration: 0.2, ease: [0.2, 0.8, 0.2, 1] }}
        drag={up ? "y" : false} dragListener={false} dragControls={grip} dragConstraints={{ top: 0, bottom: 0 }} dragElastic={{ top: 0.03, bottom: 0.9 }}
        onDragEnd={(_, i) => { if (i.offset.y > 90 || i.velocity.y > 450) close(); }}
        className={cn("overflow-hidden outline-none", up ? "absolute inset-x-0 bottom-0 flex max-h-[86dvh] flex-col rounded-t-[1.6rem] bg-card pb-[env(safe-area-inset-bottom)]"
          : near ? "absolute flex flex-col rounded-2xl border border-rule bg-card shadow-2xl" : "flex max-h-[86dvh] w-full max-w-md flex-col rounded-[1.6rem] bg-card shadow-2xl", className)}>
        {up && <div onPointerDown={(e) => grip.start(e)} className="flex shrink-0 cursor-grab touch-none justify-center pb-2 pt-3"><span className="h-[5px] w-11 -rotate-1 rounded-full bg-rule" /></div>}
        {children}
      </motion.div>
    </motion.div>);
}
