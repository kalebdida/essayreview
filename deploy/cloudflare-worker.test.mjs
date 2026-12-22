// node --test deploy/cloudflare-worker.test.mjs
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import test from "node:test";

const { default: worker } = await import("data:text/javascript;base64," + readFileSync(new URL("./cloudflare-worker.js", import.meta.url)).toString("base64"));
const KEY = "k".repeat(48), CHAT = "@cf/google/gemma-4-26b-a4b-it", EMBED = "@cf/baai/bge-m3";
const setup = (run) => ({ KEY_SHA256: createHash("sha256").update(KEY).digest("hex"), AI: { run, models: async () => [{ id: "1", name: CHAT, description: "…" }] } });
const ask = (env, path, body, key = KEY, more = {}) => worker.fetch(new Request("https://x.workers.dev" + path, {
  method: body ? "POST" : "GET", headers: { authorization: `Bearer ${key}`, ...more }, body: body && JSON.stringify(body) }), env);
const never = () => { throw new Error("must not be called"); };

test("nobody gets in without the key", async () => {
  for (const key of ["", "wrong"]) assert.equal((await ask(setup(never), "/ai/v1/chat/completions", { model: CHAT }, key)).status, 401);
  assert.equal((await ask({ ...setup(never), KEY_SHA256: "" }, "/ai/models/search", null, "")).status, 401);
});

test("only MARGIN's two models, and only what MARGIN uses", async () => {
  assert.equal((await ask(setup(never), "/ai/v1/chat/completions", { model: "@cf/other/model" })).status, 404);
  assert.equal((await ask(setup(never), "/ai/v1/embeddings", { model: CHAT })).status, 404);
  assert.equal((await ask(setup(never), "/", { model: CHAT })).status, 404);
  assert.deepEqual(await (await ask(setup(never), "/ai/models/search?search=gemma")).json(), { result: [{ name: CHAT }] });
});

test("a streamed answer comes through piece by piece, with everything MARGIN asked for", async () => {
  let got;
  const env = setup(async (model, inputs, options) => {
    got = { model, inputs, options };
    return new Response("data: {}\n\ndata: [DONE]\n\n", { headers: { "content-type": "text/event-stream", "x-internal": "1" } });
  });
  const r = await ask(env, "/ai/v1/chat/completions", { model: CHAT, stream: true, messages: [], max_completion_tokens: 5 }, KEY, { "x-session-affinity": "margin" });
  assert.equal(r.headers.get("content-type"), "text/event-stream");
  assert.equal(r.headers.get("x-internal"), null);
  assert.match(await r.text(), /DONE/);
  assert.deepEqual(got, { model: CHAT, inputs: { stream: true, messages: [], max_completion_tokens: 5 }, options: { returnRawResponse: true, extraHeaders: { "x-session-affinity": "margin" } } });
});

test("embeddings are asked for in Cloudflare's own form", async () => {
  const env = setup(async (model, inputs, options) => { assert.deepEqual(options, { returnRawResponse: true }); return Response.json({ shape: [inputs.text.length, 2], data: inputs.text.map(() => [0, 1]) }); });
  assert.deepEqual((await (await ask(env, "/ai/v1/embeddings", { model: EMBED, input: ["a", "b"] })).json()).data, [[0, 1], [0, 1]]);
});

test("errors keep their number, and never repeat the essay", async () => {
  const raw = setup(async () => Response.json({ internalCode: 3036, description: "…" }, { status: 429 }));
  assert.equal((await ask(raw, "/ai/v1/chat/completions", { model: CHAT })).status, 429);
  const thrown = setup(async () => { throw new Error("3036: You have used up your daily free allocation. my essay"); });
  const r = await ask(thrown, "/ai/v1/chat/completions", { model: CHAT });
  assert.equal(r.status, 429);
  assert.equal(await r.text(), '{"errors":[{"code":3036}]}');
  assert.equal((await ask(setup(async () => { throw new Error("boom"); }), "/ai/v1/chat/completions", { model: CHAT })).status, 500);
});
