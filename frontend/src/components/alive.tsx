"use client";
import * as React from "react";
import { drop } from "@/lib/water";

const LEAN = 5; // degrees at the edge of a card

/** One pair of ears for the whole site: cards (.lift) lean towards the pointer, and the water moves where somebody presses or passes. */
export function Alive() {
  React.useEffect(() => {
    let card: HTMLElement | null = null, x = 0, y = 0, last = 0;
    const move = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      const now = (e.target as Element).closest?.<HTMLElement>(".lift") ?? null;
      if (card && card !== now) { card.style.removeProperty("--rx"); card.style.removeProperty("--ry"); }
      card = now;
      if (card && card.offsetHeight < 420) { // a big panel would only make people seasick
        const r = card.getBoundingClientRect();
        card.style.setProperty("--ry", `${((e.clientX - r.left) / r.width - 0.5) * 2 * LEAN}deg`);
        card.style.setProperty("--rx", `${(0.5 - (e.clientY - r.top) / r.height) * 2 * LEAN}deg`);
      }
      if (Math.hypot(e.clientX - x, e.clientY - y) > 150 && e.timeStamp - last > 140) { drop(e.clientX, e.clientY, 0.22); x = e.clientX; y = e.clientY; last = e.timeStamp; }
    };
    const press = (e: PointerEvent) => drop(e.clientX, e.clientY, (e.target as Element).closest?.("a, button, [role=option], [role=radio], label, summary") ? 1.15 : 0.7);
    window.addEventListener("pointermove", move, { passive: true });
    window.addEventListener("pointerdown", press, { passive: true });
    return () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerdown", press); };
  }, []);
  return null;
}
