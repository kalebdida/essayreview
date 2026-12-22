"use client";
import { Float } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";
import * as React from "react";
import * as THREE from "three";
import { FlatPages, Stage } from "./stage";

/**
 * Shown while a review runs: a page of the student's draft floats in space while a highlighter
 * sweeps down it. Lines it passes are marked mint (works) or pink (needs work), then fade, a
 * visual stand-in for the model reading line by line.
 */
const LINES = 16;

function Page({ phase }: { phase: number }) {
  const bar = React.useRef<THREE.Mesh>(null);
  const lineMats = React.useRef<THREE.MeshBasicMaterial[]>([]);
  const widths = React.useMemo(() => Array.from({ length: LINES }, (_, i) => (i % 6 === 5 ? 0.45 : 0.78 + ((i * 37) % 17) / 100)), []);
  const verdict = React.useMemo(() => Array.from({ length: LINES }, (_, i) => ((i * 7 + 3) % 5 === 0 ? "#ff6fae" : (i * 11) % 7 === 0 ? "#5fe8b5" : null)), []);
  const base = new THREE.Color("#3a4690"), tmp = new THREE.Color();
  useFrame((s) => {
    const t = (s.clock.elapsedTime * 0.22 + phase) % 1;
    const y = 0.82 - t * 1.64;
    if (bar.current) bar.current.position.y = y;
    lineMats.current.forEach((m, i) => {
      if (!m) return;
      const ly = 0.75 - i * 0.1;
      const passed = ly > y;
      const c = verdict[i];
      const target = passed && c ? tmp.set(c) : base;
      m.color.lerp(target, 0.08);
    });
  });
  return (
    <group>
      <mesh>
        <boxGeometry args={[1.5, 2, 0.02]} />
        <meshStandardMaterial color="#1d2558" roughness={0.6} emissive="#151c45" emissiveIntensity={0.6} />
      </mesh>
      {widths.map((w, i) => (
        <mesh key={i} position={[-0.6 + (w * 1.2) / 2, 0.75 - i * 0.1, 0.012]}>
          <planeGeometry args={[w * 1.2, 0.03]} />
          <meshBasicMaterial ref={(m) => { if (m) lineMats.current[i] = m; }} color="#3a4690" />
        </mesh>
      ))}
      <mesh ref={bar} position={[0, 0.8, 0.02]}>
        <planeGeometry args={[1.38, 0.09]} />
        <meshBasicMaterial color="#ffe14d" transparent opacity={0.55} blending={THREE.AdditiveBlending} />
      </mesh>
    </group>
  );
}

export default function ReadingScene() {
  return (
    <Stage instead={<FlatPages />} dpr={[1, 1.5]} camera={{ position: [0, 0, 3.5], fov: 40 }} gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}>
      <ambientLight intensity={0.8} />
      <directionalLight position={[2, 3, 4]} intensity={1.5} />
      <Float speed={1.4} rotationIntensity={0.5} floatIntensity={0.5}>
        <group rotation={[-0.12, -0.35, 0.04]}><Page phase={0} /></group>
      </Float>
    </Stage>
  );
}
