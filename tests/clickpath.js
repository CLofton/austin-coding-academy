// Click-path check. Works with both auth providers.
//  local provider    : sign-up lands on the first lesson, run code, mark complete, account shows progress.
//  supabase provider : the sign-up request to Supabase is intercepted (no real email is sent) and must
//                      return the "check your email" message; lesson, runner, guest prompts and pages are checked.
// Usage: NODE_PATH=<dir with puppeteer-core> node tests/clickpath.js https://clofton.github.io/austin-coding-academy/
const puppeteer = require("puppeteer-core");
const BASE_URL = process.argv[2];
(async () => {
  const browser = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox"] });
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  await page.setRequestInterception(true);
  page.on("request", r => {
    if (r.url().includes("/auth/v1/otp")) {
      if (r.method() === "OPTIONS") return r.respond({ status: 204, headers: { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" } });
      return r.respond({ status: 200, contentType: "application/json", headers: { "access-control-allow-origin": "*" }, body: "{}" });
    }
    r.continue();
  });
  const step = (m) => console.log("OK  " + m);
  await page.goto(BASE_URL, { waitUntil: "networkidle2" });
  step("home title: " + await page.title());
  const provider = await page.evaluate(() => ACA_CONFIG.auth.provider + "/" + ACA.auth.name);
  step("auth provider: " + provider);
  const cta = await page.$eval(".hero a.btn", a => [a.textContent, a.getAttribute("href")]);
  step("hero CTA: " + cta.join(" -> "));
  await Promise.all([page.waitForNavigation({ waitUntil: "networkidle2" }), page.click(".hero a.btn")]);
  step("on " + page.url());
  await page.type("#signup-form input[name=first_name]", "Test");
  await page.type("#signup-form input[name=last_name]", "Learner");
  await page.type("#signup-form input[name=email]", "test.learner@example.com");
  await page.type("#signup-form input[name=phone]", "512-555-0100");
  await page.type("#signup-form textarea[name=learning_goals]", "I want to write my first programs.");
  const local = provider.endsWith("/local");
  if (local) {
    await Promise.all([page.waitForNavigation({ waitUntil: "networkidle2" }), page.click("#signup-form button[type=submit]")]);
    if (!/\/learn\/python\/first-program\/\?welcome=1$/.test(page.url())) throw new Error("not on first lesson: " + page.url());
    step("after sign-up landed on " + page.url());
    await page.waitForSelector("#welcome:not([hidden])");
    step("welcome banner shown");
  } else {
    await page.click("#signup-form button[type=submit]");
    await page.waitForFunction(() => /check your email/i.test(document.querySelector("#signup-msg").textContent), { timeout: 20000 });
    step("sign-up form message: " + await page.$eval("#signup-msg", e => e.textContent));
    await page.goto(BASE_URL + "learn/python/first-program/", { waitUntil: "networkidle2" });
  }
  step("lesson h1: " + await page.$eval("h1", e => e.textContent));
  await page.click(".runner .run");
  await page.waitForSelector(".runner .verdict:not([hidden])", { timeout: 90000 });
  step("first code box: " + JSON.stringify(await page.$eval(".runner .out", e => e.textContent)) + " / " + await page.$eval(".runner .verdict", e => e.textContent));
  if (local) {
    await page.click("#complete");
    await page.waitForFunction(() => document.querySelector("#complete").textContent === "Completed");
    step("marked complete");
    await page.goto(BASE_URL + "account/", { waitUntil: "networkidle2" });
    await page.waitForSelector("#account .card");
    step("account: " + (await page.$eval("#account", e => e.innerText.replace(/\s+/g, " ").slice(0, 160))));
  } else {
    step("guest prompt visible: " + !(await page.$eval("#guest", e => e.hidden)));
    await page.click("#complete");
    await page.waitForFunction(() => /\/signup\/\?next=/.test(location.href), { timeout: 10000 });
    step("guest 'Mark complete' sends to sign-up: " + page.url().replace(BASE_URL, ""));
  }
  for (const p of ["courses/", "login/", "about/", "contact/", "learn/python/", "learn/build-with-ai/structured-output/", "learn/keep-ai-safe/sec-s1-threat-model/"]) {
    const r = await page.goto(BASE_URL + p, { waitUntil: "networkidle2" });
    step(p + " " + r.status() + " " + await page.title());
  }
  await page.goto(BASE_URL + "learn/build-with-ai/structured-output/", { waitUntil: "networkidle2" });
  const zip = await page.$eval("a[download]", a => a.href);
  step("starter zip " + await page.evaluate(u => fetch(u).then(r => r.status + " " + r.headers.get("content-type")), zip));
  const fonts = await page.evaluate(() => document.fonts.check('400 16px "Inter"') + "/" + document.fonts.check('16px "JetBrains Mono"'));
  step("self-hosted fonts loaded (Inter/JetBrains Mono): " + fonts);
  if (errors.length) { console.log("PAGE ERRORS:", errors); process.exit(1); } else step("no page JS errors");
  await browser.close();
})().catch(e => { console.error("FAIL", e.message); process.exit(1); });
