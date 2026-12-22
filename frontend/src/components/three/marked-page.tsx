"use client";
import { useFrame, type ThreeEvent } from "@react-three/fiber";
import * as React from "react";
import * as THREE from "three";
import { Stage } from "./stage";

/**
 * The finished report as an object: the student's own draft on a sheet of paper. Every line has the length it has in
 * the essay, and every highlighter stroke lies where that note is. The sheet turns towards the pointer; a stroke
 * lifts off the paper under it and opens its note when chosen.
 */
export type PageMark = { id: string; start: number; end: number; color: string };
type Line = { start: number; end: number; y: number };
const W = 1.72, H = 2.4, INNER = 1.36, TOP = 1.04, USABLE = 2.08;

/** Wrap the text the way a page would, at word boundaries, choosing a line length that makes it fill the sheet. */
function layOut(text: string): { lines: Line[]; per: number; step: number } {
  const paras: { s: number; t: string }[] = [];
  for (const m of text.matchAll(/[^\n]+/g)) if (m[0].trim()) paras.push({ s: m.index!, t: m[0] });
  const chars = paras.reduce((n, p) => n + p.t.length, 0);
  const per = Math.max(34, Math.min(78, Math.round(Math.sqrt(chars * 1.9))));
  const lines: Line[] = [];
  let row = 0;
  for (const p of paras) {
    let a = 0;
    while (a < p.t.length) {
      let b = Math.min(p.t.length, a + per);
      if (b < p.t.length) { const cut = p.t.lastIndexOf(" ", b); if (cut > a) b = cut + 1; }
      lines.push({ start: p.s + a, end: p.s + b, y: row });
      row += 1; a = b;
    }
    row += 0.8;
  }
  const step = Math.min(0.105, USABLE / Math.max(1, row));
  return { lines: lines.map((l) => ({ ...l, y: TOP - l.y * step })), per, step };
}

function Stroke({ x, y, w, h, color, delay, still, lifted, onOver, onOut, onPick }: {
  x: number; y: number; w: number; h: number; color: string; delay: number; still: boolean; lifted: boolean; onOver: () => void; onOut: () => void; onPick: () => void;
}) {
  const g = React.useRef<THREE.Group>(null);
  const born = React.useRef<number | null>(null);
  useFrame((s, dt) => {
    if (!g.current) return;
    born.current ??= s.clock.elapsedTime;
    const t = still ? 1 : Math.min(1, Math.max(0, (s.clock.elapsedTime - born.current - delay) / 0.45));
    g.current.scale.x = Math.max(0.001, 1 - (1 - t) ** 3); // drawn from the left, like a pen
    g.current.position.z = THREE.MathUtils.lerp(g.current.position.z, lifted ? 0.16 : 0.035, Math.min(1, dt * 10));
  });
  const stop = (f: () => void) => (e: ThreeEvent<PointerEvent | MouseEvent>) => { e.stopPropagation(); f(); };
  return (
    <group ref={g} position={[x, y, 0.035]} scale={[still ? 1 : 0.001, 1, 1]}>
      <mesh position={[w / 2, 0, 0]} rotation={[0, 0, 0.004]} onPointerOver={stop(onOver)} onPointerOut={stop(onOut)} onClick={stop(onPick)}>
        <planeGeometry args={[w, h]} />
        <meshBasicMaterial color={color} toneMapped={false} />
      </mesh>
      <mesh position={[w / 2, 0, 0.002]}>
        <planeGeometry args={[Math.max(0.01, w - 0.02), h * 0.22]} />
        <meshBasicMaterial color="#1b2150" transparent opacity={0.75} toneMapped={false} />
      </mesh>
    </group>
  );
}

/** Where the lines of the essay and the strokes of the notes lie on the sheet. */
function useSheet(text: string, marks: PageMark[]) {
  const { lines, per, step } = React.useMemo(() => layOut(text), [text]);
  const strokes = React.useMemo(() => {
    const out: { key: string; id: string; color: string; x: number; y: number; w: number; order: number }[] = [];
    const sorted = [...marks].sort((a, b) => a.start - b.start);
    sorted.forEach((m, order) => lines.forEach((l, i) => {
      const a = Math.max(m.start, l.start), b = Math.min(m.end, l.end);
      if (b - a < 2) return;
      out.push({ key: `${m.id}-${i}`, id: m.id, color: m.color, x: -INNER / 2 + ((a - l.start) / per) * INNER, y: l.y, w: ((b - a) / per) * INNER, order });
    }));
    return out;
  }, [marks, lines, per]);
  return { lines: lines.map((l) => ({ ...l, w: Math.max(0.03, ((l.end - l.start) / per) * INNER) })), strokes, step };
}

