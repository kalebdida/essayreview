import { expect, test } from "@playwright/test";
import * as fs from "fs";
import * as path from "path";
import { stumbling } from "./axe";
// Two whole reviews that everyone can read before showing MARGIN anything of their own. That they are genuine is checked in backend/tests/test_examples.py.
const read = (name: string) => JSON.parse(fs.readFileSync(path.join(__dirname, "../src/examples", `${name}.json`), "utf8"));
const FIRST = read("laundromat"), SECOND = read("pump");

test("whole reviews can be read and tried without an account", async ({ page }) => {
  const asked = new Set<string>(), broken: string[] = [];
  page.on("request", (r) => { const u = new URL(r.url()); if (u.pathname.startsWith("/api/")) asked.add(`${r.method()} ${u.pathname}`); });
  page.on("pageerror", (e) => broken.push(e.message));
  await page.emulateMedia({ reducedMotion: "reduce" });

  // The front page shows a passage of the first one, with its real notes.
  await page.goto("/");
  const praised = FIRST.result.strengths.find((x: any) => x.quote_ref.paragraph === 5);
  await page.getByRole("button", { name: praised.quote }).click();
  await expect(page.getByText(praised.point, { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Read the whole review" }).click();

  await expect(page.getByRole("heading", { name: "What a review looks like" })).toBeVisible();
  await expect(page.getByText(FIRST.result.verdict).first()).toBeVisible();
  await page.getByRole("button", { name: /The bike pump/ }).click();
  await expect(page.getByText(SECOND.result.verdict).first()).toBeVisible();
  await page.reload(); // the address leads to the same one
  await expect(page.getByText(SECOND.result.verdict).first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  await expect.poll(() => stumbling(page)).toEqual([]);

  // Applying a fix shows what would happen. There is no essay to change, and nothing is sent.
  const fix = page.locator("article").filter({ hasText: SECOND.result.corrections[0].corrected }).first();
  await fix.getByRole("button", { name: "Apply to essay" }).click();
  await expect(page.getByRole("status").filter({ hasText: "In a review of your own" })).toBeVisible();
  await expect(fix.getByText("Applied")).toBeVisible();

  expect([...asked].filter((x) => !/^GET \/api\/(live|auth\/me)$/.test(x))).toEqual([]);
  expect(broken).toEqual([]);
  await page.getByRole("link", { name: "Review my essay" }).click();
  await page.waitForURL("**/register");
});

test("the walk-through can be used with the keyboard alone", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/example");
  const start = page.getByRole("button", { name: "Walk through notes" }), layer = page.getByRole("dialog", { name: "Walk through review notes" });
  await start.press("Enter");
  await expect(layer).toBeFocused();
  for (let i = 0; i < 12; i++) { // round and round, never out of it
    await page.keyboard.press("Tab");
    expect(await layer.evaluate((e) => e.contains(document.activeElement))).toBe(true);
  }
  await page.keyboard.press("ArrowRight");
  await expect(layer).toContainText(/2 of \d+/);
  await expect.poll(() => stumbling(page)).toEqual([]);
  await page.keyboard.press("Escape");
  await expect(layer).toHaveCount(0);
  await expect(start).toBeFocused();
});

test("every tab of a report leads to its part and stays the lit one", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/example");
  const bar = page.getByRole("navigation", { name: "Report sections" });
  await expect(bar).toBeVisible();
  const names = await bar.getByRole("button").allInnerTexts();
  expect(names.length).toBeGreaterThan(3);
  await expect(page.locator("[id^=sec-]")).toHaveCount(names.length); // once a tab was left whose part had moved into another one
  for (const name of [...names].reverse()) {
    await bar.getByRole("button", { name, exact: true }).click();
    await page.waitForTimeout(1400); // until the page has arrived
    await expect(bar.locator("[aria-current]")).toHaveText(name);
    await expect(bar.locator("[aria-current]")).toBeInViewport({ ratio: 0.9 });
  }
  const filters = await page.getByText("Priority", { exact: true }).boundingBox(), end = await bar.boundingBox();
  expect(filters!.y).toBeGreaterThan(end!.y + end!.height); // not half under the bar
});
