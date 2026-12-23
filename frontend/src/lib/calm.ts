/** How much moves on this device. Some people ask their device for less movement, and some devices ask for it by themselves to save the battery.
 *  Then things fade in place instead of travelling. Whoever holds the device can choose otherwise in the settings; nothing about it is sent anywhere. */
import * as React from "react";

export type Moves = "auto" | "full" | "calm";
const KEY = "margin-motion", LESS = "(prefers-reduced-motion: reduce)";

/** Runs before the first picture (app/layout.tsx), so nothing sets off and is then held back. globals.css reads what it leaves on the page. */
export const MOTION = `try{var m=localStorage.getItem("${KEY}")}catch(e){}document.documentElement.dataset.motion=m=="full"||m=="calm"?m:matchMedia("${LESS}").matches?"calm":"full"`;

let here = ""; // for a browser that keeps nothing: until the page is left
const kept = () => { try { return localStorage.getItem(KEY) || here; } catch { return here; } };
const heard = new Set<() => void>();
const state = () => {
  const v = kept(), choice = v === "full" || v === "calm" ? v : "auto", asked = window.matchMedia(LESS).matches;
  return `${choice}:${choice === "calm" || (choice === "auto" && asked) ? "calm" : "full"}:${asked}`;
};
const listen = (f: () => void) => {
  const m = window.matchMedia(LESS);
  heard.add(f); m.addEventListener("change", f); window.addEventListener("storage", f); // "storage": chosen in another window
  return () => { heard.delete(f); m.removeEventListener("change", f); window.removeEventListener("storage", f); };
};

/** `choice`: what was chosen here; `calm`: whether things stay in place; `asked`: whether the device itself asks for that. */
export function useMotionChoice() {
  const [choice, how, asked] = React.useSyncExternalStore(listen, state, () => "auto:full:false").split(":");
  return { choice: choice as Moves, calm: how === "calm", asked: asked === "true", choose };
}
export const useCalm = () => useMotionChoice().calm;

export function choose(m: Moves) {
  try { if (m === "auto") localStorage.removeItem(KEY); else localStorage.setItem(KEY, m); } catch { here = m; }
  heard.forEach((f) => f());
}
