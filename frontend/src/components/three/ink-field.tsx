"use client";
import { useFrame, useThree } from "@react-three/fiber";
import * as React from "react";
import * as THREE from "three";
import { Stage } from "./stage";
import { useCalm } from "@/lib/calm";
import { type Drop, onDrop } from "@/lib/water";

/**
 * The water behind every page: blue-black ink that slowly spreads in it, with threads of highlighter colour that drift towards the pointer.
 * It answers: a press sends rings across it, a pointer leaves a wake, and each part of the site has its own colour in it.
 * Drawn at half the resolution and 30 pictures a second, so that it stays cheap on small graphics chips.
 */
const MOST = 8; // rings at the same time
const frag = /* glsl */ `
precision highp float;
uniform float uTime; uniform vec2 uRes; uniform vec2 uMouse; uniform float uIntensity; uniform vec3 uTint; uniform vec4 uDrops[${MOST}]; uniform int uCount;
varying vec2 vUv;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x), u.y); }
float fbm(vec2 p){ float v=0., a=.5; for(int i=0;i<5;i++){ v+=a*noise(p); p=p*2.02+vec2(1.7,9.2); a*=.5; } return v; }
void main(){
  vec2 wide = vec2(uRes.x/uRes.y, 1.) * 2.2;
  vec2 p = (vUv - .5) * wide;
  float crest = 0.; vec2 push = vec2(0.);
  for (int i = 0; i < ${MOST}; i++) {
    if (i >= uCount) break;
    vec4 d = uDrops[i]; float age = uTime - d.z; vec2 v = p - d.xy; float l = length(v), front = age * .8;
    float ring = exp(-pow((l - front) * 4.6, 2.)) * exp(-age * 1.35) * d.w, wave = sin((l - front) * 24.);
    push += v / max(l, .001) * wave * ring * .085; crest += max(wave, 0.) * ring;
  }
  p += push;
  float t = uTime * .04;
  vec2 m = (uMouse - .5) * wide;
  vec2 q = vec2(fbm(p + t), fbm(p + vec2(5.2,1.3) - t));
  vec2 r = vec2(fbm(p + 3.5*q + vec2(1.7,9.2) + t*1.4), fbm(p + 3.5*q + vec2(8.3,2.8) - t));
  float f = fbm(p + 3.0*r);
  vec3 deep = vec3(0.050,0.070,0.185), mid = vec3(0.105,0.140,0.360);
  vec3 col = mix(deep, mid, smoothstep(.25,.95,f));
  float near = exp(-1.5*length(p - m));
  float fil = smoothstep(.60,.655,f) - smoothstep(.655,.73,f);
  float fine = smoothstep(.44,.47,f) - smoothstep(.47,.51,f);
  vec3 yellow = vec3(1.,.88,.30), pink = vec3(1.,.44,.68), mint = vec3(.37,.91,.71);
  vec3 hue = mix(mix(mix(yellow, pink, q.x), mint, r.y*.8), uTint, .55);
  col += hue * (fil * (.125 + .27*near) + fine * (.03 + .06*near)) * uIntensity;
  col += mid * near * .22 * uIntensity;
  col += mix(vec3(.55,.62,.95), uTint, .35) * crest * .17;
  float vig = smoothstep(1.7, .3, length((vUv-.5)*vec2(1.2,1.)));
  col *= mix(.74, 1., vig);
  gl_FragColor = vec4(col, 1.);
}`;
const vert = /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;

function Field({ intensity, tint, still }: { intensity: number; tint: string; still: boolean }) {
  const mat = React.useRef<THREE.ShaderMaterial>(null), { size, invalidate } = useThree();
  const at = React.useRef({ mouse: new THREE.Vector2(0.5, 0.5), to: new THREE.Vector2(0.5, 0.5), tint: new THREE.Color(tint), rings: [] as (Drop & { from: number })[] }).current;
  const uniforms = React.useMemo(() => ({ uTime: { value: 12 }, uRes: { value: new THREE.Vector2(1, 1) }, uMouse: { value: new THREE.Vector2(0.5, 0.5) }, uIntensity: { value: intensity }, uTint: { value: new THREE.Color(tint) },
    uDrops: { value: Array.from({ length: MOST }, () => new THREE.Vector4()) }, uCount: { value: 0 } }), []); // eslint-disable-line react-hooks/exhaustive-deps
  React.useEffect(() => { at.tint.set(tint); invalidate(); }, [at, tint, invalidate]);
  React.useEffect(() => {
    if (still) { invalidate(); return; }
    const move = (e: PointerEvent) => at.to.set(e.clientX / window.innerWidth, 1 - e.clientY / window.innerHeight);
    window.addEventListener("pointermove", move, { passive: true });
    const off = onDrop((d) => { at.rings.push({ ...d, from: -1 }); if (at.rings.length > MOST) at.rings.shift(); });
    const id = setInterval(() => { if (!document.hidden) invalidate(); }, 1000 / 30);
    return () => { clearInterval(id); off(); window.removeEventListener("pointermove", move); };
  }, [at, invalidate, still]);
  useFrame((state, dt) => {
    const u = mat.current?.uniforms; if (!u) return;
    const now = still ? 12 : state.clock.elapsedTime + 12, w = size.width, h = size.height;
    u.uTime.value = now; u.uRes.value.set(w, h); u.uMouse.value.copy(at.mouse.lerp(at.to, 0.06));
    u.uIntensity.value += (intensity - u.uIntensity.value) * 0.05;
    if (still) u.uTint.value.copy(at.tint); else u.uTint.value.lerp(at.tint, Math.min(1, dt * 1.4)); // the colour of the next page seeps in
    at.rings = at.rings.filter((r) => r.from < 0 || now - r.from < 3.4);
    at.rings.forEach((r, i) => { if (r.from < 0) r.from = now; u.uDrops.value[i].set((r.x / window.innerWidth - 0.5) * (w / h) * 2.2, (0.5 - r.y / window.innerHeight) * 2.2, r.from, r.force); });
    u.uCount.value = at.rings.length;
  });
  return (
    <mesh frustumCulled={false}>
      <planeGeometry args={[2, 2]} />
      <shaderMaterial ref={mat} fragmentShader={frag} vertexShader={vert} uniforms={uniforms} depthWrite={false} />
    </mesh>
  );
}

/** Devices that don't draw in 3D: a picture of the water, and rings where it is touched. */
function Still() {
  const [rings, set] = React.useState<(Drop & { id: number })[]>([]), calm = useCalm();
  React.useEffect(() => calm ? undefined : onDrop((d) => { if (d.force > 0.5) set((all) => [...all.slice(-3), { ...d, id: performance.now() }]); }), [calm]);
  return <><div className="still-water" />{rings.map((r) => <span key={r.id} className="ring" style={{ left: r.x, top: r.y }} onAnimationEnd={() => set((all) => all.filter((x) => x.id !== r.id))} />)}</>;
}

export default function InkField({ intensity = 1, tint = "#ffe14d" }: { intensity?: number; tint?: string }) {
  const still = useCalm();
  return (
    <div className="no-print pointer-events-none fixed inset-0 -z-10 overflow-hidden" aria-hidden>
      <Stage instead={<Still />} dpr={0.5} frameloop="demand" moves={!still} gl={{ antialias: false, powerPreference: "low-power", alpha: false }} style={{ position: "absolute", inset: 0 }}>
        <Field intensity={intensity} tint={tint} still={still} />
      </Stage>
    </div>
  );
}
