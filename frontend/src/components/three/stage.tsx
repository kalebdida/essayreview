"use client";
import { Canvas, type CanvasProps } from "@react-three/fiber";
import * as React from "react";
import { cn } from "@/lib/api";

let able: boolean | null = null;
/** Old phones, and browsers whose graphics are switched off, draw nothing in 3D. */
function draws3d(): boolean {
  if (able === null) try { const gl = document.createElement("canvas").getContext("webgl2"); able = !!gl; gl?.getExtension("WEBGL_lose_context")?.loseContext(); } catch { able = false; }
  return able;
}

class Guard extends React.Component<{ instead: React.ReactNode; children: React.ReactNode }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError() { return { broken: true }; }
  render() { return this.state.broken ? this.props.instead : this.props.children; }
}

/** A 3D scene, or something flat `instead` where 3D isn't possible. A picture never keeps a page from opening. */
export function Stage({ instead, ...scene }: CanvasProps & { instead: React.ReactNode }) {
  return draws3d() ? <Guard instead={instead}><Canvas {...scene} /></Guard> : <>{instead}</>;
}

const MARKED: Record<number, string> = { 2: "#5fe8b5", 5: "#ffe14d", 9: "#ff6fae" };
/** A draft and the strokes a reader leaves on it, without 3D. */
export function FlatPages({ many = false }: { many?: boolean }) {
  return (
    <div className="relative h-full w-full overflow-hidden" aria-hidden><div className="absolute inset-0 flex items-center justify-center">
      {(many ? [-13, 3, 15] : [-4]).map((turn, k) => (
        <div key={turn} className={cn("h-[82%]", many && "-mx-7 h-[62%]", many && k === 1 && "z-10 h-[78%]")} style={{ animation: `float ${6 + k}s ease-in-out infinite` }}>
          <svg viewBox="0 0 110 150" className="h-full w-auto" style={{ rotate: `${turn}deg`, filter: "drop-shadow(0 18px 24px rgb(0 0 0 / .45))" }}>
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
