import { devices, expect, test } from "@playwright/test";
import * as path from "path";
import * as fs from "fs";
import { stumbling } from "./axe";

const stamp = Date.now();
const admin = { email: `admin${stamp}@example.com`, password: "password1234" };
const student = { email: `student${stamp}@example.com`, password: "password1234" };
const ESSAY = `My grandmother measures rice with the first knuckle of her index finger. Water to the crease, no more. For eleven years I believed this was a law of physics.

Then, in ninth-grade chemistry, I cooked forty-two pots of rice over six weeks, varying the water by five-milliliter steps. My brother started calling me the Rice Scientist, and not kindly.

The data were inconvenient. The knuckle worked in her dented pot and failed in our new one. The rule wasn't wrong; it was local. I still use my knuckle. I just watch the rice.`;

// The test browser has no graphics chip, so it gets flat pictures unless "Pictures in 3D" is set to "Always".
const always3d = (page: any) => page.addInitScript(() => localStorage.setItem("margin-3d", "always"));
const choose3d = (page: any, choice: string) => page.evaluate((v: string) => { localStorage.setItem("margin-3d", v); window.dispatchEvent(new Event("storage")); }, choice);

async function register(page: any, u: { email: string; password: string }, name: string) {
  await page.goto("/register");
  await page.getByLabel("Name").fill(name);
  await page.getByLabel("Email").fill(u.email);
  await page.getByLabel("Password").fill(u.password);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.waitForURL("**/onboarding");
  for (let i = 0; i < 2; i++) await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: /Start writing|Open MARGIN/ }).click(); // the owner goes to the desk, where the link for testers is
  await page.waitForURL(/\/(write|dashboard)$/);
}

async function signIn(p: any, u: { email: string; password: string }) {
  await p.goto("/login");
  await p.getByLabel("Email").fill(u.email);
  await p.getByLabel("Password").fill(u.password);
  await p.getByRole("button", { name: "Sign in" }).click();
}

