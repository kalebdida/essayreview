import type { Page } from "@playwright/test";
import * as fs from "fs";

const AXE = fs.readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");

/** What someone with a screen reader, without a mouse or with weak eyes would stumble over on this page (WCAG 2.2 AA and good practice). */
export async function stumbling(page: Page): Promise<string[]> {
  await page.evaluate(AXE);
  return page.evaluate(() => (window as any).axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] })
    .then((r: any) => r.violations.flatMap((v: any) => v.nodes.map((n: any) => `${v.id}: ${n.html.slice(0, 180)}`))));
}
