"use client";
import * as React from "react";
import { api } from "@/lib/api";

export type Ai = { hosted: boolean; by?: string };
let known: Ai | null = null;

/** Who runs the language model on this installation. null until the server has answered: then nothing should be claimed. */
export function useAi(): Ai | null {
  const [ai, setAi] = React.useState<Ai | null>(known);
  React.useEffect(() => { if (!known && process.env.NEXT_PUBLIC_PREVIEW !== "1") api<{ ai: Ai }>("/live").then((r) => { known = r.ai; setAi(r.ai); }).catch(() => {}); }, []);
  return ai;
}
