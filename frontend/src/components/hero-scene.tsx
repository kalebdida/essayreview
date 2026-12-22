"use client";
import { Float } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import * as React from "react";
import * as THREE from "three";
import { FlatPages, Stage } from "./three/stage";

/** Layered manuscript pages drifting in space; highlighter strokes hint at revision. */
function Page({ position, rotation, scale = 1, seed = 0, marked = false }: { position: [number, number, number]; rotation: [number, number, number]; scale?: number; seed?: number; marked?: boolean }) {
  const lines = React.useMemo(() => {
    const rnd = (n: number) => { const x = Math.sin(seed * 999 + n * 77.7) * 10000; return x - Math.floor(x); };
    return Array.from({ length: 14 }, (_, i) => ({ y: 0.62 - i * 0.092, w: i % 5 === 4 ? 0.35 + rnd(i) * 0.3 : 0.7 + rnd(i) * 0.18, hi: marked ? (i === 4 ? "#ffe14d" : i === 9 ? "#ff6fae" : i === 2 ? "#5fe8b5" : null) : (i === 6 && seed % 2 ? "#ffe14d" : null) }));
  }, [seed, marked]);
  return (
    <Float speed={1.1 + seed * 0.15} rotationIntensity={0.25} floatIntensity={0.6}>
      <group position={position} rotation={rotation} scale={scale}>
        <mesh castShadow receiveShadow>
          <boxGeometry args={[1.1, 1.5, 0.008]} />
          <meshStandardMaterial color="#222b63" roughness={0.7} emissive="#141b44" emissiveIntensity={0.8} />
        </mesh>
        <mesh position={[-0.36, 0, 0.006]}>
          <planeGeometry args={[0.006, 1.42]} />
          <meshBasicMaterial color="#ffe14d" transparent opacity={0.5} />
        </mesh>
        {lines.map((l, i) => (
          <mesh key={i} position={[-0.32 + l.w / 2 * 0.95 + 0.02, l.y, 0.006]}>
            <planeGeometry args={[l.w * 0.95 * 0.72, l.hi ? 0.05 : 0.018]} />
            <meshBasicMaterial color={l.hi || "#4a57a8"} transparent opacity={l.hi ? 0.85 : 1} />
          </mesh>
        ))}
        {marked && (
          <mesh position={[0.48, 0.25, 0.007]} rotation={[0, 0, 0.05]}>
            <planeGeometry args={[0.014, 0.3]} />
            <meshBasicMaterial color="#ff6fae" />
          </mesh>
        )}
      </group>
    </Float>
  );
}

function Rig({ reduced }: { reduced: boolean }) {
  const { camera, pointer } = useThree();
  const target = React.useRef(new THREE.Vector3());
  useFrame((_, dt) => {
    if (reduced) return;
    target.current.set(pointer.x * 0.6, pointer.y * 0.35, 5);
    camera.position.lerp(target.current, Math.min(1, dt * 2));
    camera.lookAt(0, 0, 0);
  });
  return null;
}

export default function HeroScene() {
  const [reduced, setReduced] = React.useState(false);
  React.useEffect(() => { setReduced(window.matchMedia("(prefers-reduced-motion: reduce)").matches); }, []);
  return (
    <Stage instead={<FlatPages many />} shadows dpr={[1, 1.75]} camera={{ position: [0, 0, 5], fov: 38 }} frameloop={reduced ? "demand" : "always"} gl={{ antialias: true, alpha: true, powerPreference: "low-power" }}>
      <ambientLight intensity={0.9} color="#c9d2ff" />
      <directionalLight position={[3, 4, 5]} intensity={1.8} castShadow shadow-mapSize={[1024, 1024]} />
      <pointLight position={[-4, -2, 3]} intensity={14} color="#ff6fae" />
      <pointLight position={[4, 2, 2]} intensity={10} color="#ffe14d" />
      <Page position={[-1.6, 0.35, -1.2]} rotation={[0.1, 0.45, -0.12]} seed={1} />
      <Page position={[0.15, -0.05, 0]} rotation={[-0.05, -0.2, 0.06]} scale={1.15} seed={2} marked />
      <Page position={[1.75, 0.55, -1.6]} rotation={[0.15, -0.55, 0.1]} seed={3} />
      <Page position={[1.1, -1.05, -0.8]} rotation={[-0.2, -0.3, -0.18]} scale={0.8} seed={4} />
      <Page position={[-1.05, -1.0, -0.4]} rotation={[0.1, 0.3, 0.2]} scale={0.7} seed={5} marked />
      <Rig reduced={reduced} />
    </Stage>
  );
}
