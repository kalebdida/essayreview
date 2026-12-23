"use client";
import { Select } from "./pick";
import { Field, Input, Textarea } from "./ui";

export const RIGHTS: Record<string, string> = { public_domain: "Public domain", open_license: "Openly licensed", permission_granted: "Permission granted", user_created: "Owner-created", private_research: "Private research (admin only)", reference_only: "Reference only (excerpts hidden)" };
export const sourceTone = (s: string) => (s === "ready" ? "green" : s === "failed" ? "red" : s === "partial" ? "ochre" : "neutral") as any;

export function MetaFields({ m, set }: { m: any; set: (k: string, v: any) => void }) {
  return (
    <div className="grid gap-3 md:grid-cols-2">
      <Field label="Title"><Input value={m.title} onChange={(e) => set("title", e.target.value)} /></Field>
      <Field label="Author"><Input value={m.author} onChange={(e) => set("author", e.target.value)} /></Field>
      <Field label="Copyright line" hint="Shown under Credits. Left empty, MARGIN takes the one printed in the book."><Input value={m.publication} onChange={(e) => set("publication", e.target.value)} /></Field>
      <Field label="Publication date"><Input value={m.publication_date} onChange={(e) => set("publication_date", e.target.value)} placeholder="YYYY or YYYY-MM-DD" /></Field>
      <Field label="Source URL"><Input value={m.source_url} onChange={(e) => set("source_url", e.target.value)} /></Field>
      <Field label="Usage rights"><Select value={m.rights} onChange={(e) => set("rights", e.target.value)}>{Object.entries(RIGHTS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select></Field>
      <Field label="Categories" hint="Comma-separated, e.g. openings, reflection"><Input value={m.categories} onChange={(e) => set("categories", e.target.value)} /></Field>
      <Field label="Tags" hint="Comma-separated"><Input value={m.tags} onChange={(e) => set("tags", e.target.value)} /></Field>
      <Field label="Visibility"><Select value={m.visibility} onChange={(e) => set("visibility", e.target.value)}><option value="shared">Used in student reviews</option><option value="admin_only">Admin only</option></Select></Field>
      <Field label="Notes" className="md:col-span-2"><Textarea rows={2} value={m.notes} onChange={(e) => set("notes", e.target.value)} /></Field>
    </div>
  );
}

