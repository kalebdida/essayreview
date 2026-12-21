"use client";
import * as React from "react";
import { cn } from "@/lib/api";

export function AnnotatedText({ text, annotations, active, setActive }: { text: string; annotations: any[]; active?: number | null; setActive?: (id: number) => void }) {
  const out: React.ReactNode[] = []; let pos = 0;
  [...annotations].sort((a, b) => a.start - b.start).forEach((a) => {
    if (a.start < pos) return;
    out.push(text.slice(pos, a.start));
    out.push(<mark key={a.id} onClick={() => setActive?.(a.id)} className={cn("cursor-pointer border-b-2 px-0.5", a.kind === "ineffective" ? "border-margin bg-margin-soft" : a.kind === "neutral" ? "border-ochre bg-ochre-soft" : "border-sage bg-sage-soft", active === a.id && "ring-2 ring-ink/30")}>{text.slice(a.start, a.end)}</mark>);
    pos = a.end;
  });
  out.push(text.slice(pos));
  return <div className="whitespace-pre-wrap font-serif text-lg leading-[1.85]">{out}</div>;
}

