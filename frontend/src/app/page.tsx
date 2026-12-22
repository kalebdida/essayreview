import { Landing, type Demo } from "@/components/landing";
import review from "@/examples/laundromat.json";

/** Paragraphs of a real review for the front page: the essay in pieces, and what MARGIN said about the marked ones, word for word. */
function excerpt(...paragraphs: number[]): Demo {
  const text = review.reviewed_text, { weaknesses, strengths, recommendations } = review.result;
  const notes = [...weaknesses.map((n) => ({ ...n, kind: "issue" as const })), ...strengths.map((n) => ({ ...n, kind: "strength" as const, question: "" }))].sort((a, b) => a.quote_ref.start - b.quote_ref.start);
  const all = [...text.matchAll(/[^\n]+/g)].map((m) => ({ start: m.index, end: m.index + m[0].length }));
  return paragraphs.map((p) => {
    const { start, end } = all[p - 1], here = notes.filter((n) => n.quote_ref.paragraph === p), pieces: Demo[number]["pieces"] = [];
    let at = start;
    for (const { quote_ref: q, kind, point, question } of here) {
      const before = text.slice(at, q.start);
      if (before) pieces.push({ text: at === start && before.length > 160 ? "… " : before });
      pieces.push({ text: text.slice(q.start, q.end), note: { kind, text: point, question, step: recommendations.find((x) => x.quote_ref.start === q.start)?.action || "" } });
      at = q.end;
    }
    return { p, pieces: at < end ? [...pieces, { text: text.slice(at, end) }] : pieces };
  });
}

export default function Page() { return <Landing demo={excerpt(5, 6)} />; }