/** The same sheet without 3D. */
function FlatSheet({ text, marks, onPick }: { text: string; marks: PageMark[]; onPick: (id: string) => void }) {
  const { lines, strokes, step } = useSheet(text, marks);
  const thick = Math.min(0.022, step * 0.28), high = Math.min(0.082, step * 0.86);
  return (
    <svg viewBox={`${-W / 2 - 0.12} ${-H / 2 - 0.08} ${W + 0.24} ${H + 0.16}`} className="mx-auto h-full w-auto -rotate-2">
      <rect x={-W / 2 + 0.05} y={-H / 2 + 0.05} width={W} height={H} fill="#2a3478" transform="rotate(3)" />
      <rect x={-W / 2} y={-H / 2} width={W} height={H} fill="#f4efe1" /><rect x={-INNER / 2 - 0.094} y={-H / 2} width={0.008} height={H} fill="#ff9cc6" />
      {lines.map((l, i) => <rect key={i} x={-INNER / 2} y={-l.y - thick / 2} width={l.w} height={thick} fill="#b9b6c9" />)}
      {strokes.map((k) => <rect key={k.key} x={k.x} y={-k.y - high / 2} width={k.w} height={high} fill={k.color} opacity={0.8} className="drawn cursor-pointer hover:opacity-100" style={{ animationDelay: `${0.35 + k.order * 0.16}s` }} onClick={() => onPick(k.id)} />)}
    </svg>
  );
}

function Sheet({ text, marks, onPick, still }: { text: string; marks: PageMark[]; onPick: (id: string) => void; still: boolean }) {
  const g = React.useRef<THREE.Group>(null);
  const [over, setOver] = React.useState<string | null>(null);
  const { lines, strokes, step } = useSheet(text, marks);
  useFrame((s, dt) => {
    if (!g.current || still) return;
    const k = Math.min(1, dt * 4), t = s.clock.elapsedTime;
    g.current.rotation.y = THREE.MathUtils.lerp(g.current.rotation.y, -0.3 + s.pointer.x * 0.42, k);
    g.current.rotation.x = THREE.MathUtils.lerp(g.current.rotation.x, -0.08 - s.pointer.y * 0.26, k);
    g.current.position.y = Math.sin(t * 0.8) * 0.03;
  });
  React.useEffect(() => { document.body.style.cursor = over ? "pointer" : ""; return () => { document.body.style.cursor = ""; }; }, [over]);
  return (
    <group ref={g} rotation={[-0.08, -0.3, 0.035]}>
      <mesh position={[0.1, -0.05, -0.09]} rotation={[0, 0, -0.06]}><boxGeometry args={[W, H, 0.012]} /><meshStandardMaterial color="#2a3478" roughness={0.9} /></mesh>
      <mesh><boxGeometry args={[W, H, 0.014]} /><meshStandardMaterial color="#f4efe1" roughness={0.95} /></mesh>
      <mesh position={[-INNER / 2 - 0.09, 0, 0.009]}><planeGeometry args={[0.008, H]} /><meshBasicMaterial color="#ff9cc6" /></mesh>
      {lines.map((l, i) => <mesh key={i} position={[-INNER / 2 + l.w / 2, l.y, 0.01]}><planeGeometry args={[l.w, Math.min(0.022, step * 0.28)]} /><meshBasicMaterial color="#b9b6c9" /></mesh>)}
      {strokes.map((k) => (
        <Stroke key={k.key} x={k.x} y={k.y} w={k.w} h={Math.min(0.082, step * 0.86)} color={k.color} delay={0.35 + k.order * 0.16} still={still} lifted={over === k.id}
          onOver={() => setOver(k.id)} onOut={() => setOver(null)} onPick={() => onPick(k.id)} />))}
    </group>
  );
}

export default function MarkedPage({ text, marks, onPick }: { text: string; marks: PageMark[]; onPick: (id: string) => void }) {
  const [still, setStill] = React.useState<boolean | null>(null);
  React.useEffect(() => { setStill(window.matchMedia("(prefers-reduced-motion: reduce)").matches); }, []);
  if (still === null) return null;
  return (
    <Stage instead={<FlatSheet text={text} marks={marks} onPick={onPick} />} dpr={[1, 2]} camera={{ position: [0, 0, 4.3], fov: 38 }} frameloop={still ? "demand" : "always"} gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}>
      <ambientLight intensity={1.5} />
      <directionalLight position={[2, 3, 4]} intensity={1.6} />
      <Sheet text={text} marks={marks} onPick={onPick} still={still} />
    </Stage>
  );
}
