import { expect, type Page, test } from "@playwright/test";
import { stumbling } from "./axe";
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

test("a tester comes with the owner's link, makes an account and writes, on a phone", async ({ page, isMobile }) => {
  test.skip(!isMobile, "for phones");
  const broken: string[] = [];
  page.on("pageerror", (e) => broken.push(e.message));
  await page.addInitScript(() => { // which way each page goes
    (window as any).ways = []; const start = document.startViewTransition.bind(document);
    document.startViewTransition = ((f: any) => { const t = start(f); t.ready.then(() => { const s = getComputedStyle(document.documentElement, "::view-transition-new(*)"); void s; for (const a of document.getAnimations()) { const e = a.effect as KeyframeEffect; if (e?.pseudoElement?.includes("-new(")) { const x = e.getKeyframes()[0].transform as string; if (x) (window as any).ways.push(x); } } }).catch(() => {}); return t; }) as any;
  });
  const fits = async () => expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  // Whoever opens the app for the first time on a device is welcomed, and not asked for a password.
  await page.goto("/dashboard");
  await page.waitForURL("**/welcome");
  await fits();
  await page.goto("/join");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("You’re invited to try MARGIN.");
  await expect(page.getByRole("listitem")).toHaveCount(3);
  await page.getByRole("link", { name: "Create my account" }).tap(); // in sight without scrolling
  await page.waitForURL("**/register");
  await expect.poll(() => page.evaluate(() => (window as any).ways.length)).toBeGreaterThan(0); // the page moved in
  // The same form signs in, and says so.
  await page.getByRole("radio", { name: "I have an account" }).tap();
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByRole("radio", { name: "I’m new here" }).tap();
  await page.getByLabel("Name").fill("Tester");
  await page.getByLabel("Email").fill(`tester${Date.now()}@example.com`);
  await page.getByLabel("Password").fill("bread");
  await expect(page.getByText("letters", { exact: true })).toHaveClass(/\bon\b/);
  await expect(page.getByText("10 characters")).not.toHaveClass(/\bon\b/);
  await page.getByLabel("Password").fill("bread and 12 rolls");
  await page.getByRole("button", { name: "Show what I typed" }).tap();
  await expect(page.getByLabel("Password")).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Create account" }).tap();
  await page.waitForURL("**/onboarding");
  // Every choice is in sight and marked, without lists of the phone's own; and it is kept.
  await page.getByRole("radio", { name: "From another country" }).tap();
  await page.getByRole("radio", { name: "British" }).tap();
  await page.getByRole("button", { name: "Continue" }).tap();
  await page.getByRole("radio", { name: "Direct" }).tap();
  await expect(page.getByRole("figure")).toContainText("could be in anyone’s essay. Cut it.");
  await page.getByRole("radio", { name: "Thorough" }).tap();
  await fits();
  await page.getByRole("button", { name: "Continue" }).tap();
  await page.getByRole("button", { name: "Start writing" }).tap();
  await page.waitForURL("**/write");
  expect((await (await page.request.get("/api/auth/me")).json()).preferences).toEqual({ applicant_type: "international", english_variant: "british", tone: "direct", editing_intensity: "thorough" });

  await page.getByRole("link", { name: "I already have a draft" }).tap();
  await page.waitForURL("**/essays/new");
  await page.getByRole("radio", { name: /^Supplemental essay/ }).tap();
  await page.getByRole("button", { name: /^Kind of essay/ }).tap();
  await page.getByRole("dialog", { name: "Kind of essay" }).getByRole("option", { name: "Community" }).tap();
  await expect(page.getByRole("button", { name: /^Kind of essay/ })).toHaveText("Community");
  await page.getByPlaceholder(/Paste your draft here/).fill("The ovens were hot by four.");
  await page.getByRole("button", { name: /^More about it/ }).tap();
  await page.getByRole("button", { name: /^Deadline/ }).tap();
  await page.getByRole("dialog", { name: "Deadline" }).getByRole("button", { name: "Month after" }).tap();
  await page.getByRole("dialog", { name: "Deadline" }).getByRole("button", { name: new RegExp(`${new Date(new Date().getFullYear(), new Date().getMonth() + 1, 15).toLocaleDateString("en-US", { month: "long" })} 15`) }).tap();
  await expect(page.getByRole("button", { name: /^Deadline/ })).toContainText("15");
  await fits();
  await page.getByRole("button", { name: "Open in workspace" }).tap();
  await expect(page.getByText("This is still missing.")).toBeVisible(); // said under the field, not in a bubble of the browser's
  await expect(page.getByLabel("Exact prompt")).toBeFocused();
  await page.getByLabel("Exact prompt").fill("What do you bring to a community?");
  await expect(page.getByText("This is still missing.")).toHaveCount(0);
  await page.getByRole("button", { name: "Open in workspace" }).tap();
  await page.waitForURL(/\/essays\/\d+$/);

  // The essay has a bar of its own: text, review, suggestions, history, details.
  await expect(page.locator(".ProseMirror")).toBeVisible();
  for (const [name, seen] of [["Review", "What should MARGIN look at?"], ["Suggestions", "No open suggestions."], ["History", "Save this version"], ["Details", "Save details"]]) {
    await page.getByRole("tab", { name }).tap();
    await expect(page.getByText(seen).first()).toBeVisible();
    await expect(page.locator(".ProseMirror")).toBeHidden();
    await fits();
    await expect.poll(() => stumbling(page), { message: name, timeout: 20_000 }).toEqual([]);
  }
  // Nothing is asked in a window of the browser's: deleting asks in MARGIN's own, and the back button is a no.
  await page.getByRole("button", { name: "Delete", exact: true }).tap();
  await expect(page.getByRole("dialog", { name: "Delete this essay?" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("link", { name: "Essays" }).tap(); // the arrow at the top
  await page.waitForURL("**/essays");
  await page.getByRole("navigation", { name: "Main" }).getByRole("button", { name: "More" }).tap();
  await expect(page.getByRole("dialog", { name: "More" }).getByRole("link", { name: "Settings" })).toBeVisible();
  await expect(page.getByRole("dialog", { name: "More" }).getByRole("link", { name: "Invite testers" })).toHaveCount(0); // that is the owner's
  await page.getByRole("dialog", { name: "More" }).getByRole("link", { name: "Settings" }).tap();
  await page.waitForURL("**/settings");
  await expect(page.getByRole("radio", { name: "Direct" })).toBeChecked();
  expect(broken).toEqual([]);
});

test("a tap on a word stays with MARGIN, and nothing opens a list of the phone's own", async ({ page, isMobile }) => {
  test.skip(!isMobile, "for phones");
  await page.addInitScript(() => document.addEventListener("click", (e) => setTimeout(() => ((window as any).tapped = { on: (e.target as Element).tagName, answered: e.defaultPrevented }))));
  const tap = async (p: Page, what: string) => { await p.locator(what).first().tap(); return p.evaluate(() => new Promise((done) => setTimeout(() => done((window as any).tapped), 50))); };
  // Chrome looks a word up, in a panel of Google's, when a tap on it is left unanswered.
  for (const [url, words] of [["/welcome", "main p"], ["/privacy", "main p"], ["/example", "h1"]]) {
    await page.goto(url);
    expect(await tap(page, words), url).toEqual({ on: expect.any(String), answered: true });
    await expect(page.locator("select")).toHaveCount(0);
  }
  await page.goto("/login");
  expect(await tap(page, "input[type=email]")).toEqual({ on: "INPUT", answered: false }); // the keyboard still comes
  await expect(page.locator("input[type=email]")).toBeFocused();
});