test.describe.serial("MARGIN end-to-end", () => {
  test("landing page renders with 3D hero and no fake claims", async ({ page }) => {
    await always3d(page);
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Write with intention/ })).toBeVisible();
    await expect(page.locator("canvas")).toHaveCount(2, { timeout: 20000 }); // ambient ink field + 3D hero
    await expect(page.locator("canvas").last()).toBeVisible();
    await expect(page.getByText(/testimonial/i)).toHaveCount(0);
    await page.screenshot({ path: "test-results/landing.png", fullPage: false });
  });

  test("a browser that is too old says so instead of staying empty", async ({ page }) => {
    // This browser is new, so the line that only new ones can read is broken on the way, here and on the page it leads to.
    await page.route(/\/(login|too-old\.html)$/, async (r) => { const a = await r.fetch(); await r.fulfill({ response: a, body: (await a.text()).replace("static{", "static{{") }); });
    await page.goto("/login", { waitUntil: "commit" });
    await expect(page.getByRole("heading", { name: "This browser is too old for MARGIN" })).toBeVisible();
    await page.unroute(/\/(login|too-old\.html)$/);
    await page.reload({ waitUntil: "commit" }); // after the update
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole("heading", { level: 1 }).first()).toContainText("Write with intention");
  });

  test("admin sets up: first user becomes admin, switches model, uploads knowledge", async ({ page }) => {
    await register(page, admin, "Owner");
    await page.goto("/admin/models");
    await expect(page.getByText(/Ollama .* running/)).toBeVisible();
    // Use the fast model for the E2E run
    // Match the model's own name cell: other rows' notes may mention it.
    const row = page.locator("tr").filter({ has: page.locator("td.font-mono", { hasText: /^qwen3:1\.7b/ }) });
    await row.getByRole("button", { name: "Use" }).click();
    await expect(row.getByText("active")).toBeVisible();
    // Upload a markdown guide through the UI
    const f = path.join(__dirname, "fixture-guide.md");
    fs.writeFileSync(f, "# Openings\n\nA strong opening creates curiosity and points somewhere. It need not be dramatic; a precise, concrete first line often works best.\n\n# Reflection\n\nReflection should be earned by specific moments rather than announced as a moral.\n\n# Copyright\n\nCopyright © 2025 by Test Press. All rights reserved.\n");
    await page.goto("/admin/knowledge");
    await page.locator('input[type="file"]').setInputFiles(f);
    await page.getByLabel("Author").fill("MARGIN Test");
    await page.getByRole("button", { name: "Add to knowledge base" }).click();
    await expect(page.locator("tr", { hasText: "fixture-guide" }).getByText("ready")).toBeVisible({ timeout: 120000 });
    await page.locator("a", { hasText: "fixture-guide" }).click();
    await expect(page.getByText("Openings").first()).toBeVisible();
    await expect(page.getByText(/precise, concrete first line/)).toBeVisible();
  });

  test("supplier sends a raw article and accepted essays; they are read without any forms", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email").fill(admin.email);
    await page.getByLabel("Password").fill(admin.password);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL("**/dashboard");
    await page.goto("/admin/supply");
    const article = "How to end an essay\n\n" + ("Many drafts end by announcing a lesson. Readers believe a change they can watch more than a change they are told about. " +
      "Return to an object, a place or a habit from the opening and show what is different now. Cut the last sentence if it only repeats the one before it. ").repeat(3);
    await page.getByTestId("drop-reading").setInputFiles([
      { name: "how-to-end-an-essay.txt", mimeType: "text/plain", buffer: Buffer.from(article) },
      { name: "old-book.mobi", mimeType: "application/octet-stream", buffer: Buffer.from("x") },
    ]);
    await expect(page.getByRole("listitem").filter({ hasText: "how-to-end-an-essay.txt" }).getByText("Received")).toBeVisible();
    await expect(page.getByText(/Save it as EPUB or PDF/)).toBeVisible();
    const book = page.getByRole("button", { name: /^how to end an essay/i });
    await expect(book).toBeVisible();
    // Read to the end by the real local model, with nothing else to click.
    await book.click();
    await expect(page.getByRole("button", { name: "Read again" })).toBeVisible({ timeout: 8 * 60_000 });
    // Two essays in one file stay private by default, and wait their turn behind student reviews.
    await page.getByTestId("drop-essays").setInputFiles({ name: "accepted.txt", mimeType: "text/plain", buffer: Buffer.from(`Essay 1\n\n${ESSAY}\n\nEssay 2\n\n${ESSAY.replace(/rice/g, "bread").replace(/grandmother/g, "uncle")}`) });
    await expect(page.getByText("2 essays added.")).toBeVisible();
    await expect(page.getByText("Private", { exact: true })).toHaveCount(2);
    await page.screenshot({ path: "test-results/supply.png", fullPage: true });
  });

  test("student writes, autosaves, runs a real local review, accepts a suggestion", async ({ page }) => {
    await register(page, student, "Student");
    await page.getByRole("link", { name: "I already have a draft" }).click();
    await page.waitForURL("**/essays/new");
    await page.getByPlaceholder(/e.g. The rice essay/).fill("The rice essay");
    await page.getByPlaceholder(/Paste your draft here/).fill(ESSAY);
    await expect(page.getByText(/^\d+ of 650 words$/)).toBeVisible();
    await page.getByRole("button", { name: "Open in workspace" }).click();
    await page.waitForURL(/\/essays\/\d+$/);
    const wc = page.getByTestId("word-count");
    await expect(wc).toHaveText(/ \/ 650 words/);
    const before = parseInt((await wc.textContent())!);
    // edit + autosave
    await page.locator(".ProseMirror").click();
    await page.keyboard.press("Control+End");
    await page.keyboard.type(" Every pot taught me something.");
    await expect(wc).toHaveText(new RegExp(`^${before + 5} `));
    await expect(page.getByText("All changes saved")).toBeVisible({ timeout: 10000 });
    await page.reload();
    await expect(page.locator(".ProseMirror")).toContainText("Every pot taught me something.");
    // the small model is active (admin chose it): the UI says it suits grammar/proofreading, not editorial lenses
    await page.getByRole("radio", { name: /^Comprehensive/ }).click();
    await expect(page.getByText(/Small model active \(qwen3:1.7b\)/)).toBeVisible();
    // run a real review (grammar mode is the fastest)
    await page.getByRole("radio", { name: /^Grammar/ }).click();
    await expect(page.getByText(/Small model active/)).toHaveCount(0);
    await expect(page.getByText(/which suits this lens/)).toBeVisible();
    await page.getByRole("button", { name: /Run Grammar Review/ }).click();
    await expect(page.getByText(/Reviewing|Queued/)).toBeVisible();
    // the page being read, in 3D and flat; then the processor belongs to the local model
    await choose3d(page, "always");
    await expect(page.locator("aside canvas")).toBeVisible({ timeout: 20_000 });
    await choose3d(page, "never");
    await expect(page.locator("canvas")).toHaveCount(0);
    await expect(page.locator("aside svg rect.drawn").first()).toBeVisible();
    await expect(page.getByText("Your review is ready.")).toBeVisible({ timeout: 12 * 60_000 });
    await page.getByText("Your review is ready.").click();
    await page.waitForURL(/\/reviews\/\d+/);
    await expect(page.getByText(/^MARGIN looked for .* in your essay/)).toBeVisible();
    await expect(page.getByRole("button", { name: /Walk through notes/ })).toBeVisible();
    await choose3d(page, "always");
    await expect(page.locator("main canvas")).toBeVisible({ timeout: 20_000 }); // the essay's own page with its strokes
    await choose3d(page, "never");
    // on paper: notes that still wait to be scrolled into view must be there too
    await page.emulateMedia({ media: "print" });
    for (const note of await page.locator("main article").all()) await expect(note).toHaveCSS("opacity", "1");
    await page.emulateMedia({ media: null });
    await page.screenshot({ path: "test-results/report.png", fullPage: true });
    // every highlighted mark text must be in the essay
    const marks = await page.locator("mark").allTextContents();
    const essayText = (await page.locator('[aria-label="Your essay with annotations"]').textContent()) || "";
    for (const m of marks) expect(essayText).toContain(m);
  });

  test("a draft from Google Docs, a file or a PDF arrives with its paragraphs and signs", async ({ page }) => {
    await signIn(page, student);
    await page.waitForURL("**/dashboard");
    await page.goto("/essays/new");
    const lines = ["I didn't mean to count them. \"Eleven,\" my aunt said, & she was right.", "The pool opens at five.", "I'm the one who holds the door."];
    await page.locator('input[type="file"]').setInputFiles({ name: "from docs.txt", mimeType: "text/plain", buffer: Buffer.from(lines.join("\n")) });
    const box = page.getByPlaceholder(/Paste your draft here/);
    await expect(box).toHaveValue(lines.join("\n"));
    await box.fill(`${lines.join("\n")} Always.`);
    await page.getByRole("button", { name: "Open in workspace" }).click();
    const paragraphs = page.locator(".ProseMirror p");
    await expect(paragraphs).toHaveText([lines[0], lines[1], `${lines[2]} Always.`]);
    // a PDF: a break at the end of each printed line, and joined letters
    await paragraphs.first().click();
    await page.keyboard.press("Control+a");
    await page.locator(".ProseMirror").evaluate((el, text) => {
      const d = new DataTransfer(); d.setData("text/plain", text);
      el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: d, bubbles: true, cancelable: true }));
    }, "The pool opens at \ufb01ve. I unhook the ropes while the water is still \ufb02at and\nnobody has spoken yet.\nBy six the retired mail carrier has done forty laps, and the o\ufb03ce light is\nthe only light in the building.");
    await expect(paragraphs).toHaveText(["The pool opens at five. I unhook the ropes while the water is still flat and nobody has spoken yet.",
      "By six the retired mail carrier has done forty laps, and the office light is the only light in the building."]);
    await expect(page.getByText("All changes saved")).toBeVisible({ timeout: 10000 });
    await page.evaluate((id) => fetch(`/api/essays/${id}`, { method: "DELETE" }), page.url().split("/").pop());
  });

  test("student data is isolated and admin pages are protected", async ({ page, request }) => {
    await page.goto("/login");
    await page.getByLabel("Email").fill(student.email);
    await page.getByLabel("Password").fill(student.password);
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.waitForURL("**/dashboard");
    await page.goto("/admin");
    await page.waitForURL("**/dashboard");
    for (const url of ["/api/admin/users", "/api/supply"]) expect((await page.request.get(url)).status()).toBe(403);
    expect(JSON.stringify(await (await page.request.get("/api/examples")).json())).not.toContain("Accepted essay"); // supplied essays stay private
    await page.goto("/academy/openings");
    await expect(page.getByRole("heading", { name: "Openings" })).toBeVisible();
    await page.getByRole("button", { name: "Mark as done" }).click();
    await expect(page.getByText("Lesson done")).toBeVisible();
  });

  test("the owner changes a lesson, gets MARGIN's text back, and writes one of their own", async ({ page }) => {
    await signIn(page, admin);
    await page.waitForURL("**/dashboard");
    await page.goto("/admin/academy");
    const list = page.getByRole("listitem").getByRole("button"), save = page.getByRole("button", { name: "Save", exact: true }), sheet = page.getByRole("dialog");
    await list.filter({ hasText: /^Openings/ }).click();
    await expect(page.getByLabel("Title")).toHaveValue("Openings");
    await expect(save).toHaveCount(0); // nothing to save yet
    const one = page.getByLabel("In one sentence"), before = await one.inputValue();
    await one.fill("One line, and somebody wants the next.");
    // What isn't saved doesn't get lost by a press on the wrong lesson.
    await list.filter({ hasText: /^Endings/ }).click();
    await sheet.getByRole("button", { name: "Cancel" }).click();
    await expect(page.getByLabel("Title")).toHaveValue("Openings");
    await save.click();
    await expect(page.getByText("You’ve changed it.")).toBeVisible();
    await expect(save).toHaveCount(0);
    const summary = async () => (await (await page.request.get("/api/academy/openings")).json()).summary;
    expect(await summary()).toBe("One line, and somebody wants the next.");
    await page.getByRole("button", { name: "Undo my changes" }).click();
    await sheet.getByRole("button", { name: "Bring it back" }).click();
    await expect(one).toHaveValue(before);
    expect(await summary()).toBe(before);

    await page.getByRole("button", { name: "New lesson" }).click();
    await page.getByLabel("Title").fill("Letters to a grandmother");
    await page.getByLabel("The text of the lesson").fill("## Write to one person\n\nIt *changes* the voice.");
    await page.getByRole("button", { name: /^Questions/ }).click();
    await page.getByRole("button", { name: "Add a question" }).click();
    await page.getByLabel("The question").fill("Who is it for?");
    await page.getByLabel("Question 1, answer 1").fill("Everybody");
    await save.click();
    await expect(page.getByText("needs at least two answers")).toBeVisible();
    await page.getByLabel("Question 1, answer 2").fill("One person");
    await page.getByRole("button", { name: "Right" }).nth(1).click();
    await save.click();
    await expect(page.getByText("Hidden from students.")).toBeVisible();
    const made = await (await page.request.get("/api/academy/letters-to-a-grandmother")).json();
    expect(made.quiz).toEqual([{ q: "Who is it for?", options: ["Everybody", "One person"], answer: 1, explanation: "" }]);
    await page.getByRole("button", { name: "Show it to students" }).click();
    await expect(page.getByText("Students see this lesson.")).toBeVisible();
    await page.getByRole("button", { name: "Delete it" }).click();
    await sheet.getByRole("button", { name: "Delete it" }).click();
    await expect(page.getByLabel("Title")).toHaveCount(0);
    await expect(list.filter({ hasText: "grandmother" })).toHaveCount(0);
  });

  test("no word is lost: without a connection, on two devices, and after deleting everything", async ({ page, browser }) => {
    const open = async (p: any) => {
      await p.goto("/login");
      await p.getByLabel("Email").fill(student.email);
      await p.getByLabel("Password").fill(student.password);
      await p.getByRole("button", { name: "Sign in" }).click();
      await p.waitForURL("**/dashboard");
    };
    const write = async (p: any, words: string) => { await p.locator(".ProseMirror").click(); await p.keyboard.press("Control+End"); await p.keyboard.type(words); };
    const saved = async () => (await (await page.request.get(`/api/essays/${id}`)).json()).content_text as string;
    const phone = await (await browser.newContext({ ...devices["Pixel 7"] })).newPage();
    await open(page);
    await open(phone);
    const id = await page.evaluate(async () => (await (await fetch("/api/essays", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: "Rice", content_html: "<p>My grandmother measures rice.</p>" }) })).json()).id);
    for (const p of [page, phone]) { await p.goto(`/essays/${id}`); await expect(p.locator(".ProseMirror")).toContainText("measures rice"); }

    await phone.context().setOffline(true);
    await write(phone, " Written on the bus.");
    await expect(phone.getByText(/No connection\. Your last changes are still here/)).toBeVisible();
    await phone.context().setOffline(false);
    await expect(phone.getByText("All changes saved")).toBeVisible();
    await expect.poll(saved).toBe("My grandmother measures rice. Written on the bus.");

    // a school's Wi-Fi answers with its own sign-in page: that is not "saved"
    await phone.route(`**/api/essays/${id}`, (r) => r.fulfill({ status: 200, contentType: "text/html", body: "<p>Welcome to the school's Wi-Fi. Please sign in." }));
    await write(phone, " And at school.");
    await expect(phone.getByText("Not saved yet")).toBeVisible();
    await phone.unroute(`**/api/essays/${id}`);
    await expect.poll(saved, { timeout: 20_000 }).toBe("My grandmother measures rice. Written on the bus. And at school.");

    // the server has fallen asleep: its host holds the question, and says at once to a page that MARGIN is still starting
    let asleep = true;
    await phone.route(`**/api/essays/${id}`, async (r) => { while (asleep) await new Promise((f) => setTimeout(f, 200)); await r.continue(); });
    await phone.route("**/api/live", (r) => (asleep ? r.fulfill({ status: 503, contentType: "text/html", headers: { "x-render-routing": "hibernate-pending-wake" }, body: "Loading" }) : r.continue()));
    await write(phone, " And at night.");
    const waking = phone.getByText("MARGIN was asleep and is waking up.");
    await expect(waking).toBeVisible();
    asleep = false;
    await expect(waking).toBeHidden();
    await expect.poll(saved).toBe("My grandmother measures rice. Written on the bus. And at school. And at night.");

    await write(page, " Written at the desk."); // still showing the text from before
    await expect(page.getByText(/also changed on another device/)).toBeVisible({ timeout: 20_000 }); // the local model may still be reading, and keeps the processor busy
    await expect.poll(saved).toBe("My grandmother measures rice. Written at the desk.");
    await page.getByRole("tab", { name: "History" }).click();
    await expect(page.getByText("Written on another device or in another window")).toBeVisible();

    await phone.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); // the phone is picked up again
    await expect(phone.locator(".ProseMirror")).toContainText("Written at the desk.");

    await page.locator(".ProseMirror").click();
    await page.keyboard.press("Control+A");
    await page.keyboard.press("Delete");
    await expect.poll(saved).toBe("");
    await write(page, "Something else entirely.");
    await expect.poll(saved).toBe("Something else entirely.");
    const texts = await page.evaluate(async (id) => Promise.all((await (await fetch(`/api/essays/${id}/versions`)).json()).map(async (v: any) => (await (await fetch(`/api/essays/${id}/versions/${v.id}`)).json()).content_text)), id);
    for (const t of ["And at night.", "Written at the desk."]) expect(texts.some((x: string) => x.endsWith(t))).toBe(true);
  });

  test("a student asks the books and gets an answer with the page it stands on", async ({ page }) => {
    await signIn(page, student);
    await page.waitForURL("**/dashboard");
    await page.goto("/library");
    const shelf = page.getByRole("region", { name: "Ask the books" });
    await expect(shelf.locator("[data-book]")).not.toHaveCount(0);
    await page.getByLabel("Your question about writing").fill("How should the last sentence of my essay work?");
    await page.getByRole("button", { name: "Ask", exact: true }).click();
    await expect(shelf.getByText(/^Looking through/)).toBeVisible();
    const answer = page.getByTestId("answer");
    await expect(answer.getByRole("heading", { name: "How should the last sentence of my essay work?" })).toBeVisible({ timeout: 240000 });
    await expect(answer.getByText(/How to end an essay|MARGIN Test/).first()).toBeVisible(); // whatever the small model says: where to look is always there
    await expect.poll(() => stumbling(page), { timeout: 20_000 }).toEqual([]); // the points fade in one after the other
    // one book only, and nothing is kept
    await shelf.locator("[data-book]").first().click();
    await expect(shelf.getByText(/^Only asking/)).toBeVisible();
    await page.reload();
    await expect(shelf.locator("[data-book]").first()).toHaveAttribute("aria-pressed", "false");
    await expect(page.getByTestId("answer")).toHaveCount(0);
    // whose the books are, and from there back to what one of them teaches
    await shelf.getByRole("link", { name: "Credits" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Credits" })).toBeVisible();
    await page.getByRole("link", { name: /fixture-guide.*MARGIN Test.*© 2025 Test Press/i }).click();
    await expect(shelf.locator('[data-book][aria-pressed="true"]')).toHaveCount(1);
    await expect(shelf.getByText(/^Only asking/)).toBeVisible();
    await page.goto("/library");
    // the advice below: found by a word, read beside the list, kept for later
    await page.getByLabel("Find advice").fill("hook");
    await expect(page.getByText(/^\d+ of \d+$/)).toBeVisible();
    await page.getByRole("button", { name: /^Not every opening needs a hook/ }).click();
    await expect(page.getByText(/If the first line is louder than the essay/)).toBeVisible();
    await page.getByRole("button", { name: "Save it", exact: true }).click();
    await expect(page.getByRole("button", { name: "Saved", exact: true })).toBeDisabled();
    await page.getByLabel("Find advice").fill("");
    await page.getByRole("group", { name: "Part of the essay" }).getByRole("button", { name: /^The ending/ }).click();
    await expect(page.getByText(/If the first line is louder than the essay/)).toHaveCount(0);
    await expect.poll(() => stumbling(page), { timeout: 20_000 }).toEqual([]);
    await page.getByRole("group", { name: "What to look at" }).getByRole("button", { name: /^Saved/ }).click();
    await page.getByRole("button", { name: /^Remove Not every opening/ }).click();
    await expect(page.getByText("Nothing saved yet")).toBeVisible();
  });

  test("every page works for a screen reader and has a name of its own", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const names = new Map<string, string>();
    const look = async (...urls: string[]) => {
      for (const url of urls) {
        await page.goto(url);
        await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
        await expect.poll(() => stumbling(page), { message: url, timeout: 20_000 }).toEqual([]);
        const name = await page.title();
        expect(names.get(name), `${url} is called "${name}"`).toBeUndefined();
        names.set(name, url);
      }
    };
    const enter = async (u: { email: string; password: string }) => {
      await page.context().clearCookies(); // whoever is signed in already is led from the sign-in page to the desk
      await page.goto("/login");
      await page.getByLabel("Email").fill(u.email);
      await page.getByLabel("Password").fill(u.password);
      await page.getByRole("button", { name: "Sign in" }).click();
      await page.waitForURL("**/dashboard");
    };
    await look("/", "/welcome", "/join", "/example", "/login", "/register", "/privacy", "/new-password", "/no/such/page");
    await enter(student);
    for (const url of ["/login", "/register"]) { await page.goto(url); await page.waitForURL("**/dashboard"); }
    const review = await page.evaluate(async () => {
      const get = async (url: string) => (await fetch(`/api${url}`)).json();
      for (const e of await get("/essays")) for (const r of await get(`/essays/${e.id}/reviews`)) if (r.status === "completed") return { id: r.id, essay: e.id };
    });
    await look("/dashboard", "/write", "/essays", "/essays/new", `/essays/${review!.essay}`, `/reviews/${review!.id}`, "/projects", "/academy", "/library", "/library/credits", "/settings", "/onboarding");
    const project = await (await page.request.post("/api/projects", { data: { name: "Spring applications" } })).json();
    const [lesson, principle] = await page.evaluate(async () => Promise.all(["academy", "principles"].map(async (x) => (await (await fetch(`/api/${x}`)).json())[0])));
    await look(`/projects/${project.id}`, `/academy/${lesson.slug}`, `/library/principles/${principle.id}`);
    // What was deleted, never existed or belongs to someone else says so, with a way on.
    for (const url of ["/essays/999999", "/reviews/999999", "/projects/999999", "/essays/mine", "/write/999999", "/academy/nothing", "/library/principles/999999", "/library/examples/999999"]) {
      await page.goto(url);
      await expect(page.getByRole("heading", { level: 1, name: "It was cut in revision." }), url).toBeVisible();
      await expect(page.getByRole("main").getByRole("link")).toHaveCount(1);
      await expect.poll(() => stumbling(page), { message: url, timeout: 20_000 }).toEqual([]);
    }
    await enter(admin);
    const source = await page.evaluate(async () => (await (await fetch("/api/knowledge/sources")).json())[0]);
    await look("/invite", `/admin/knowledge/${source.id}`, ...["", "/supply", "/knowledge", "/principles", "/examples", "/academy", "/models", "/users", "/settings", "/quality", "/dataset", "/errors"].map((x) => `/admin${x}`));
  });

  test("a forgotten password: the owner makes a link, it works once, and other devices are signed out", async ({ page, browser }) => {
    const laptop = await (await browser.newContext()).newPage();
    const phone = await (await browser.newContext({ ...devices["Pixel 7"] })).newPage();
    await signIn(laptop, student);
    await laptop.waitForURL("**/dashboard");
    await signIn(page, admin);
    await page.waitForURL("**/dashboard");
    await page.goto("/admin/users");
    await page.getByRole("row", { name: new RegExp(student.email) }).getByRole("button", { name: "Make a link" }).click();
    const link = await page.getByLabel("Link for choosing a new password").inputValue();
    await phone.goto(link);
    await expect(phone.getByLabel("Email")).toHaveValue(student.email);
    await phone.getByLabel("New password").fill("remembered9876");
    await phone.getByRole("button", { name: "Save and sign in" }).click();
    await phone.waitForURL("**/dashboard");
    await laptop.goto("/essays");
    await laptop.waitForURL(/\/login/);
    await signIn(laptop, student); // the old password
    await expect(laptop.getByText("Incorrect email or password.")).toBeVisible();
    await laptop.goto(link);
    await laptop.getByLabel("New password").fill("once-more-5678");
    await laptop.getByRole("button", { name: "Save and sign in" }).click();
    await expect(laptop.getByText(/used already or is too old/)).toBeVisible();
  });
});
