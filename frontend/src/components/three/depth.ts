/** Whether this device draws the scenes in 3D. Each device decides for itself; nothing about it is sent anywhere. */
import * as React from "react";

export type Depth = "auto" | "always" | "never";
const KEY = "margin-3d", FOR = 7 * 86_400_000; // a device that was too slow is tried again after a week
const SOFTWARE = /swiftshader|llvmpipe|softpipe|software|basic render/i; // drawn by the processor, for want of a graphics chip: it would slow down every page

let able: boolean | null = null, chip = true;
function look() {
  if (able !== null) return;
  try { // old phones, and browsers whose graphics are switched off, have no 3D at all
    const gl = document.createElement("canvas").getContext("webgl2");
    able = !!gl;
    if (!gl) return;
    let name = String(gl.getParameter(gl.RENDERER));
    const more = /webkit/i.test(name) && gl.getExtension("WEBGL_debug_renderer_info"); // Chrome says who draws only here
    if (more) name = String(gl.getParameter(more.UNMASKED_RENDERER_WEBGL));
    chip = !SOFTWARE.test(name);
    gl.getExtension("WEBGL_lose_context")?.loseContext();
  } catch { able = false; }
}

// Kept on the device: "always", "never", or the moment when 3D turned out to be too slow here.
let here = ""; // for a browser that keeps nothing: until the page is left
const kept = () => { try { return localStorage.getItem(KEY) || here; } catch { return here; } };
const heard = new Set<() => void>();
function keep(v: string) {
  try { if (v) localStorage.setItem(KEY, v); else localStorage.removeItem(KEY); } catch { here = v; }
  heard.forEach((f) => f());
}

function state() {
  look();
  const v = kept(), choice = v === "always" || v === "never" ? v : "auto";
  return `${choice}:${!able ? "none" : choice === "never" ? "off" : choice === "auto" && (!chip || Date.now() - Number(v) < FOR) ? "slow" : "3d"}`;
}
const listen = (f: () => void) => { heard.add(f); window.addEventListener("storage", f); return () => { heard.delete(f); window.removeEventListener("storage", f); }; }; // "storage": chosen in another window

/** `choice`: what was chosen in the settings; `how`: what this device does, and why if it doesn't draw in 3D. */
export function useDepth() {
  const [choice, how] = React.useSyncExternalStore(listen, state, () => "auto:3d").split(":");
  return { choice: choice as Depth, how: how as "3d" | "none" | "off" | "slow", choose: (d: Depth) => keep(d === "auto" ? "" : d) };
}

/** The scenes stutter here: flat pictures from now on, unless someone has chosen 3D. */
export function tooSlow() { if (state() === "auto:3d") keep(String(Date.now())); }
