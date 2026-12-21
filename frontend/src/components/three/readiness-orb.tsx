"use client";
import { MeshDistortMaterial } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import * as React from "react";
import * as THREE from "three";

/**
 * The report's readiness, as an object: a liquid orb whose colour and calm reflect the readiness
 * level (turbulent pink when not ready, still mint when ready), orbited by one small bead per
 * finding: mint for strengths and pink for issues.
 */
const LEVEL: Record<string, { color: string; distort: number; speed: number }> = {
  not_ready: { color: "#ff6fae", distort: 0.55, speed: 3.2 },
  needs_revision: { color: "#ffa34d", distort: 0.42, speed: 2.4 },
  nearly_ready: { color: "#ffe14d", distort: 0.3, speed: 1.6 },
  ready: { color: "#5fe8b5", distort: 0.16, speed: 1 },
};

function Beads({ strengths, issues }: { strengths: number; issues: number }) {
  const g = React.useRef<THREE.Group>(null);
  const beads = React.useMemo(() => {
    const all = [...Array(strengths).fill("#5fe8b5"), ...Array(issues).fill("#ff6fae")];
    return all.map((c, i) => ({ c, a: (i / Math.max(1, all.length)) * Math.PI * 2, r: 1.55 + (i % 2) * 0.22, tilt: (i % 3 - 1) * 0.35 }));
  }, [strengths, issues]);
  useFrame((_, dt) => { if (g.current) g.current.rotation.y += dt * 0.35; });
  return (
    <group ref={g} rotation={[0.35, 0, 0.1]}>
      {beads.map((b, i) => (
        <mesh key={i} position={[Math.cos(b.a) * b.r, Math.sin(b.a * 2) * 0.12 + b.tilt * 0.4, Math.sin(b.a) * b.r]}>
          <sphereGeometry args={[0.075, 16, 16]} />
          <meshStandardMaterial color={b.c} emissive={b.c} emissiveIntensity={0.9} />
        </mesh>
      ))}
    </group>
  );
}

function Orb({ level }: { level: string }) {
  const m = React.useRef<THREE.Mesh>(null);
  const cfg = LEVEL[level] || LEVEL.needs_revision;
  useFrame((s, dt) => { if (m.current) { m.current.rotation.y += dt * 0.25; m.current.position.y = Math.sin(s.clock.elapsedTime * 0.9) * 0.06; } });
  return (
    <mesh ref={m} scale={1.05}>
      <icosahedronGeometry args={[1, 24]} />
      <MeshDistortMaterial color={cfg.color} emissive={cfg.color} emissiveIntensity={0.18} roughness={0.25} metalness={0.15} distort={cfg.distort} speed={cfg.speed} />
    </mesh>
  );
}

export default function ReadinessOrb({ level, strengths, issues }: { level: string; strengths: number; issues: number }) {
  const [reduced, setReduced] = React.useState(false);
  React.useEffect(() => { setReduced(window.matchMedia("(prefers-reduced-motion: reduce)").matches); }, []);
  return (
    <Canvas dpr={[1, 1.5]} camera={{ position: [0, 0.3, 4.6], fov: 40 }} frameloop={reduced ? "demand" : "always"} gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}>
      <ambientLight intensity={0.5} />
      <directionalLight position={[3, 4, 4]} intensity={2.2} />
      <pointLight position={[-3, -2, 2]} intensity={8} color="#7cc4ff" />
      <Orb level={level} />
      <Beads strengths={strengths} issues={issues} />
    </Canvas>
  );
}
