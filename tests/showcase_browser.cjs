/* Optional real-browser checks for the showcase. Uses the bundled demo date. */
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const base = process.env.DASHBOARD_URL || "http://127.0.0.1:8787";
const output = process.env.SHOWCASE_SCREENSHOTS;

(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH ||
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1260 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  const capture = async (name, locator) => {
    if (!output) return;
    if (name !== "opening") await page.waitForTimeout(1050);
    const options = { path: path.join(output, `resolveiq-${name}.png`) };
    await (locator ? locator.screenshot(options) : page.screenshot(options));
  };
  const intro = page.locator("#showcase-intro");
  const tour = page.locator("#showcase-tour");
  const launch = page.getByRole("button", { name: /Launch Showcase/ });
  const scene = (name) => tour.getByRole("heading", { name, exact: true }).waitFor();
  const next = () => tour.getByRole("button", { name: "Next", exact: true }).click();
  const checks = [];
  const passed = (name) => { checks.push(name); console.log("PASS", name); };

  try {
    await page.goto(base);
    await page.getByRole("button", { name: "Play cinematic intro" }).click();
    await intro.waitFor();
    assert.equal(await intro.locator(".intro-flow li").count(), 4);
    await page.waitForFunction(() => getComputedStyle(document.querySelector(".intro-flow li:last-child")).opacity === "1");
    await capture("opening");
    await intro.waitFor({ state: "hidden", timeout: 4000 });
    await page.getByRole("button", { name: "Play cinematic intro" }).click();
    await page.getByRole("button", { name: "Skip Intro" }).click();
    await intro.waitFor({ state: "hidden" });
    passed("Cinematic sequence, timed dismissal, and Skip Intro");

    await launch.click();
    await scene("A ticket enters ResolveIQ");
    await tour.getByRole("button", { name: "Resume", exact: true }).click();
    await tour.getByRole("button", { name: "Pause", exact: true }).click();
    await page.waitForFunction(() => document.querySelector("#intake-data")?.value.includes('"T-106"'));
    await page.getByRole("button", { name: "Validate & assess preview" }).click();
    await page.waitForFunction(() => document.querySelector("#status").textContent.startsWith("In-memory intake preview"));
    assert.equal(await page.locator("#content tbody tr").count(), 1);
    await next();
    await scene("ResolveIQ checks the information");
    assert.match(await tour.innerText(), /Human review status/);
    assert.doesNotMatch(await tour.innerText(), /Overall classification/);
    await tour.getByRole("button", { name: "Open evidence · T-106" }).click();
    assert.match(await page.locator("#ticket-body").innerText(), /Needs Human Review/);
    assert.match(await page.locator("#ticket-body").innerText(), /owner/i);
    await page.locator("#close-dialog").click();
    passed("T-106 intake preview and missing-owner validation");

    await next();
    await scene("ResolveIQ identifies risks");
    await page.locator(".risk-dial").waitFor();
    assert.deepEqual(await page.locator(".chart-filter strong").allTextContents(), ["3", "1", "5", "1"]);
    await tour.getByRole("button", { name: "Follow T-106 back to Client B" }).click();
    await tour.getByText("Operational risk", { exact: true }).waitFor();
    assert.match(await tour.innerText(), /Operational risk/);
    assert.match(await tour.innerText(), /Human review status/);
    assert.match(await tour.innerText(), /High · Overdue/);
    assert.match(await tour.innerText(), /Needs Human Review/);
    assert.doesNotMatch(await tour.innerText(), /Independent signal|Overall classification/);
    await tour.getByRole("button", { name: "Open evidence · T-106" }).click();
    assert.match(await page.locator("#ticket-body").innerText(), /overdue/);
    assert.match(await tour.innerText(), /Operational risk/);
    assert.match(await tour.innerText(), /Human review status/);
    await page.locator("#close-dialog").click();
    passed("Four operational-risk outcomes and T-106’s separate review status");

    await next();
    await scene("ResolveIQ creates a client portfolio brief");
    await page.locator("#portfolio-report .review-spotlight").waitFor();
    assert.match(await page.locator("#portfolio-report").innerText(), /Client B · 8 record/);
    assert.doesNotMatch(await page.locator("#portfolio-report").innerText(), /T-111|T-101/);
    await capture("portfolio-report");
    passed("Client B scoped portfolio and review spotlight");

    await next();
    await scene("A human makes the decisions");
    await tour.getByText("Operational approval", { exact: true }).waitFor();
    const settingsText = await page.locator("#content").innerText();
    assert.match(settingsText, /separate assessment dimensions/i);
    assert.match(settingsText, /High: a supported blocked-status or overdue finding/);
    assert.match(settingsText, /Medium: an active ticket due today through the configured deadline window, inclusive/);
    assert.match(settingsText, /Low: completed\/cancelled status, or a valid active status and due date with no elevated signal/);
    assert.match(settingsText, /Undetermined: available evidence is insufficient to establish an operational-risk outcome/);
    assert.match(settingsText, /does not suppress independently supported operational-risk findings/i);
    assert.doesNotMatch(settingsText, /takes precedence/i);
    await next();
    await scene("From scattered tickets to clearer decisions.");
    assert.match(await tour.innerText(), /Created by Michelle Sainsbury and Huma Ali/);
    await capture("closing", tour);
    await tour.getByRole("button", { name: "Previous", exact: true }).click();
    await scene("A human makes the decisions");
    await tour.getByRole("button", { name: "Restart", exact: true }).click();
    await scene("A ticket enters ResolveIQ");
    await tour.getByRole("button", { name: "Exit", exact: true }).click();
    await tour.waitFor({ state: "hidden" });
    passed("Human decision step, credits, Previous, Restart, and Exit");

    await page.locator("#client").selectOption("client:Client A");
    await page.locator('nav [data-page="dashboard"]').click();
    await page.locator(".risk-dial").waitFor();
    await capture("desktop");
    await page.locator(".chart-filter.high").click();
    await page.waitForFunction(() => document.querySelector("#risk-filter")?.value === "High");
    await page.locator("#content tbody tr").first().waitFor();
    assert.equal(await page.locator("#content tbody tr").count(), 3);
    passed("Chart legend filters the real ticket list");

    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.locator('nav [data-page="dashboard"]').click();
    await page.locator(".risk-dial").waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.ok(await page.locator("#content > *").first().evaluate((n) => parseFloat(getComputedStyle(n).animationDuration) < 0.01));
    await capture("mobile");
    await page.locator(".cards").first().evaluate((n) => n.scrollIntoView({ block: "start" }));
    await capture("mobile-data");
    await page.getByRole("button", { name: "Play cinematic intro" }).click();
    assert.equal(await intro.locator(".intro-frame").evaluate((n) => getComputedStyle(n).animationName), "none");
    await page.getByRole("button", { name: "Skip Intro" }).click();
    await launch.click();
    await tour.getByRole("button", { name: "Resume", exact: true }).waitFor();
    await tour.getByRole("button", { name: "Exit", exact: true }).click();
    passed("Mobile layout and reduced-motion controls");
    assert.deepEqual(errors, []);
    console.log(`Showcase checks: ${checks.length} passed; no browser errors.`);
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
