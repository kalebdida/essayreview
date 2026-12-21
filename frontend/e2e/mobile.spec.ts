import { expect, test } from "@playwright/test";
test("mobile layouts: landing and auth are usable", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Write with intention/ })).toBeVisible();
  const w = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(w).toBeLessThanOrEqual(1);
  await page.screenshot({ path: "test-results/mobile-landing.png" });
  await page.goto("/login");
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
});
