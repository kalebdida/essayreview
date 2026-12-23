/** Which way a page lies from another: pages move accordingly (globals.css, "Pages"). */
export const TABS = ["/dashboard", "/write", "/essays", "/projects", "/academy", "/library"];
const DEEP: Record<string, number> = { reviews: 3, privacy: 3, settings: 2, invite: 2, admin: 2, onboarding: 2 };
const depth = (path: string) => { const all = path.split("/").filter(Boolean); return DEEP[all[0]] ? DEEP[all[0]] + all.length - 1 : all.length; };

export function way(from: string, to: string): string[] {
  const path = to.replace(/[?#].*/, "") || from;
  if (path === from) return [];
  const a = TABS.indexOf(from), b = TABS.indexOf(path);
  return [a >= 0 && b >= 0 ? (b > a ? "right" : "left") : depth(path) < depth(from) ? "back" : "forward"];
}
/** The same for the browser's own back and forward. "still": the browser has moved the page itself, under the finger that pulled it. */
export const travelled = (from: string, to: string, moved?: boolean) => moved ? ["still"] : way(from, to).map((w) => (w === "forward" && depth(to) <= depth(from) ? "back" : w));
/** Pages with MARGIN's bars around them. */
export const inside = (path: string) => /^\/(dashboard|write|essays|projects|academy|library|reviews|settings|invite|admin)(\/|$)/.test(path);
/** An essay has a bar of its own on a phone. */
export const essay = (path: string) => /^\/essays\/\d+$/.test(path);

const UP: [RegExp, string, string][] = [[/^\/write\/./, "/write", "Write"], [/^\/(essays|reviews)\/./, "/essays", "Essays"], [/^\/projects\/./, "/projects", "Applications"], [/^\/academy\/./, "/academy", "Academy"], [/^\/library\/./, "/library", "Library"],
  [/^\/admin\/./, "/admin", "Admin"], [/^\/(settings|invite|admin)$/, "/dashboard", "Your desk"]];
/** Where the arrow at the top of a phone leads. */
export const up = (path: string) => { const u = UP.find(([r]) => r.test(path)); return u && { href: u[1], label: u[2] }; };
