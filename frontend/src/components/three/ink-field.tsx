"use client";
import { useFrame, useThree } from "@react-three/fiber";
import * as React from "react";
import * as THREE from "three";
import { Stage } from "./stage";

/**
 * Ambient background for every app page: blue-black ink slowly diffusing in water,
 * with faint highlighter-coloured filaments that drift toward the pointer.
 * Rendered at low resolution and ~30fps so it stays cheap on integrated GPUs.
 */
const frag = /* glsl */ `
precision mediump float;
uniform float uTime; uniform vec2 uRes; uniform vec2 uMouse; uniform float uIntensity;
varying vec2 vUv;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x), u.y); }
float fbm(vec2 p){ float v=0., a=.5; for(int i=0;i<5;i++){ v+=a*noise(p); p=p*2.02+vec2(1.7,9.2); a*=.5; } return v; }
void main(){
  vec2 uv = vUv; vec2 p = (uv - .5) * vec2(uRes.x/uRes.y, 1.) * 2.2;
  float t = uTime * .035;
  vec2 m = (uMouse - .5) * vec2(uRes.x/uRes.y, 1.) * 2.2;
  vec2 q = vec2(fbm(p + t), fbm(p + vec2(5.2,1.3) - t));
  vec2 r = vec2(fbm(p + 3.5*q + vec2(1.7,9.2) + t*1.4), fbm(p + 3.5*q + vec2(8.3,2.8) - t));
  float f = fbm(p + 3.0*r);
  vec3 deep = vec3(0.055,0.078,0.20);
  vec3 mid = vec3(0.09,0.125,0.32);
  vec3 col = mix(deep, mid, smoothstep(.25,.95,f));
  float near = exp(-1.6*length(p - m));
  float fil = smoothstep(.62,.66,f) - smoothstep(.66,.72,f);
  vec3 yellow = vec3(1.,.88,.30), pink = vec3(1.,.44,.68), mint = vec3(.37,.91,.71);
  vec3 hue = mix(mix(yellow, pink, q.x), mint, r.y*.8);
  col += hue * fil * (.07 + .3*near) * uIntensity;
  col += mid * near * .25 * uIntensity;
  float vig = smoothstep(1.5, .3, length((uv-.5)*vec2(1.3,1.)));
  col *= mix(.65, 1., vig);
  gl_FragColor = vec4(col, 1.);
}`;
const vert = /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;

function Field({ intensity, reduced }: { intensity: number; reduced: boolean }) {
  const mat = React.useRef<THREE.ShaderMaterial>(null);
  const { size, invalidate } = useThree();
  const mouse = React.useRef(new THREE.Vector2(0.5, 0.5));
  const target = React.useRef(new THREE.Vector2(0.5, 0.5));
  const uniforms = React.useMemo(() => ({ uTime: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) }, uMouse: { value: new THREE.Vector2(0.5, 0.5) }, uIntensity: { value: intensity } }), []); // eslint-disable-line
  React.useEffect(() => {
    const onMove = (e: PointerEvent) => target.current.set(e.clientX / window.innerWidth, 1 - e.clientY / window.innerHeight);
    window.addEventListener("pointermove", onMove, { passive: true });
    if (reduced) { invalidate(); return () => window.removeEventListener("pointermove", onMove); }
    const id = setInterval(() => { if (!document.hidden) invalidate(); }, 1000 / 30);
    return () => { clearInterval(id); window.removeEventListener("pointermove", onMove); };
  }, [invalidate, reduced]);
  useFrame((state) => {
    if (!mat.current) return;
    mouse.current.lerp(target.current, 0.06);
    mat.current.uniforms.uTime.value = reduced ? 12 : state.clock.elapsedTime + 12;
    mat.current.uniforms.uRes.value.set(size.width, size.height);
    mat.current.uniforms.uMouse.value.copy(mouse.current);
    mat.current.uniforms.uIntensity.value = intensity;
  });
  return (
    <mesh frustumCulled={false}>
      <planeGeometry args={[2, 2]} />
      <shaderMaterial ref={mat} fragmentShader={frag} vertexShader={vert} uniforms={uniforms} depthWrite={false} />
    </mesh>
  );
}

export default function InkField({ intensity = 1 }: { intensity?: number }) {
  const [reduced, setReduced] = React.useState(false);
  React.useEffect(() => { setReduced(window.matchMedia("(prefers-reduced-motion: reduce)").matches); }, []);
  return (
    <div className="no-print pointer-events-none fixed inset-0 -z-10" aria-hidden>
      <Stage instead={<div className="absolute inset-0 bg-[radial-gradient(ellipse_at_20%_15%,rgb(38_52_130/.55),transparent_55%),radial-gradient(ellipse_at_85%_70%,rgb(70_40_110/.4),transparent_50%)]" />} dpr={0.5} frameloop="demand" moves={!reduced} gl={{ antialias: false, powerPreference: "low-power", alpha: false }} style={{ position: "absolute", inset: 0 }}>
        <Field intensity={intensity} reduced={reduced} />
      </Stage>
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,transparent_30%,rgb(14_20_51/.55))]" />
    </div>
  );
}
