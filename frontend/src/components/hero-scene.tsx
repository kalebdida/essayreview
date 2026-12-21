"use client";
import { Float } from "@react-three/drei";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as React from "react";
import * as THREE from "three";

/** Layered manuscript pages drifting in space; a red margin line and annotation marks hint at revision. */
function Page({ position, rotation, scale = 1, seed = 0, marked = false }: { position: [number, number, number]; rotation: [number, number, number]; scale?: number; seed?: number; marked?: boolean }) {
  const lines = React.useMemo(() => {
    const rnd = (n: number) => { const x = Math.sin(seed * 999 + n * 77.7) * 10000; return x - Math.floor(x); };
    return Array.from({ length: 14 }, (_, i) => ({ y: 0.62 - i * 0.092, w: i % 5 === 4 ? 0.35 + rnd(i) * 0.3 : 0.7 + rnd(i) * 0.18, hi: marked && (i === 4 || i === 9) }));
  }, [seed, marked]);
  return (
    <Float speed={1.1 + seed * 0.15} rotationIntensity={0.25} floatIntensity={0.6}>
      <group position={position} rotation={rotation} scale={scale}>
        <mesh castShadow receiveShadow>
          <boxGeometry args={[1.1, 1.5, 0.008]} />
          <meshStandardMaterial color="#fbf8f2" roughness={0.92} />
        </mesh>
        <mesh position={[-0.36, 0, 0.006]}>
          <planeGeometry args={[0.006, 1.42]} />
          <meshBasicMaterial color="#b83a26" />
        </mesh>
        {lines.map((l, i) => (
          <mesh key={i} position={[-0.32 + l.w / 2 * 0.95 + 0.02, l.y, 0.006]}>
            <planeGeometry args={[l.w * 0.95 * 0.72, 0.018]} />
            <meshBasicMaterial color={l.hi ? "#e9b9ad" : "#cfc6b5"} />
          </mesh>
        ))}
        {marked && (
          <mesh position={[0.47, 0.25, 0.007]} rotation={[0, 0, 0.4]}>
            <torusGeometry args={[0.05, 0.007, 8, 32]} />
            <meshBasicMaterial color="#b83a26" />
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
    <Canvas shadows dpr={[1, 1.75]} camera={{ position: [0, 0, 5], fov: 38 }} frameloop={reduced ? "demand" : "always"} gl={{ antialias: true, alpha: true, powerPreference: "low-power" }}>
      <ambientLight intensity={0.75} />
      <directionalLight position={[3, 4, 5]} intensity={1.3} castShadow shadow-mapSize={[1024, 1024]} />
      <pointLight position={[-4, -2, 3]} intensity={0.6} color="#f2d9d2" />
      <Page position={[-1.6, 0.35, -1.2]} rotation={[0.1, 0.45, -0.12]} seed={1} />
      <Page position={[0.15, -0.05, 0]} rotation={[-0.05, -0.2, 0.06]} scale={1.15} seed={2} marked />
      <Page position={[1.75, 0.55, -1.6]} rotation={[0.15, -0.55, 0.1]} seed={3} />
      <Page position={[1.1, -1.05, -0.8]} rotation={[-0.2, -0.3, -0.18]} scale={0.8} seed={4} />
      <Page position={[-1.05, -1.0, -0.4]} rotation={[0.1, 0.3, 0.2]} scale={0.7} seed={5} marked />
      {/* Editor's marks: a caret and a check, drawn as geometry (no remote font loading). */}
      <Float speed={1.4} floatIntensity={0.8}>
        <group position={[-2.1, 1.25, -0.6]} rotation={[0, 0.3, -0.1]}>
          <mesh position={[-0.07, 0, 0]} rotation={[0, 0, -0.6]}><boxGeometry args={[0.03, 0.26, 0.02]} /><meshStandardMaterial color="#b83a26" /></mesh>
          <mesh position={[0.07, 0, 0]} rotation={[0, 0, 0.6]}><boxGeometry args={[0.03, 0.26, 0.02]} /><meshStandardMaterial color="#b83a26" /></mesh>
        </group>
      </Float>
      <Float speed={1.2} floatIntensity={0.7}>
        <group position={[2.3, -0.4, -0.3]} rotation={[0, -0.4, 0.15]}>
          <mesh position={[-0.06, -0.03, 0]} rotation={[0, 0, 0.8]}><boxGeometry args={[0.03, 0.14, 0.02]} /><meshStandardMaterial color="#2f5d50" /></mesh>
          <mesh position={[0.05, 0.04, 0]} rotation={[0, 0, -0.55]}><boxGeometry args={[0.03, 0.28, 0.02]} /><meshStandardMaterial color="#2f5d50" /></mesh>
        </group>
      </Float>
      <Rig reduced={reduced} />
    </Canvas>
  );
}
