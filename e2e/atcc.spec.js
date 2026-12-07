import { test, expect } from "@playwright/test";
import { openApp } from "./helpers";

// Every site scan carries an AT&C&C loss section: each scenario, stacked on
// the best grid source's loss, with the local DisCo's own figure marked.

const openPalette = async (page) => {
  await page.keyboard.press(process.platform === "darwin" ? "Meta+K" : "Control+K");
  const input = page.getByRole("dialog").locator("input").first();
  await expect(input).toBeVisible();
  return input;
};
const scan = async (page, query, pick) => {
  const input = await openPalette(page);
  await input.fill(query);
  await page.getByRole("dialog").getByText(pick).first().click();
  const card = page.getByTestId("scan-card");
  await expect(card.getByTestId("scan-supply")).toBeVisible({ timeout: 30_000 });
  return card;
};

// Total = 1 − (1 − grid)(1 − AT&C&C), and ₦/paid kWh = tariff ÷ that share.
async function checkTable(card) {
  const best = await card.locator("ol li").first().textContent();
  const grid = Number(best.match(/([\d.]+)% grid loss/)[1]);
  const table = card.getByTestId("scan-atcc");
  await expect(table).toBeVisible();
  const rows = table.locator("tbody tr");
  expect(await rows.count()).toBe(4);                       // the 0% "gross" baseline is left out
  for (const row of await rows.all()) {
    const cells = (await row.locator("td").allTextContents()).map(t => t.trim());
    const atcc = Number(cells[1].replace("%", ""));
    const total = Number(cells[2].replace("%", ""));
    const expected = (1 - (1 - grid / 100) * (1 - atcc / 100)) * 100;
    expect(Math.abs(total - expected)).toBeLessThanOrEqual(0.06);
  }
  return table;
}

test("scan in Kogi (AEDC): AT&C&C scenarios stacked on grid loss, no DisCo figure claimed", async ({ page }) => {
  const errors = [];
  await openApp(page, { errors });
  const card = await scan(page, "Ajaokuta Steel", "Ajaokuta Steel Co. Ltd (ASCON)");
  const sec = card.locator("section").filter({ hasText: "AT&C&C loss" }).first();
  await expect(sec.locator("span.cursor-help", { hasText: /^Scenario$/ })).toBeVisible();  // provenance badge
  const table = await checkTable(card);
  await expect(table.getByText("this DisCo")).toHaveCount(0);
  await expect(sec).toContainText("No AT&C&C figure on record for AEDC");
  expect(errors).toEqual([]);
});

test("scan in Lagos: Eko's own AT&C&C figure is marked, and it's in the copied summary", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const errors = [];
  await openApp(page, { errors });
  const card = await scan(page, "Kasi Cloud", "Kasi Cloud");
  const table = await checkTable(card);
  await expect(table.locator("tr", { hasText: "this DisCo" })).toContainText("Eko Power actual");
  await card.getByRole("button", { name: "Copy summary" }).click();
  const text = await page.evaluate(() => navigator.clipboard.readText());
  expect(text).toContain("AT&C&C loss scenarios");
  expect(text).toMatch(/\* Eko Power actual, Jul 2026: 12% AT&C&C → [\d.]+% total loss/);
  expect(errors).toEqual([]);
});
