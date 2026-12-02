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
    const rendered = await page.evaluate(() => {
      const root = document.getElementById('chart-0');
      const chart = echarts.getInstanceByDom(root);
      const texts = chart.getZr().storage.getDisplayList().flatMap(element => {
        const text = element.style?.text;
        if (element.type !== 'text' || typeof text !== 'string' || !text.trim()
          || element.ignore || element.invisible || element.style.opacity === 0) return [];
        const box = element.getBoundingRect();
        const transform = element.getComputedTransform() || [1, 0, 0, 1, 0, 0];
        const corners = [[box.x, box.y], [box.x + box.width, box.y],
          [box.x, box.y + box.height], [box.x + box.width, box.y + box.height]]
          .map(([x, y]) => ({
            x: transform[0] * x + transform[2] * y + transform[4],
            y: transform[1] * x + transform[3] * y + transform[5],
          }));
        return [{text, left: Math.min(...corners.map(point => point.x)),
          right: Math.max(...corners.map(point => point.x)), top: Math.min(...corners.map(point => point.y)),
          bottom: Math.max(...corners.map(point => point.y))}];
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
