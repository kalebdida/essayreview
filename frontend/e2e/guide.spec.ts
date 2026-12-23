import { expect, test } from "@playwright/test";
import { stumbling } from "./axe";

// From a blank page to a draft. What the server keeps and refuses is tested in tests/test_guide.py; the AI's questions are prepared here, everything else is real.
const SAID = ["The third dryer sticks, so you lift the door with your hip.", "I fold towels in thirds so the edge can’t be seen.", "My uncle says a machine tells you what hurts.", "Forty-one noises, listed on a detergent box.", "Mrs. Oyelaran stays two hours for the warmth."];

test("a student goes from the first question to a draft, in their own words", async ({ page, isMobile }) => {
  const broken: string[] = [], coached: string[] = [];
  page.on("pageerror", (e) => broken.push(e.message));
  page.on("request", (r) => { if (/\/api\/guides\/\d+\/(ask|look|threads)$/.test(r.url())) coached.push(r.url().split("/").pop()!); });
  const fine = async (where: string) => {
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), where).toBeLessThanOrEqual(1);
    await expect.poll(() => stumbling(page), { message: where, timeout: 20_000 }).toEqual([]);
  };
  const one = () => expect(page.getByRole("heading", { level: 1 })).toHaveCount(1); // the question before it has left
  // Three questions can be tried before there is an account, and the answers come along.
  await page.goto("/");
  const front = page.locator("#write");
  for (const [i, t] of SAID.slice(0, 3).entries()) { await front.getByRole("textbox").fill(t); await front.getByRole("button", { name: "Keep it" }).click(); await expect(front.locator(".slip", { hasText: t })).toBeVisible(); await expect(front.getByRole("textbox")).toHaveCount(i < 2 ? 1 : 0); }
  await expect(front.getByRole("link", { name: "Go on with my answers" })).toHaveAttribute("href", "/register");
  await page.evaluate(async (email) => {
    const call = (method: string, url: string, body: object) => fetch(url, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    await call("POST", "/api/auth/register", { email, password: "password1234", name: "Writer" }); await call("PATCH", "/api/me", { onboarded: true });
  }, `writer${Date.now()}${Math.random()}@example.com`);

  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Start from a blank page" }).first().click();
  await page.waitForURL("**/write");
  await page.getByRole("button", { name: "Start my personal statement" }).click();
  await page.waitForURL(/\/write\/\d+$/);
  const guide = page.url(), steps = page.getByRole("navigation", { name: "Steps" }), kept = page.getByRole("complementary", { name: "What you kept" }), sheet = page.locator("main .sheet textarea").first();
  await expect(kept.getByText(SAID[0])).toBeVisible();
  await expect(kept).toContainText("2 more, and you can choose one.");
  await fine("collect");
  // A press while the page still slides in counts. This one is on a step that isn't open yet, and MARGIN says why.
  await page.evaluate(async () => {
    document.querySelector("main")!.style.setProperty("view-transition-name", "sliding");
    await (document as any).startViewTransition().ready;
    for (const a of document.getAnimations()) if ((a.effect as KeyframeEffect).pseudoElement?.startsWith("::view-transition")) { a.pause(); a.currentTime = 200; }
  });
  await steps.getByRole("button", { name: "Shape" }).click({ force: true });
  await expect(page.getByRole("alert").filter({ hasText: "Answer two of the questions about your subject first." })).toBeVisible();
  await page.evaluate(() => document.querySelector("main")!.style.removeProperty("view-transition-name"));

  // Enter keeps an answer on a keyboard; on a phone it begins a new line.
  await sheet.fill(SAID[3]);
  if (isMobile) await page.getByRole("button", { name: "Keep it" }).tap(); else await sheet.press("Enter");
  await expect(kept.getByText(SAID[3])).toBeVisible();
  await one();
  await page.getByRole("button", { name: "Skip" }).click();
  await one();
  await sheet.fill(SAID[4]);
  await page.getByRole("button", { name: "Keep it" }).click();
  await expect(kept).toContainText("Enough to choose from.");
  await expect(page.getByText("Saved", { exact: true })).toHaveCount(1, { timeout: 10_000 });
  await page.reload(); // nothing is lost
  await expect(kept.getByRole("button")).toHaveCount(isMobile ? 5 : 6);

  await page.getByRole("button", { name: "Choose one" }).filter({ visible: true }).click();
  const pair = page.getByRole("heading", { name: "Which one could you talk about for ten minutes?" });
  await expect(pair).toBeVisible();
  await fine("choose");
  if (isMobile) await page.locator("main button.slip").first().tap(); else await page.keyboard.press("ArrowLeft");
  await page.getByRole("button", { name: "I know which one it is" }).click();
  await page.getByRole("button", { name: /^Write about: .*Forty-one/ }).click();
  await expect(page.getByRole("heading", { name: "This one." })).toBeVisible();
  for (const q of await page.getByRole("radiogroup").all()) await q.getByRole("radio", { name: "Yes" }).click();
  await expect(page.getByText("It carries an essay.")).toBeVisible();
  await fine("tests");
  await page.getByRole("button", { name: "Find out more about it" }).click();

  // MARGIN asks further only when somebody presses the button.
  await sheet.fill("I am nine, on a crate, with my ear against the door of the third dryer.");
  expect(coached).toEqual([]);
  await page.route("**/ask", (r) => r.fulfill({ json: { words: "ear against the door", question: "What did the door tell your ear that day?" } }));
  await page.getByRole("button", { name: "Ask me more about this" }).click();
  await page.getByRole("textbox", { name: "What did the door tell your ear that day?" }).fill("A bearing was going.");
  await fine("dig");
  await page.getByRole("button", { name: "Keep it" }).click();
  await one();
  await sheet.fill("I listen, I write the noise down, I tell my uncle.");
  await page.getByRole("button", { name: "Keep it" }).click();
  await one();
  await page.getByRole("button", { name: "Give it a shape" }).filter({ visible: true }).click();

  // Every slip lies in one part of a shape, and can be put into another one.
  await page.getByRole("radio", { name: /One moment, opened up/ }).click();
  const slip = page.getByRole("button", { name: /^Move this slip: .*I listen/ });
  await expect(slip).toHaveCount(1);
  await fine("shape");
  await slip.click();
  await page.getByRole("dialog").getByRole("button", { name: "Since then" }).click();
  await expect(page.locator("main li").filter({ has: page.getByRole("heading", { name: "Since then" }) }).getByText("I listen, I write")).toBeVisible();
  await page.getByRole("button", { name: "Start writing" }).click();

  // The slip goes into the text where the cursor stands; the rest is typed.
  await page.getByRole("button", { name: /^Put into the text: .*I am nine/ }).click();
  await expect(sheet).toHaveValue("I am nine, on a crate, with my ear against the door of the third dryer. A bearing was going.");
  await sheet.press("End");
  await sheet.pressSequentially(" There were a lot of noises.");
  await expect(page.getByText("How many, or which ones?")).toBeVisible();
  await fine("write");
  await page.getByRole("button", { name: /^Next: / }).click();
  await expect(sheet).toHaveValue("");
  await sheet.fill("My uncle bought the laundromat before I could read. The machines were older than he was.");
  await steps.getByRole("button", { name: "Read" }).click();
  await expect(page.getByRole("heading", { name: "Read it whole." })).toBeVisible();
  await expect(page.getByText(/is still empty/)).toBeVisible();
  await fine("read");
  await page.getByLabel("Title, only for you").fill("Forty-one noises");
  await page.getByRole("button", { name: "Make it a draft" }).click();
  await page.waitForURL(/\/essays\/\d+$/);
  await expect(page.locator(".ProseMirror p")).toHaveText(["I am nine, on a crate, with my ear against the door of the third dryer. A bearing was going. There were a lot of noises.",
    "My uncle bought the laundromat before I could read. The machines were older than he was."]);
  expect(coached).toEqual(["ask"]);

  // The guide is still there, and knows its draft.
  await page.goto(guide);
  await expect(page.getByRole("link", { name: "Open the draft" })).toBeVisible();
  await page.goto("/write");
  await page.getByRole("button", { name: /^Delete: / }).click({ force: true });
  await page.getByRole("dialog").getByRole("button", { name: "Delete it" }).click();
  await expect(page.getByRole("heading", { name: "Go on where you stopped" })).toHaveCount(0);
  expect(broken).toEqual([]);
});
