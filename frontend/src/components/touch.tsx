"use client";
import * as React from "react";

const WORKS = "a, button, input, textarea, select, label, summary, [contenteditable], [role=button], [role=option], [role=radio], [role=tab], [role=switch]";
const byFinger = (e: Event) => { const how = (e as PointerEvent).pointerType; return how === "touch" || how === "pen"; };

/** While a page slides in, the browser takes no press on it: it lands on the empty background. Such a press ends the slide, and reaches what lies there.
 *  Not in the first moment, when nobody can have seen the new page yet. */
function pressesCount() {
  const d = document as any, nowhere = (e: Event) => e.target === d.body || e.target === d.documentElement;
  const ran = () => Math.max(0, ...d.getAnimations().filter((a: any) => a.effect?.pseudoElement?.startsWith("::view-transition-new")).map((a: any) => Number(a.currentTime) || 0));
  let through = false;
  const down = (e: PointerEvent) => { const slide = nowhere(e) && (d.activeViewTransition ?? d.__reactViewTransition); through = !!slide && ran() > 140; if (through) slide.skipTransition(); };
  const click = (e: MouseEvent) => {
    if (!through || !nowhere(e)) return;
    through = false;
    const what = d.elementFromPoint(e.clientX, e.clientY)?.closest(WORKS) as HTMLElement | null;
    what?.focus({ preventScroll: true }); what?.click();
  };
  d.addEventListener("pointerdown", down, true); d.addEventListener("click", click);
  return () => { d.removeEventListener("pointerdown", down, true); d.removeEventListener("click", click); };
}

/** Under a finger MARGIN behaves like an app. Chrome looks up a word that is tapped, unless the page answers the tap itself, and shows its own menu for a
 *  link or a picture that is held. What can be selected at all is decided in globals.css. */
export function LikeAnApp() {
  React.useEffect(pressesCount, []);
  React.useEffect(() => {
    const tap = (e: MouseEvent) => { if (byFinger(e) && !(e.target as Element).closest?.(WORKS)) e.preventDefault(); };
    const hold = (e: MouseEvent) => { if (byFinger(e) && (e.target as Element).closest?.("a, button, canvas, img, svg")) e.preventDefault(); };
    const nothing = () => {}; // iPhones show the pressed state only on pages that listen for touches
    document.addEventListener("click", tap); document.addEventListener("contextmenu", hold); document.addEventListener("touchstart", nothing, { passive: true });
    return () => { document.removeEventListener("click", tap); document.removeEventListener("contextmenu", hold); document.removeEventListener("touchstart", nothing); };
  }, []);
  return null;
}
