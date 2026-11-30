// Load unmodified Python ECharts HTML artifacts with the pinned ECharts 6.1.0 bytes fulfilled
// locally at the exact CDN URL (NOT a CDN-health check); report readiness, errors and drawn SVG.
// Usage: node tests/browser/echarts-runtime.cjs <tools dir with node_modules> <result.json> <html>...
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const {pathToFileURL} = require('node:url');
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');
const URL = 'https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js';
const SHA256 = 'b66b25aeb4df84e33199dc21694014d336d222cbd9deb0e5a7c14bd6aa0d0fd0';
const [tools, resultFile, ...pages] = process.argv.slice(2);
const load = createRequire(path.join(path.resolve(tools), 'package.json'));
const asset = path.join(tools, 'node_modules/echarts/dist/echarts.min.js');
const sha = value => createHash('sha256').update(value).digest('hex');
assert.equal(sha(fs.readFileSync(asset)), SHA256, 'local echarts.min.js is not the reviewed 6.1.0 build');
async function main() {
  const {chromium} = load('playwright');
  const browser = await chromium.launch({headless: true});
  const results = [];
  try {
    for (const html of pages) {
      const page = await browser.newPage({viewport: {width: 1200, height: 900}, deviceScaleFactor: 1});
      const result = {html, errors: [], unexpected: []};
      page.on('console', message => {if (message.type() === 'error') result.errors.push('console: ' + message.text());});
      page.on('pageerror', error => result.errors.push('page: ' + String(error)));
      await page.route('**/*', async route => {
        const url = route.request().url();
        if (url === URL) return route.fulfill({path: asset, contentType: 'application/javascript'});
        if (url.startsWith('file:')) return route.continue();
        result.unexpected.push(url);
        return route.abort();
      });
      await page.goto(pathToFileURL(path.resolve(html)).href, {waitUntil: 'load'});
      result.ready = await page.evaluate(async () => Promise.race([
        window.deepvizReady.then(() => 'resolved', error => 'rejected: ' + error),
        new Promise(resolve => setTimeout(() => resolve('timeout'), 15000))]));
      result.charts = await page.evaluate(() => [...document.querySelectorAll('[id^="chart-"][role="img"]')].map(el => {
        const svg = el.querySelector('svg');
        return {graphics: svg ? svg.querySelectorAll('path,rect,circle,polygon,polyline,line').length : 0,
          text: svg ? [...svg.querySelectorAll('text')].map(node => node.textContent) : []};
      }));
      results.push(result);
      await page.close();
    }
  } finally {
    await browser.close();
  }
  fs.writeFileSync(resultFile, JSON.stringify({runtime: URL, sha256: SHA256, results}, null, 2));
  console.log(JSON.stringify(results.map(r => ({ready: r.ready, errors: r.errors.length, charts: r.charts?.length}))));
}
main().catch(error => {console.error(error); process.exitCode = 1;});
