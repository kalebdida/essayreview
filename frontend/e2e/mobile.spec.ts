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

test("installs as an app, shows an offline page, and keeps no private pages on the device", async ({ page, context }) => {
  await page.goto("/");
  await page.evaluate(async () => { await navigator.serviceWorker.ready; });
  await page.reload();
  const cdp = await context.newCDPSession(page);
  const { installabilityErrors } = await cdp.send("Page.getInstallabilityErrors");
  expect(installabilityErrors.filter((e: any) => e.errorId !== "in-incognito")).toEqual([]); // test browsers are always incognito
  const kept = await page.evaluate(async () => { const out: string[] = []; for (const k of await caches.keys()) for (const r of await (await caches.open(k)).keys()) out.push(new URL(r.url).pathname); return out; });
  expect(kept.sort()).toEqual(["/offline.html", "/waking.html"]); // both are the same for everybody
  await context.setOffline(true);
  await page.goto("/dashboard");
  await expect(page.getByText(/offline/i).first()).toBeVisible();
  await context.setOffline(false);
});
