import { line } from "@/lib/api";
import { notice } from "./notice";

// On a free host MARGIN falls asleep when nobody has been there for a quarter of an hour, and needs about half a minute to wake up.
// The host holds every question until MARGIN can answer it, so nothing gets lost. But whoever waits should know why.
const MAY_SLEEP = 10 * 60_000;
const PATIENCE = 45; // times two seconds
const pause = (ms: number) => new Promise((f) => setTimeout(f, ms));

/** Asked for a page, the host doesn't hold the question but says at once that MARGIN is still starting. (public/sw.js and waking.html look for the same mark.) */
function asleep() {
  const limit = new AbortController();
  setTimeout(() => limit.abort(), 8000);
  return fetch("/api/live", { headers: { Accept: "text/html" }, cache: "no-store", signal: limit.signal })
    .then((r) => r.status === 503 && (r.headers.get("x-render-routing") || "").startsWith("hibernate"), () => false);
}

let knocking = false;
async function knock() {
  if (knocking) return;
  knocking = true;
  line.heard = Date.now();
  if (await asleep()) {
    notice("waking", { text: "MARGIN was asleep and is waking up. This takes about half a minute.", good: true, stay: true, busy: true });
    let n = 0;
    do await pause(2000); while (++n < PATIENCE && await asleep());
    notice("waking", n < PATIENCE ? null : { text: "MARGIN hasn't woken up yet. Please try again in a few minutes.", stay: true });
  }
  knocking = false;
}

/** Wakes MARGIN as soon as someone comes back to a page they left open, and says so whenever an answer takes long because it was asleep. */
export function keepInTouch() {
  const back = () => { if (!document.hidden && Date.now() - line.heard > MAY_SLEEP) knock(); };
  line.slow = knock;
  document.addEventListener("visibilitychange", back);
  window.addEventListener("pointerdown", back);
  window.addEventListener("keydown", back);
  return () => {
    line.slow = () => {};
    document.removeEventListener("visibilitychange", back);
    window.removeEventListener("pointerdown", back);
    window.removeEventListener("keydown", back);
  };
}
