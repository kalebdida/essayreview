/** Something falls into the water behind the page (components/three/ink-field.tsx), and rings go out from there. `x`, `y`: where on the screen, in pixels. */
export type Drop = { x: number; y: number; force: number };

const heard = new Set<(d: Drop) => void>();
export const onDrop = (f: (d: Drop) => void) => { heard.add(f); return () => { heard.delete(f); }; };
export const drop = (x: number, y: number, force = 1) => heard.forEach((f) => f({ x, y, force }));

/** From the middle of something on the page. */
export function dropFrom(el: Element | null | undefined, force = 1.2) {
  const r = el?.getBoundingClientRect();
  if (r) drop(r.left + r.width / 2, r.top + r.height / 2, force);
}
