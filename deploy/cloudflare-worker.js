// MARGIN's own door to Cloudflare's AI: a Worker that passes requests on to Workers AI and nothing else.
// With it, no Cloudflare token or account ID has to be created or copied. It answers like Cloudflare's own API, so MARGIN only needs its address:
//   MARGIN_HOSTED_URL=https://NAME.SUBDOMAIN.workers.dev/ai/v1   MARGIN_HOSTED_API_KEY=a long random key
// Bindings: AI (type "ai") and KEY_SHA256 (type "plain_text": the SHA-256 of that key, in hex). Nothing is stored or logged here.
const CHAT = "@cf/google/gemma-4-26b-a4b-it";
const EMBED = "@cf/baai/bge-m3";
const STATUS = { 3036: 429, 4006: 429, 3040: 429, 3007: 408, 3008: 408, 3006: 413, 5035: 403 };  // Cloudflare's error numbers

const fail = (status, code) => Response.json({ errors: [{ code }] }, { status });

async function sha256(text) {
  const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export default {
  async fetch(request, env) {
    const { pathname, searchParams } = new URL(request.url);
    const key = (request.headers.get("authorization") || "").replace(/^Bearer /, "");
    if (!env.KEY_SHA256 || (await sha256(key)) !== env.KEY_SHA256) return fail(401, 10000);
    try {
      if (request.method === "GET" && pathname === "/ai/models/search") {
        const found = await env.AI.models({ search: searchParams.get("search") || "", per_page: 50 });
        return Response.json({ result: found.map((m) => ({ name: m.name })) });
      }
      if (request.method !== "POST") return fail(404, 7003);
      const { model, ...body } = await request.json();
      const chat = pathname === "/ai/v1/chat/completions" && model === CHAT;
      if (!chat && !(pathname === "/ai/v1/embeddings" && model === EMBED)) return fail(404, 5007);
      // The raw answer is passed through unread: a free Worker has 10 ms of processor time per request.
      // The header sends every review to the same copy of the model, which still remembers the instructions they all begin with: faster, and cheaper.
      const r = await env.AI.run(model, chat ? body : { text: body.input }, { returnRawResponse: true, ...(chat && { extraHeaders: { "x-session-affinity": "margin" } }) });
      return new Response(r.body, { status: r.status, headers: { "content-type": r.headers.get("content-type") || "application/json", "cache-control": "no-store" } });
    } catch (e) {
      const code = Number(/\b(\d{4}):/.exec(String(e && e.message))?.[1]) || 0;  // "3036: You have used up your daily free allocation…"
      return fail(e instanceof SyntaxError ? 400 : STATUS[code] || 500, code);
    }
  },
};
