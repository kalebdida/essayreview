// node --test frontend/e2e/sw.test.mjs
// What public/sw.js shows when a page can't be loaded. A browser test can't put the host to sleep, so its answers are played here.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../public/sw.js", import.meta.url), "utf8");

async function open(answer, { mode = "navigate", cached = true } = {}) {
  const on = {};
  vm.runInNewContext(source, {
    self: { addEventListener: (name, f) => { on[name] = f; } },
    caches: { match: async (page) => (cached ? page : undefined) },
    fetch: async () => { if (!answer) throw new TypeError("no connection"); return answer; },
  });
  let shown = "left to the browser";
  on.fetch({ request: { mode }, respondWith: (p) => { shown = p; } });
  return shown;
}
const answers = (status, headers = {}) => new Response("", { status, headers });
const sleeping = () => answers(503, { "x-render-routing": "hibernate-pending-wake" });

test("a sleeping server: MARGIN's own waiting page", async () => assert.equal(await open(sleeping()), "/waking.html"));
test("no connection: the offline page", async () => assert.equal(await open(null), "/offline.html"));
test("everything else is shown as it came", async () => {
  for (const a of [answers(200), answers(404), answers(503), answers(503, { "x-render-routing": "suspend" })]) assert.equal(await open(a), a);
  const a = sleeping();
  assert.equal(await open(a, { cached: false }), a);
});
test("data is never touched", async () => assert.equal(await open(sleeping(), { mode: "cors" }), "left to the browser"));
