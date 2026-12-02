import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';

const [tools, output, ...htmlFiles] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const {chromium} = require(path.join(tools, 'node_modules/playwright'));
const echartsUrl = 'https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js';
const echarts = await fs.readFile(path.join(tools, 'node_modules/echarts/dist/echarts.min.js'));
const browser = await chromium.launch({headless: true});
const blocked = [], charts = [];

try {
  for (const html of htmlFiles) {
    const page = await browser.newPage({viewport: {width: 1000, height: 600}, deviceScaleFactor: 1});
    const errors = [];
    page.on('pageerror', error => errors.push(String(error)));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    await page.route('**/*', async route => {
      const url = route.request().url();
      if (url === pathToFileURL(html).href) await route.continue();
      else if (url === echartsUrl) await route.fulfill({body: echarts, contentType: 'application/javascript'});
      else { blocked.push(url); await route.abort('blockedbyclient'); }
    });
    await page.goto(pathToFileURL(html).href, {waitUntil: 'load', timeout: 45000});
    await page.evaluate(() => window.deepvizReady);
    await page.waitForFunction(() => document.querySelector('#chart-0 svg text')?.textContent.trim(),
      null, {timeout: 10000});
    const rendered = await page.evaluate(() => {
      const root = document.getElementById('chart-0');
      const chart = echarts.getInstanceByDom(root);
      const texts = [...root.querySelectorAll('svg text')].flatMap(node => {
        const text = node.textContent.trim(), style = getComputedStyle(node), box = node.getBoundingClientRect();
        if (!text || !node.getClientRects().length || style.display === 'none' || style.visibility !== 'visible'
          || Number(style.opacity) === 0 || box.width === 0 || box.height === 0) return [];
        return [{text, left: box.left, right: box.right, top: box.top, bottom: box.bottom}];
      });
      return {width: chart.getWidth(), texts};
    });
    charts.push({...rendered, errors});
    await page.close();
  }
  await fs.writeFile(output, JSON.stringify({echarts: echartsUrl, blocked, charts}, null, 2));
} finally {
  await browser.close();
}
