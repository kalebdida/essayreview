/** Minimal, safe Markdown renderer (no raw HTML): headings, paragraphs, lists, quotations, bold, italic. */
import * as React from "react";

const ITEM = /^\s*([-•]|\d+\.)\s+/;

/** Where the italics end: the next single star, past everything bold in between. */
function italicEnd(s: string, from: number) {
  for (let i = from; i < s.length; i++) if (s[i] === "*") { if (s[i + 1] !== "*") return i; i++; }
  return -1;
}
function inline(s: string): React.ReactNode[] {
  const out: React.ReactNode[] = []; let plain = 0;
  for (let i = 0; i < s.length; i++) {
    if (s[i] !== "*") continue;
    const n = s[i + 1] === "*" ? 2 : 1, end = n === 2 ? s.indexOf("**", i + 2) : italicEnd(s, i + 1);
    if (end <= i + n) { i += n - 1; continue; } // a star that opens nothing
    const C = n === 2 ? "strong" : "em";
    out.push(s.slice(plain, i), <C key={i}>{inline(s.slice(i + n, end))}</C>);
    plain = end + n; i = plain - 1;
  }
  return [...out, s.slice(plain)];
}

function Block({ text }: { text: string }) {
  const lines = text.split("\n");
  if (/^#{1,3} /.test(text)) return <h2>{inline(text.replace(/^#+ /, ""))}</h2>;
  if (lines.every((l) => l.startsWith(">"))) return <blockquote>{lines.map((l, i) => <p key={i}>{inline(l.replace(/^>\s?/, ""))}</p>)}</blockquote>;
  if (lines.every((l) => ITEM.test(l))) { const L = /^\s*\d/.test(text) ? "ol" : "ul"; return <L>{lines.map((l, i) => <li key={i}>{inline(l.replace(ITEM, ""))}</li>)}</L>; }
  return <p>{inline(lines.join(" "))}</p>;
}

export function Markdown({ text, className }: { text: string; className?: string }) {
  return <div className={className ? `md ${className}` : "md"}>{text.split(/\n\s*\n/).map((b) => b.trim()).filter(Boolean).map((b, i) => <Block key={i} text={b} />)}</div>;
}
