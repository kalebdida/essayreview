import { expect, test } from "@playwright/test";

test("a link opens a page at its top, and the way back leads to where one was", async ({ page, isMobile }) => {
  const y = () => page.evaluate(() => Math.round(window.scrollY)), scroll = (to: number) => page.evaluate((to) => window.scrollTo(0, to), to);
  const lesson = async () => { await page.locator('main a[href^="/academy/"]').last().evaluate((a: HTMLElement) => a.click()); await expect(page).toHaveURL(/\/academy\/./); await expect(page.getByRole("heading", { level: 1 })).toBeVisible(); };
  const list = async () => { await expect(page).toHaveURL(/\/academy$/); await expect(page.locator('main a[href^="/academy/"]').first()).toBeVisible(); };
  await page.goto("/login");
  await page.evaluate(async (email) => {
    const call = (method: string, url: string, body: object) => fetch(url, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    await call("POST", "/api/auth/register", { email, password: "password1234", name: "Walker" }); await call("PATCH", "/api/me", { onboarded: true });
  }, `walker${Date.now()}${Math.random()}@example.com`);

  // A place a little below the top, and one far down: the content of the next page comes late, and the browser would go back down with it.
  await page.route("**/api/academy/*", async (r) => { await new Promise((ok) => setTimeout(ok, 500)); await r.continue(); });
  for (const place of [60, 800]) {
    await page.goto("/academy"); await list();
    await expect.poll(async () => { await scroll(place); return y(); }).toBe(place);
    await lesson();
    await page.waitForTimeout(900);
    expect(await y(), `opened from ${place}`).toBe(0);
    await page.goBack(); await list();
    await expect.poll(y, { message: `back to ${place}` }).toBe(place);
  }
  // the arrow leads there as well, the menu to the top
  await lesson();
  await (isMobile ? page.getByRole("link", { name: "Academy" }).first() : page.getByRole("main").locator('a[href="/academy"]').first()).click();
  await list();
  await expect.poll(y, { message: "the arrow back" }).toBe(800);
  await lesson();
  await page.locator("nav[aria-label=Main]:visible").getByRole("link", { name: "Library" }).click();
  await expect(page).toHaveURL(/\/library$/);
  await page.waitForTimeout(700);
  expect(await y(), "from the menu").toBe(0);
  // a reload, for example when a phone has thrown the page out of its memory
  await page.goto("/academy"); await list();
  await expect.poll(async () => { await scroll(800); return y(); }).toBe(800);
  await page.reload(); await list();
  await expect.poll(y, { message: "after a reload" }).toBe(800);
  // whoever scrolls before the content is there isn't pulled away
  await lesson();
  await page.route("**/api/academy", async (r) => { await new Promise((ok) => setTimeout(ok, 1200)); await r.continue(); });
  await page.goBack(); await expect(page).toHaveURL(/\/academy$/);
  await page.mouse.wheel(0, 4);
  await list();
  await page.waitForTimeout(500);
  expect(await y(), "scrolled meanwhile").toBeLessThan(100);
});
