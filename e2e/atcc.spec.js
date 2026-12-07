import { test, expect } from "@playwright/test";
import { openApp, search, choose } from "./helpers";

// Every result for a place carries an AT&C&C loss section: the site scan,
// the route card (at B, where the energy is used) and Find a customer. Each
// scenario is listed, stacked on the route's grid loss where there is one,
// with the local DisCo's own figure marked.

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
const atccSection = (card, title = "AT&C&C loss") => card.locator("section").filter({ hasText: title }).filter({ has: card.page().getByTestId("scan-atcc") }).first();

// Total = 1 − (1 − grid)(1 − AT&C&C), grid read from the section's own note.
async function checkStacked(sec) {
  await expect(sec.getByTestId("scan-atcc")).toBeVisible({ timeout: 30_000 });
  await expect(sec).toContainText("grid loss plus AT&C&C");
  const grid = Number((await sec.textContent()).match(/([\d.]+)% grid loss plus/)[1]);
  const rows = sec.getByTestId("scan-atcc").locator("tbody tr");
  expect(await rows.count()).toBe(4);                       // the 0% "gross" baseline is left out
  for (const row of await rows.all()) {
    const cells = (await row.locator("td").allTextContents()).map(t => t.trim());
    const atcc = Number(cells[1].replace("%", ""));
    const total = Number(cells[2].replace("%", ""));
    const expected = (1 - (1 - grid / 100) * (1 - atcc / 100)) * 100;
    expect(Math.abs(total - expected)).toBeLessThanOrEqual(0.06);
  }
}

test("scan in Kogi (AEDC): AT&C&C scenarios stacked on grid loss, no DisCo figure claimed", async ({ page }) => {
  const errors = [];
  await openApp(page, { errors });
  const card = await scan(page, "Ajaokuta Steel", "Ajaokuta Steel Co. Ltd (ASCON)");
  const sec = atccSection(card);
  await checkStacked(sec);
  await expect(sec.locator("span.cursor-help", { hasText: /^Scenario$/ })).toBeVisible();  // provenance badge
  await expect(sec.getByText("this DisCo")).toHaveCount(0);
  await expect(sec).toContainText("No AT&C&C figure on record for AEDC");
  expect(errors).toEqual([]);
});

test("scan in Lagos: Eko's own AT&C&C figure is marked, and it's in the copied summary", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const errors = [];
  await openApp(page, { errors });
  const card = await scan(page, "Kasi Cloud", "Kasi Cloud");
  const sec = atccSection(card);
  await checkStacked(sec);
  await expect(sec.locator("tr", { hasText: "this DisCo" })).toContainText("Eko Power actual");
  await card.getByRole("button", { name: "Copy summary" }).click();
  const text = await page.evaluate(() => navigator.clipboard.readText());
  expect(text).toContain("AT&C&C loss scenarios");
  expect(text).toMatch(/\* Eko Power actual, Jul 2026: 12% AT&C&C → [\d.]+% total loss/);
  expect(errors).toEqual([]);
});

test("route card: AT&C&C at B stacked on the route's own grid loss", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const errors = [];
  await openApp(page, { errors });
  const input = await openPalette(page);
  await input.fill("Geregu Power PLC to IKEDC");
  await page.getByRole("dialog").getByText("Geregu Power PLC → IKEDC").click();
  const card = page.getByTestId("route-card");
  await expect(card.getByTestId("route-loss-note")).toBeVisible({ timeout: 30_000 });
  const sec = atccSection(card, "AT&C&C loss at B");
  await checkStacked(sec);
  // The grid loss it stacks on is the route's, as shown in the route stats.
  const routeLoss = (await card.getByTestId("route-loss-note").textContent()).match(/= ([\d.]+)%/)[1];
  // The palette routes from the plant's location (a point, not the GenCo
  // record), so there's no tariff and the loss is "the route's".
  await expect(sec).toContainText(`the route's ${routeLoss}% grid loss`);
  await expect(sec.locator("tr", { hasText: "this DisCo" })).toContainText("Eko Power actual");   // IKEDC is in Lagos
  await card.getByRole("button", { name: "Copy route summary" }).click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain(`AT&C&C loss scenarios (with the route's ${routeLoss}% grid loss)`);
  expect(errors).toEqual([]);
});

test("find a customer: AT&C&C for the customer's DisCo (Ogun → IBEDC)", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const errors = [];
  await openApp(page, { errors });
  await search(page, "Nestle Agbara");
  await choose(page, "Nestle Nigeria PLC Agbara");
  const card = page.getByTestId("connect-card");
  await expect(page.getByTestId("indication")).toBeVisible({ timeout: 30_000 });
  const sec = atccSection(card, "5 · AT&C&C loss");
  const table = sec.getByTestId("scan-atcc");
  await expect(table.locator("tbody tr")).toHaveCount(4);
  await expect(table.locator("thead th")).toHaveCount(2);   // no GenCo picked, so no grid-loss stack
  await expect(table.locator("tr", { hasText: "this DisCo" })).toContainText("IBEDC waterfall assumption");
  await card.getByRole("button", { name: "Copy connection summary" }).click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain("* IBEDC waterfall assumption: 20% AT&C&C");
  expect(errors).toEqual([]);
});
