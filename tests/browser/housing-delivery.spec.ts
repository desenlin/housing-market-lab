import { test, expect } from "@playwright/test";

test("Fullerton housing types, totals and affordability follow the HCD stage", async ({ page }) => {
  await page.route(/google-analytics\.com|googletagmanager\.com|tile\.openstreetmap\.org/, route => route.abort());
  await page.goto("./");
  await page.getByRole("tab", { name: "Housing Supply", exact: true }).click();
  const release = page.waitForResponse(/\/data\/hcd\/releases\/[^/]+\/annual\.json/);
  await page.getByLabel("Supply data lens").selectOption("delivery");
  const data = await (await release).json();
  const cell = data.regions.find((r: { name: string }) => r.name === "Fullerton").annual[data.years.indexOf(2025)];
  await page.getByLabel("HCD reporting year").selectOption("2025");
  await page.getByLabel("Housing delivery figure").selectOption("type");
  await page.getByText("View housing type counts", { exact: true }).click();
  for (const [stage, label] of [["permits", "HCD permitted units"], ["completions", "Completed units"]]) {
    await page.getByLabel("HCD metric", { exact: true }).selectOption(stage);
    const table = page.getByRole("table", { name: `${label} by housing type in 2025` });
    await expect(table.getByRole("columnheader", { name: "Fullerton" })).toBeVisible();
    for (const key of ["2-4", "Other", "5+"]) {
      const row = table.getByRole("row").filter({ has: page.getByText(data.types[key], { exact: true }) });
      await expect(row.getByRole("cell")).toHaveText(cell[stage].types[key].toLocaleString("en-US"));
    }
    await expect(table.locator("tfoot td")).toHaveText(cell[stage].total.toLocaleString("en-US"));
    const housing = stage === "permits" ? "permitted" : "completed";
    await expect(page.getByText(`Reported affordability of ${housing} housing`)).toBeVisible();
  }
});
