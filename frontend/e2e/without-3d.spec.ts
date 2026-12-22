import { expect, test } from "@playwright/test";
// Old phones, and browsers whose graphics are switched off. The scenes are decoration: every page has to open without them.
test.use({ launchOptions: { args: ["--disable-3d-apis"], executablePath: process.env.PW_CHROMIUM || undefined } });

test("everything opens on a device without 3D graphics", async ({ page }) => {
  const broken: string[] = [];
  page.on("pageerror", (e) => broken.push(e.message));
  await page.goto("/");
  expect(await page.evaluate(() => document.createElement("canvas").getContext("webgl2"))).toBeNull();
  await expect(page.getByRole("heading", { name: /Write with intention/ })).toBeVisible();
  await expect(page.locator("svg rect.drawn").first()).toBeVisible(); // the pages of the scene, drawn flat
  await expect(page.locator("canvas")).toHaveCount(0);
  await page.goto("/login");
  await expect(page.getByLabel("Password")).toBeVisible();
  await page.goto("/no/such/page");
  await expect(page.getByRole("heading", { name: "It was cut in revision." })).toBeVisible();
  expect(broken).toEqual([]);
});
