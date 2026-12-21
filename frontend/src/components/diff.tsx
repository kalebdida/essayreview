"use client";
import * as React from "react";

type Part = { t: string; op: "same" | "del" | "add" };

/** Word-level diff (LCS) between an original passage and a suggested revision. */
export function diffWords(a: string, b: string): Part[] {
  const A = a.split(/(\s+)/).filter(Boolean), B = b.split(/(\s+)/).filter(Boolean);
  if (A.length * B.length > 250000) return [{ t: a, op: "del" }, { t: " ", op: "same" }, { t: b, op: "add" }];
  const n = A.length, m = B.length;
  const dp = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) dp[i][j] = A[i] === B[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
  const out: Part[] = [];
  const push = (t: string, op: Part["op"]) => { const last = out[out.length - 1]; if (last && last.op === op) last.t += t; else out.push({ t, op }); };
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (A[i] === B[j]) { push(A[i], "same"); i++; j++; }
    else if (dp[i + 1][j] >= dp[i][j + 1]) push(A[i++], "del");
    else push(B[j++], "add");
  }
  while (i < n) push(A[i++], "del");
  while (j < m) push(B[j++], "add");
  return out;
}

export function Diff({ a, b, className }: { a: string; b: string; className?: string }) {
  const parts = React.useMemo(() => diffWords(a, b), [a, b]);
  const same = parts.filter((p) => p.op === "same").reduce((n, p) => n + p.t.replace(/\s/g, "").length, 0);
  const total = Math.max(a.replace(/\s/g, "").length, b.replace(/\s/g, "").length, 1);
  if (same / total < 0.5) {
    // Mostly rewritten: an interleaved diff would be noise, so show before and after.
    return (
      <div className={className}>
        <p className="text-ink-3 line-through decoration-margin/60"><span className="mr-2 inline-block align-middle font-sans text-[11px] font-bold not-italic text-margin">Before</span>{a}</p>
        <p className="mt-2 text-sage"><span className="mr-2 inline-block align-middle font-sans text-[11px] font-bold not-italic text-sage">After</span>{b}</p>
      </div>
    );
  }
  return (
    <p className={className}>
      {parts.map((p, i) => p.op === "same" ? <span key={i}>{p.t}</span> :
        p.op === "del" ? <del key={i} className="rounded-sm bg-margin-soft text-margin decoration-margin/70">{p.t}</del> :
          <ins key={i} className="rounded-sm bg-sage-soft text-sage no-underline">{p.t}</ins>)}
    </p>
  );
}
