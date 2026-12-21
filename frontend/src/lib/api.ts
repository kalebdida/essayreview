export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) { super(message); this.status = status; }
}

export async function api<T = any>(path: string, opts: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = opts;
  const res = await fetch(`/api${path}`, {
    credentials: "same-origin",
    headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...(headers || {}) },
    body: json !== undefined ? JSON.stringify(json) : (rest.body as BodyInit | undefined),
    ...rest,
  });
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const d = await res.json();
      msg = typeof d.detail === "string" ? d.detail : Array.isArray(d.detail) ? d.detail.map((x: any) => x.msg).join("; ") : msg;
      try { const inner = JSON.parse(msg); if (inner.message) msg = inner.message; } catch {}
    } catch {}
    if (res.status === 401 && typeof window !== "undefined" && !path.startsWith("/auth/")) {
      window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
    }
    throw new ApiError(res.status, msg);
  }
  const ct = res.headers.get("content-type") || "";
  return (ct.includes("application/json") ? res.json() : res.text()) as Promise<T>;
}

export const CATEGORY_LABELS: Record<string, string> = {
  personal_statement: "Personal statement", why_college: "Why this college", why_major: "Why this major", community: "Community",
  diversity: "Diversity & identity", intellectual: "Intellectual curiosity", activity: "Extracurricular", short_answer: "Short answer",
  scholarship: "Scholarship", other: "Other",
};
export const READINESS: Record<string, { label: string; tone: string }> = {
  not_ready: { label: "Not ready", tone: "bg-margin-soft text-margin" },
  needs_revision: { label: "Needs revision", tone: "bg-ochre-soft text-ochre" },
  nearly_ready: { label: "Nearly ready", tone: "bg-sage-soft text-sage" },
  ready: { label: "Ready", tone: "bg-sage text-paper" },
};
export function countWords(text: string) {
  return (text.match(/[A-Za-z0-9\u00C0-\u024F]+(?:['’\-][A-Za-z0-9\u00C0-\u024F]+)*/g) || []).length;
}
export function fmtDate(d?: string | null) {
  if (!d) return "";
  return new Date(d).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}
export function cn(...c: (string | false | null | undefined)[]) { return c.filter(Boolean).join(" "); }
