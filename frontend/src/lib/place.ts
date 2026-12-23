/** Where one stood on each page. The back button, the arrow back and a reload lead to that place again; every other link leads to the top.
 *  Pages fetch their content after they have opened, so the browser alone would give up while they are still short. Numbers and paths only, on this device, until the tab is closed. */
const KEY = "margin-places", HANDS = ["wheel", "touchstart", "pointerdown", "keydown"];
const ANY = "*";
let places: Record<string, number> = {}, at = "", address = "", back = "", held = false, stop = () => {};

/** An arrow back to this page was pressed. */
export function comingBack(path: string) { back = path; }
/** The browser's own back or forward. What it scrolls until the page is there says nothing about the page that is left. A layer that closes this way stays on the same page. */
export function popped() { if (window.location.pathname !== address) { back = ANY; held = true; } }

/** Goes down as far as the page is long, again and again while it grows. Whoever scrolls, taps or types in the meantime stays where they are. */
function stand(y: number) {
  const go = () => {
    const most = document.documentElement.scrollHeight - window.innerHeight;
    if (most >= y || most > 100) window.scrollTo(0, Math.min(y, most));
    if (most >= y && document.fonts.status !== "loading") stop(); // with the page's own letters everything above gets a little longer or shorter
  };
  const seen = new ResizeObserver(go), late = setTimeout(() => stop(), 6000);
  const end = () => { seen.disconnect(); clearTimeout(late); HANDS.forEach((e) => window.removeEventListener(e, end)); };
  HANDS.forEach((e) => window.addEventListener(e, end, { passive: true }));
  stop = end; seen.observe(document.body); go();
}

/** This page is in its place now. The router leaves out the way to the top while a new page is still short, and once its content is there
 *  the browser (scroll anchoring) goes back down to where the last page stood, unless something has scrolled on purpose. */
export function arrive(path: string) {
  const y = back === ANY || back === path ? places[path] : 0;
  stop(); back = ""; held = false; at = path; address = window.location.pathname;
  if (y) stand(y); else if (!window.location.hash) window.scrollTo(0, 0);
}

/** A page with panels (an essay on a phone) always opens with the first, "". What is scrolled in another one isn't the place to return to. */
export function within(panel: string) { at = at.replace(/#.*/, "") + (panel && "#" + panel); }

/** The first page of a visit, or the same one after a reload. */
export function begin(path: string) {
  const scrolled = () => { if (!held) places[at] = Math.round(window.scrollY); };
  const keep = () => { try { sessionStorage.setItem(KEY, JSON.stringify(places)); } catch { /* a browser that keeps nothing: a reload leads to the top */ } };
  at = path; address = window.location.pathname;
  try { places = JSON.parse(sessionStorage.getItem(KEY) || "{}"); } catch { places = {}; }
  const how = (performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined)?.type;
  if ((how === "reload" || how === "back_forward") && places[path] && window.scrollY < 100) stand(places[path]);
  window.addEventListener("scroll", scrolled, { passive: true }); window.addEventListener("pagehide", keep); document.addEventListener("visibilitychange", keep);
  return () => { stop(); window.removeEventListener("scroll", scrolled); window.removeEventListener("pagehide", keep); document.removeEventListener("visibilitychange", keep); };
}
