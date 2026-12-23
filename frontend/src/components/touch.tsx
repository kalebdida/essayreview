"use client";
import * as React from "react";

const WORKS = "a, button, input, textarea, select, label, summary, [contenteditable], [role=button], [role=option], [role=radio], [role=tab], [role=switch]";
const byFinger = (e: Event) => { const how = (e as PointerEvent).pointerType; return how === "touch" || how === "pen"; };

/** Under a finger MARGIN behaves like an app. Chrome looks up a word that is tapped, unless the page answers the tap itself, and shows its own menu for a
 *  link or a picture that is held. What can be selected at all is decided in globals.css. */
export function LikeAnApp() {
  React.useEffect(() => {
    const tap = (e: MouseEvent) => { if (byFinger(e) && !(e.target as Element).closest?.(WORKS)) e.preventDefault(); };
    const hold = (e: MouseEvent) => { if (byFinger(e) && (e.target as Element).closest?.("a, button, canvas, img, svg")) e.preventDefault(); };
    const nothing = () => {}; // iPhones show the pressed state only on pages that listen for touches
    document.addEventListener("click", tap); document.addEventListener("contextmenu", hold); document.addEventListener("touchstart", nothing, { passive: true });
    return () => { document.removeEventListener("click", tap); document.removeEventListener("contextmenu", hold); document.removeEventListener("touchstart", nothing); };
  }, []);
  return null;
}
