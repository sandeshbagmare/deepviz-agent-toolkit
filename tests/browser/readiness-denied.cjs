// Deny every network request (CDN runtime missing) and report readiness, error channel, alert and data table.
// Usage: node tests/browser/readiness-denied.cjs <dir with node_modules/playwright> <html>...
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {createRequire} = require('node:module');
const [tools, ...pages] = process.argv.slice(2);
const {chromium} = createRequire(path.join(tools, 'package.json'))('playwright');
(async () => {
  const browser = await chromium.launch({headless: true});
  for (const html of pages) {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push('page: ' + e));
    await page.route('https://**/*', route => route.abort());
    await page.goto(pathToFileURL(html).href, {waitUntil: 'load'});
    const out = await page.evaluate(async () => {
      const thenable = typeof window.deepvizReady?.then === 'function';
      const ready = await Promise.race([window.deepvizReady.then(() => 'fulfilled', e => 'rejected: ' + e),
        new Promise(r => setTimeout(() => r('timeout'), 5000))]);
      return {thenable, ready, renderError: document.body.dataset.renderError ?? null,
        alert: document.querySelector('[role="alert"]')?.textContent ?? null,
        table: [...document.querySelectorAll('tbody td')].map(td => td.textContent)};
    });
    console.log(JSON.stringify({html, ...out, errors}));
    await page.close();
  }
  await browser.close();
})();
