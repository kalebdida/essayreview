import { expect, test } from "@playwright/test";

// The page for working through a review. What the server says about notes is tested in tests/test_progress.py and tests/test_followup.py; here its answers are
// prepared, so this takes seconds and doesn't depend on what a model happens to write. The essay, its saving and its history are real.
const A = "I learned a lot about patience in that kitchen.", B = "I was very proud that day.";
const NEW = "For three winters I was not allowed to touch the pot.", MORE = " Then he went blind.";

test("a review is worked through note by note, beside the essay", async ({ page, isMobile }) => {
  await page.goto("/register");
  const call = (method: string, url: string, body?: unknown) => page.evaluate(async ([method, url, body]: any) => {
    const r = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body) });
    if (!r.ok) throw new Error(`${url}: ${r.status} ${await r.text()}`);
    return r.json();
  }, [method, url, body] as const);
  await call("POST", "/api/auth/register", { email: `revise${Date.now()}${Math.random()}@example.com`, password: "password1234", name: "Reviser" });
  await call("PATCH", "/api/me", { onboarded: true }); // the welcome steps are walked through in flow.spec.ts
  const essay = await call("POST", "/api/essays", { title: "The kitchen", content_html: `<p>My uncle never measured anything. ${A}</p><p>${B} He said nothing.</p>` });

  let state = "same", now = NEW, asked = 0;
  const note = (kind: string, quote: string, start: number, more: object) => ({ kind, quote, before: quote, start, end: start + quote.length, paragraph: 1, text: "You name a feeling.", priority: "important", step: "", question: "", state: "same", now: null, used: false, dismissed: false, looked: null, ...more });
  await page.route(`**/api/essays/${essay.id}/reviews`, (r) => r.fulfill({ json: [{ id: 1, mode: "comprehensive", status: "completed", created_at: new Date().toISOString() }] }));
  await page.route(`**/api/essays/${essay.id}/since`, (r) => { asked++; return r.fulfill({ json: { review: { id: 1 }, notes: [
    note("issue", A, 34, { step: "Show one evening at the stove.", state, now: state === "same" ? null : { start: 34, end: 34 + now.length, text: now } }), note("line", B, 83, { question: "What did your uncle do?" })] } }); });
  await page.route("**/api/reviews/1/check", async (r) => { expect(r.request().postDataJSON()).toEqual({ start: 34, end: 34 + A.length }); await r.fulfill({ json: { verdict: "better", why: "The pot is there now.", words: "touch the pot", next: "What did you do with your hands?", passage: NEW } }); });
  await page.route("**/api/reviews/1/answer", (r) => r.fulfill({ status: 503, json: { detail: "The AI is away." } }));
  await page.route("**/api/reviews/1/leave", (r) => r.fulfill({ json: { left: true } }));

  await page.goto(`/essays/${essay.id}`);
  const list = page.getByTestId("revise"), first = list.locator("li").nth(0), second = list.locator("li").nth(1);
  await expect(list).toContainText("0 of 2 done");
  await expect(page.locator(".ProseMirror .open-note")).toHaveText([A, B]); // underlined in the essay
  // rewriting the passage crosses the note off, and MARGIN can be asked about it. A phone shows the essay or the notes: the note that is tapped comes along.
  const selected = () => page.evaluate(() => getSelection()!.toString()), rewrite = async () => { if (isMobile) await page.getByRole("button", { name: "Rewrite it" }).click(); };
  if (isMobile) { await expect(list).toBeHidden(); await page.getByRole("tab", { name: "Review" }).click(); }
  await first.getByRole("button").first().click();
  if (isMobile) { await expect(page.locator(".ProseMirror .spot")).toHaveText(A); await expect(first).toBeVisible(); await expect(second).toBeHidden(); }
  await rewrite();
  await expect.poll(selected).toBe(A);
  state = "changed";
  await page.keyboard.type(NEW);
  await expect(page.locator(".ProseMirror .open-note")).toHaveText([B]);
  await expect(page.getByText("All changes saved")).toBeVisible({ timeout: 10000 });
  await expect.poll(() => asked).toBe(2); // asked once more about the new text, not after every key
  await first.getByRole("button", { name: "Does it work now?" }).click();
  await expect(first).toContainText("Better, but not there yet.");
  await expect(first).toContainText("What did you do with your hands?");
  await expect.poll(() => first.evaluate((li) => li.contains(document.activeElement))).toBe(true); // the button is gone, but someone using the keyboard is still there
  // changed once more: the answer is about an older version, and MARGIN can be asked again
  now = NEW + MORE;
  await first.getByRole("button", { name: "Show in essay" }).click();
  await rewrite();
  await expect.poll(selected).toBe(NEW);
  await page.keyboard.press("ArrowRight");
  await page.keyboard.type(MORE);
  await expect(first).toContainText("You’ve changed it again since.", { timeout: 10000 });
  await expect(first.getByRole("button", { name: "Check it again" })).toBeVisible();
  expect(asked).toBe(3);
  // an answer that can't be fitted in is not lost
  if (isMobile) await page.getByRole("button", { name: "The next note" }).click();
  await second.getByRole("button", { name: "Answer it" }).click();
  await expect(second.getByRole("button", { name: "Fit it in" })).toBeDisabled();
  await second.getByLabel("Your answer").fill("he put the lid back on");
  await second.getByRole("button", { name: "Fit it in" }).click();
  await expect(second.getByRole("alert")).toHaveText("The AI is away.");
  await expect(second.getByLabel("Your answer")).toHaveValue("he put the lid back on");
  // a passage can be left as it is
  await second.getByRole("button").first().click();
  await second.getByRole("button", { name: "Leave it as it is" }).click();
  await expect(list).toContainText("2 of 2 done");
  await expect(list).toContainText("You’ve been through all of them.");
  await expect(page.locator(".ProseMirror .open-note")).toHaveCount(0);
  const saved = await call("GET", `/api/essays/${essay.id}`);
  expect(saved.content_html).toBe(`<p>My uncle never measured anything. ${NEW}${MORE}</p><p>${B} He said nothing.</p>`); // the underlines never become part of the essay
});
