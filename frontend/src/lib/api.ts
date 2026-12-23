export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) { super(message); this.status = status; }
}

/** When MARGIN last answered, and what to do when an answer takes long (components/waking.ts). */
export const line = { heard: Date.now(), slow: () => {} };

const AWAY = "MARGIN isn't answering right now. Please try again in a minute.";

/** Where somebody goes who isn't signed in. Who opens MARGIN for the first time on this device is welcomed, and not asked for a password. */
export function entrance() {
  const here = window.location.pathname;
  let known = false; try { known = !!localStorage.getItem("margin-known"); } catch {} // set once somebody has signed in here (components/auth.tsx)
  return !known && here === "/dashboard" ? "/welcome" : `/login?next=${encodeURIComponent(here)}`;
}

/** `stay`: someone who is signed out stays on the page, because it holds something that isn't saved. */
export async function api<T = any>(path: string, opts: RequestInit & { json?: unknown; stay?: boolean } = {}): Promise<T> {
  const { json, headers, stay, ...rest } = opts;
  const long = setTimeout(() => line.slow(), 2500);
  const res = await fetch(`/api${path}`, {
    credentials: "same-origin",
    headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...(headers || {}) },
    body: json !== undefined ? JSON.stringify(json) : (rest.body as BodyInit | undefined),
    ...rest,
  }).catch(() => { throw new ApiError(0, "No connection. Check your internet and try again."); }).finally(() => clearTimeout(long));
  line.heard = Date.now();
  if (!res.ok) {
    let msg = res.status < 500 ? "That didn't work. Please try again." : AWAY;
    try {
      const d = await res.json();
      msg = typeof d.detail === "string" ? d.detail : Array.isArray(d.detail) ? (d.detail.some((x: any) => x.loc?.[0] === "path") ? "There is nothing at this address." : d.detail.map((x: any) => x.msg).join("; ")) : msg;
      try { const inner = JSON.parse(msg); if (inner.message) msg = inner.message; } catch {}
    } catch {}
    if (res.status === 401 && !stay && typeof window !== "undefined" && !path.startsWith("/auth/")) {
      window.location.href = entrance();
    }
    throw new ApiError(res.status, msg);
  }
  // MARGIN always answers in JSON. Anything else came from someone in between, such as the sign-in page of a school's Wi-Fi: nothing was saved or loaded.
  if (!res.headers.get("content-type")?.includes("application/json")) throw new ApiError(503, AWAY);
  return res.json();
}

export const CATEGORY_LABELS: Record<string, string> = {
  personal_statement: "Personal statement", why_college: "Why this college", why_major: "Why this major", community: "Community",
  diversity: "Diversity & identity", intellectual: "Intellectual curiosity", activity: "Extracurricular", short_answer: "Short answer",
  scholarship: "Scholarship", other: "Other",
};
/** The parts of an essay that lessons and principles are about, in the order in which somebody needs them. */
export const PARTS: Record<string, string> = { subject: "Finding a subject", opening: "The opening", narrative: "Telling the story", specificity: "Detail", reflection: "Reflection", authenticity: "Honesty", character: "Who you are",
  voice: "Voice", structure: "Structure", ending: "The ending", prompt_fulfillment: "Answering the prompt", institutional_fit: "Why this college", concision: "Cutting", process: "Ways of working", technical: "Grammar", general: "Everything else" };
export const READINESS: Record<string, { label: string; tone: string }> = {
  not_ready: { label: "Not ready", tone: "bg-margin-soft text-margin" },
  needs_revision: { label: "Needs revision", tone: "bg-ochre-soft text-ochre" },
  nearly_ready: { label: "Nearly ready", tone: "bg-hi-soft text-hi" },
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
