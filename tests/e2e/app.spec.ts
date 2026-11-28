import { expect, test } from "@playwright/test";

// Requires the backend on :8000 (BACKEND_URL) with SCHEDULER_ENABLED=false. Network-free: no crawling is triggered here.
test("landing page: one H1, metadata, structured data, no console errors", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await page.goto("/");
  await expect(page.locator("h1")).toHaveCount(1);
  await expect(page).toHaveTitle(/SIGNAL STACK/);
  await expect(page.locator('link[rel="canonical"]')).toHaveCount(1);
  expect(await page.locator('script[type="application/ld+json"]').count()).toBe(1);
  expect(errors).toEqual([]);
});

test("robots, sitemap and llms.txt", async ({ request }) => {
  const robots = await (await request.get("/robots.txt")).text();
  expect(robots).toContain("Disallow: /dashboard");
  const sitemap = await (await request.get("/sitemap.xml")).text();
  expect(sitemap).not.toContain("/dashboard");
  expect((await request.get("/llms.txt")).ok()).toBeTruthy();
});

test("unknown route shows branded 404", async ({ page }) => {
  const res = await page.goto("/nope");
  expect(res?.status()).toBe(404);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("doesn’t exist");
});

test("dashboard is noindex and company setup creates a company", async ({ page }) => {
  await page.goto("/dashboard/setup");
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
  await expect(page.locator("h1")).toHaveCount(1);
  await page.getByLabel("Company name").fill("E2E Co");
  await page.getByLabel("Website URL").fill("https://e2e-co.invalid");
  await page.getByRole("button", { name: /create and research/i }).click();
  await expect(page).toHaveURL(/\/dashboard\/profile/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/company profile/i);
});

test("every sidebar page renders exactly one H1", async ({ page }) => {
  for (const p of ["", "/setup", "/profile", "/interview", "/signal-stack", "/sources", "/feed", "/briefs", "/automation", "/settings"]) {
    await page.goto(`/dashboard${p}`);
    await expect(page.locator("main h1")).toHaveCount(1);
  }
});
