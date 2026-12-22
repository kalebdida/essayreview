"use client";
import { Canvas, useFrame, type CanvasProps } from "@react-three/fiber";
import * as React from "react";
import { tooSlow, useDepth } from "@/components/three/depth";
import { cn } from "@/lib/api";

class Guard extends React.Component<{ instead: React.ReactNode; children: React.ReactNode }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError() { return { broken: true }; }
  render() { return this.state.broken ? this.props.instead : this.props.children; }
}

let away = 0; // when someone last left or came back: nothing is drawn while nobody looks
if (typeof document !== "undefined") document.addEventListener("visibilitychange", () => { away = performance.now(); });

/** Counts the pictures a device manages. Fewer than ten a second for six seconds, and it gets the flat version. */
function Pace() {
  const p = React.useRef({ from: 0, last: 0, n: 0, slow: 0 }).current;
  useFrame(() => {
    const t = performance.now();
    if (!p.last || away > p.last) Object.assign(p, { from: t + 1500, n: 0, slow: 0 }); // the first moments don't count
    p.last = t;
    if (t < p.from) return;
    p.n++;
    if (t - p.from < 3000) return;
    p.slow = p.n < 30 ? p.slow + 1 : 0;
    if (p.slow > 1) tooSlow();
    Object.assign(p, { from: t, n: 0 });
  });
  return null;
}

/** A 3D scene, or something flat `instead` where 3D isn't possible, or too slow. A picture never keeps a page from opening.
 *  `moves`: it is drawn again and again; one that stands still says nothing about how fast the device is. */
export function Stage({ instead, moves, children, ...scene }: CanvasProps & { instead: React.ReactNode; moves?: boolean }) {
  return useDepth().how === "3d" ? <Guard instead={instead}><Canvas {...scene}>{children}{(moves ?? scene.frameloop !== "demand") && <Pace />}</Canvas></Guard> : <>{instead}</>;
}

const MARKED: Record<number, string> = { 2: "#5fe8b5", 5: "#ffe14d", 9: "#ff6fae" };
/** A draft and the strokes a reader leaves on it, without 3D. It is made for devices that draw with their processor: no blurred shadow, and
 *  the six pixels it drifts are twelve small steps instead of sixty pictures a second. On the front page that is 9% of a processor instead of 78%. */
export function FlatPages({ many = false }: { many?: boolean }) {
  return (
    <div className="relative h-full w-full overflow-hidden" aria-hidden><div className="absolute inset-0 flex items-center justify-center">
      {(many ? [-13, 3, 15] : [-4]).map((turn, k) => (
        <div key={turn} className={cn("h-[82%]", many && "-mx-7 h-[62%]", many && k === 1 && "z-10 h-[78%]")} style={{ animation: `float ${6 + k}s steps(12) infinite` }}>
          <svg viewBox="0 0 110 150" className="h-full w-auto" style={{ rotate: `${turn}deg`, boxShadow: "0 18px 24px rgb(0 0 0 / .45)" }}>
            <rect width="110" height="150" rx="1.5" fill="#222b63" /><rect x="15" width=".7" height="150" fill="#ffe14d" opacity=".5" />
            {Array.from({ length: 14 }, (_, i) => {
              const w = i % 5 === 4 ? 38 : 70 + ((i * 37 + k * 11) % 14), color = (!many || k === 1) && MARKED[i];
              return color ? <rect key={i} x="21" y={12 + i * 9.2} width={w} height="5.4" fill={color} className="drawn" style={{ animationDelay: `${0.4 + i * 0.12}s` }} /> : <rect key={i} x="21" y={14 + i * 9.2} width={w} height="1.8" fill="#4a57a8" />;
            })}
          </svg>
        </div>))}
    </div></div>
  );
}
