import { expect, test } from "@playwright/test";
import { stumbling } from "./axe";

// A lesson from the first word to the last. What the server keeps and refuses is tested in tests/test_academy.py; the reader's question is prepared here, everything else is real.
const MINE = "The third dryer sticks, so I lift the door with my hip. My uncle does it while he is on the phone, and nobody ever taught me.";

test("a student reads a lesson, writes their own piece, and makes an essay of it", async ({ page, isMobile }) => {
  const broken: string[] = [], coached: string[] = [];
  page.on("pageerror", (e) => broken.push(e.message));
  page.on("request", (r) => { if (/\/look$/.test(r.url())) coached.push(r.url()); });
  const fine = async (where: string) => {
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), where).toBeLessThanOrEqual(1);
    await page.evaluate(() => window.scrollTo(0, 0)); // further down, a button may just be passing under the bar with the steps
    await expect.poll(() => stumbling(page), { message: where, timeout: 20_000 }).toEqual([]);
  };
  await page.goto("/login");
  await page.evaluate(async (email) => {
    const call = (method: string, url: string, body: object) => fetch(url, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    await call("POST", "/api/auth/register", { email, password: "password1234", name: "Learner" }); await call("PATCH", "/api/me", { onboarded: true });
  }, `learner${Date.now()}${Math.random()}@example.com`);

  // Whoever is stuck finds the lesson by what they would say themselves.
  await page.goto("/academy");
  await expect(page.getByText("Your text is waiting in")).toHaveCount(0);
  await fine("academy");
  await page.getByRole("link", { name: /My first line is boring/ }).click({ force: true }); // the slips never lie quite still
  await page.waitForURL("**/academy/openings");
  await expect(page.getByRole("heading", { level: 1, name: "Openings" })).toBeVisible();
  await fine("lesson");

  // A better line only appears after the reader had a look at the weak one.
  const steps = page.getByRole("navigation", { name: "In this lesson" }), better = page.getByText("Stronger: ");
  await expect(better).toHaveCount(0);
  await page.getByRole("button", { name: "Show a better one" }).click();
  await expect(better).toHaveCount(1);
  await page.getByRole("button", { name: "The next line" }).click();
  await expect(better).toHaveCount(0);

  // What they write is kept, and stays theirs until they ask.
  await steps.getByRole("button", { name: "Write" }).click();
  await expect(steps.getByRole("button", { name: "Write" })).toHaveAttribute("aria-current", "step");
  const sheet = page.locator("#write textarea").first();
  await sheet.fill(MINE);
  await expect(page.getByText("Saved, only for you")).toBeVisible();
  await page.reload();
  await expect(sheet).toHaveValue(MINE);
  expect(coached).toEqual([]);
  await page.route("**/api/academy/openings/look", (r) => r.fulfill({ json: { words: "lift the door with my hip", why: "I can see how often you’ve done this.", at: "nobody ever taught me", question: "How did you find out, then?" } }));
  await page.getByRole("button", { name: "What does a reader see?" }).click();
  await expect(page.getByText("How did you find out, then?")).toBeVisible();
  await page.getByRole("button", { name: "nobody ever taught me" }).click();
  expect(await sheet.evaluate((t: HTMLTextAreaElement) => t.value.slice(t.selectionStart, t.selectionEnd))).toBe("nobody ever taught me");
  const honest = page.locator("#write button[aria-pressed]").filter({ has: page.locator(".pick") });
  for (const s of await honest.all()) await s.click();
  await expect(page.getByText("Then it does what this lesson is about.")).toBeVisible();
  await fine("written");

  // The questions say at once why an answer is right or not. After the last one the lesson is done.
  await steps.getByRole("button", { name: "Check" }).click();
  const check = page.locator("#check");
  for (let n = 0; n < 6; n++) {
    await check.locator("button[aria-pressed]").first().click();
    await expect(check.getByText(/^(Yes|Not quite)\.$/)).toBeVisible();
    if (!n) await fine("quiz");
    const next = check.getByRole("button", { name: "The next one" }), last = check.getByRole("button", { name: "Finish" });
    await expect(next.or(last)).toBeVisible();
    if (await last.isVisible()) { await last.click(); break; }
    await next.click();
    await expect(check.locator("h3")).toHaveCount(1); // the question before it has left
  }
  await expect(check.getByText(/^(All \d right\.|Right\.|\d of \d right\.)$/)).toBeVisible();
  await expect(page.getByText("Lesson done")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Lesson done")).toBeVisible();

  // The piece can become an essay. The lesson keeps its own copy.
  await page.getByRole("button", { name: "Start an essay with it" }).click();
  await page.waitForURL(/\/essays\/\d+$/);
  await expect(page.locator(".ProseMirror")).toContainText(MINE);
  await page.goto("/academy");
  await expect(page.getByRole("link", { name: /^Done: Openings/ })).toBeVisible();
  await expect(page.getByText("You’ve done 1 of")).toBeVisible();

  // A paragraph of an essay can be brought into another lesson.
  await page.goto("/academy/cutting-words");
  await page.getByRole("button", { name: "Bring in a paragraph of mine" }).click();
  await page.getByRole("dialog").getByRole("button").filter({ hasText: "words" }).first().click();
  await page.getByRole("dialog").getByRole("button", { name: /^Take/ }).first().click();
  await expect(sheet).toHaveValue(MINE);
  if (isMobile) await fine("brought");
  expect(coached).toHaveLength(1);
  expect(broken).toEqual([]);
});
