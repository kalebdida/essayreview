import { expect, test } from "@playwright/test";
// A laptop without a graphics chip draws 3D with its processor, and every page becomes slow. The test browser is such a device.

test("a device that would be slow gets flat pictures, until someone asks for 3D", async ({ page, isMobile }) => {
  const scenes = page.locator("canvas"), flat = page.locator("svg rect.drawn").first();
  await page.goto("/");
  await expect(flat).toBeVisible();
  await expect(scenes).toHaveCount(0);
  await page.evaluate(async (email) => {
    const send = (method: string, url: string, body: object) => fetch(url, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) => { if (!r.ok) throw new Error(url + r.status); });
    await send("POST", "/api/auth/register", { email, password: "password1234", name: "Slow" });
    await send("PATCH", "/api/me", { onboarded: true });
  }, `slow${Date.now()}${Math.random()}@example.com`);
  await page.goto("/settings");
  const choice = page.getByRole("button", { name: /^Pictures in 3D/ }), choose = async (name: string) => { await choice.click(); await page.getByRole("option", { name }).click(); };
  await expect(choice).toHaveText("When the device is fast enough");
  await expect(page.getByText(/This device would draw 3D slowly/)).toBeVisible();
  if (!isMobile) { // there the page may still be moving when a list opens: it stays with its button, and goes when that is out of sight
    await choice.click(); await page.mouse.move(700, 80); await page.mouse.wheel(0, 60);
    const gap = async () => { const b = (await choice.boundingBox())!, l = (await page.getByRole("dialog").boundingBox())!; return Math.round(l.y > b.y ? l.y - b.y - b.height : b.y - l.y - l.height); };
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
    await expect.poll(gap).toBe(6);
    await page.keyboard.press("Escape"); await expect(page.getByRole("dialog")).toHaveCount(0);
  }
  await choose("Always");
  await expect(scenes.first()).toBeVisible();
  await page.reload();
  await expect(choice).toHaveText("Always");
  await expect(scenes.first()).toBeVisible();
  await choose("Never");
  await expect(scenes).toHaveCount(0);
});

test("3D that turns out to stutter is replaced after a few seconds", async ({ page }) => {
  await page.addInitScript(() => { // a graphics chip by name, which manages seven pictures a second
    const real = WebGL2RenderingContext.prototype.getParameter, draw = window.requestAnimationFrame.bind(window);
    WebGL2RenderingContext.prototype.getParameter = function (p) { return p === 0x1f01 ? "Old chip" : real.call(this, p); };
    window.requestAnimationFrame = (f) => window.setTimeout(() => draw(f), 140);
  });
  await page.goto("/");
  await expect(page.locator("canvas").first()).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0, { timeout: 30_000 });
  await expect(page.locator("svg rect.drawn").first()).toBeVisible();
  await page.reload(); // and it is remembered
  await expect(page.locator("svg rect.drawn").first()).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
});
