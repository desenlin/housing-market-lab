import { test, expect } from "@playwright/test";

test("the archive includes older editions and labels clarifications beside the original text", async ({ page }) => {
  await page.route(/google-analytics\.com|googletagmanager\.com|tile\.openstreetmap\.org/, (route) => route.abort());
  await page.goto("./");
  await page.getByRole("tab", { name: "Market Brief", exact: true }).click();
  const archive = page.getByRole("region", { name: "Reviewed market briefs" });
  await expect(archive.getByText("August 2026", { exact: true })).toBeVisible();
  const september = archive.locator(".brief-archive-item").filter({ has: page.getByText("September 2026", { exact: true }) });
  await expect(september.locator(".brief-clarification")).toContainText("138 of 140");
  await expect(september.locator("summary").first()).toContainText("Prepared Sep 14, 2026 · Observations through Aug 31, 2026");
  const november = archive.locator(".brief-archive-item").filter({ has: page.getByText("November 2026", { exact: true }) });
  await expect(november.locator(".brief-clarification")).toBeVisible();
  await expect(november.locator(".brief-clarification")).toContainText("57 of 85");
  await november.locator("summary").first().click();
  await expect(november.locator(".brief-answer").filter({ hasText: "active listings increased by 20.7%" })).toBeVisible();
});
