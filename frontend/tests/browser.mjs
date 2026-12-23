import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const b = await chromium.launch({
  executablePath: process.env.BROWSER,
  headless: true,
});
try {
  const page = await b.newPage({ viewport: { width: 1440, height: 930 } });
  page.setDefaultTimeout(60000);
  await page.goto("http://127.0.0.1:4173");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Open SQL");
  await click("Run query");
  await page.getByText("2500000", { exact: true }).waitFor();
  await click("Hiring simulator");
  await click("Count positions");
  await page.getByText("194", { exact: true }).waitFor();
  await click("Stakeholder KPIs");
  await click("Customer support");
  await page.getByText("Urgent backlog over 24 hours").waitFor();
  await click("Table explorer");
  await click("Preview 20 rows");
  await page.locator("tbody td").first().waitFor();
  await click("Overview");
  await page.getByLabel("Dataset version").selectOption("v1");
  assert.match(await page.locator("body").innerText(), /100,311,895/);
  await page.setViewportSize({ width: 390, height: 844 });
  assert.equal(
    await page.evaluate(() => document.body.scrollWidth <= innerWidth),
    true,
  );
  console.log("Browser checks passed");
} finally {
  await b.close();
}
