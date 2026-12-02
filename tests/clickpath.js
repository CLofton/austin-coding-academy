// Click-path check: home -> CTA -> sign-up -> first lesson -> run code -> mark complete -> account.
// Usage: NODE_PATH=<dir with puppeteer-core> node tests/clickpath.js https://clofton.github.io/austin-coding-academy/
const puppeteer = require("puppeteer-core");
const BASE_URL = process.argv[2];
(async () => {
  const browser = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  const step = (m) => console.log("OK  " + m);
  await page.goto(BASE_URL, { waitUntil: "networkidle2" });
  step("home title: " + await page.title());
  const cta = await page.$eval(".hero a.btn", a => [a.textContent, a.getAttribute("href")]);
  step("hero CTA: " + cta.join(" -> "));
  await Promise.all([page.waitForNavigation({ waitUntil: "networkidle2" }), page.click(".hero a.btn")]);
  step("on " + page.url());
  await page.type("#signup-form input[name=name]", "Test");
  await page.type("#signup-form input[name=email]", "test.learner@example.com");
  await Promise.all([page.waitForNavigation({ waitUntil: "networkidle2" }), page.click("#signup-form button[type=submit]")]);
  const url = page.url();
  if (!/\/learn\/python\/first-program\/\?welcome=1$/.test(url)) throw new Error("not on first lesson: " + url);
  step("after sign-up landed on " + url);
  await page.waitForSelector("#welcome:not([hidden])");
  step("welcome banner: " + (await page.$eval("#welcome", e => e.textContent.trim())));
  step("lesson h1: " + await page.$eval("h1", e => e.textContent));
  await page.click(".runner .run");
  await page.waitForSelector(".runner .verdict:not([hidden])", { timeout: 90000 });
  step("first code box output: " + JSON.stringify(await page.$eval(".runner .out", e => e.textContent)) + " verdict: " + await page.$eval(".runner .verdict", e => e.textContent));
  await page.click("#complete");
  await page.waitForFunction(() => document.querySelector("#complete").textContent === "Completed");
  step("marked complete");
  await page.goto(BASE_URL + "account/", { waitUntil: "networkidle2" });
  await page.waitForSelector("#account .card");
  step("account: " + (await page.$eval("#account", e => e.innerText.replace(/\s+/g, " ").slice(0, 220))));
  await page.goto(BASE_URL + "learn/python/", { waitUntil: "networkidle2" });
  step("course page done rows: " + await page.$$eval("li.done", l => l.length));
  for (const p of ["courses/", "login/", "about/", "contact/", "learn/build-with-ai/structured-output/", "learn/keep-ai-safe/sec-s1-threat-model/"]) {
    const r = await page.goto(BASE_URL + p, { waitUntil: "networkidle2" });
    step(p + " " + r.status() + " " + await page.title());
  }
  const zip = await page.$eval("a[download]", a => a.href);
  const zs = await page.evaluate(u => fetch(u).then(r => r.status + " " + r.headers.get("content-type")), zip); step("starter zip " + zs);
  if (errors.length) console.log("PAGE ERRORS:", errors); else step("no page JS errors");
  await browser.close();
})().catch(e => { console.error("FAIL", e.message); process.exit(1); });
