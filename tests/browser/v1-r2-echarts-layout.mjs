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
const screenshots = [];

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
      const svg = root.querySelector('svg');
      const visibleBox = node => {
        const ownStyle = getComputedStyle(node);
        const visiblePaint = (paint, alpha) => paint !== 'none' && paint !== 'transparent'
          && Number(alpha) > 0 && !/rgba\([^)]*,\s*0(?:\.0+)?\s*\)$/.test(paint);
        if (!visiblePaint(ownStyle.fill, ownStyle.fillOpacity)
          && !visiblePaint(ownStyle.stroke, ownStyle.strokeOpacity)) return null;
        let opacity = 1;
        for (let ancestor = node; ancestor; ancestor = ancestor.parentElement) {
          const style = getComputedStyle(ancestor);
          opacity *= Number(style.opacity);
          if (style.display === 'none' || style.visibility !== 'visible' || opacity <= 0) return null;
        }
        const box = node.getBoundingClientRect();
        let bounds = {left: box.left, right: box.right, top: box.top, bottom: box.bottom};
        for (let ancestor = node.parentElement; ancestor; ancestor = ancestor.parentElement) {
          const style = getComputedStyle(ancestor);
          const svgViewport = ancestor.namespaceURI === 'http://www.w3.org/2000/svg'
            && ancestor.localName === 'svg' && ancestor !== svg;
          if (!svgViewport && !['hidden', 'clip', 'scroll', 'auto'].includes(style.overflow)) continue;
          const clip = ancestor.getBoundingClientRect();
          bounds = {left: Math.max(bounds.left, clip.left), right: Math.min(bounds.right, clip.right),
            top: Math.max(bounds.top, clip.top), bottom: Math.min(bounds.bottom, clip.bottom)};
          if (bounds.right <= bounds.left || bounds.bottom <= bounds.top) return null;
        }
        return bounds;
      };

      const group = document.createElementNS(svg.namespaceURI, 'g');
      group.setAttribute('opacity', '0');
      const groupText = document.createElementNS(svg.namespaceURI, 'text');
      groupText.textContent = '__r2_probe_group_opacity__';
      group.append(groupText);
      svg.append(group);
      const transparentText = document.createElementNS(svg.namespaceURI, 'text');
      transparentText.setAttribute('fill', 'transparent');
      transparentText.textContent = '__r2_probe_transparent_fill__';
      svg.append(transparentText);
      const clipHost = document.createElement('div');
      Object.assign(clipHost.style, {position: 'absolute', left: '0', top: '0', width: '10px',
        height: '10px', overflow: 'hidden'});
      const clippedSvg = document.createElementNS(svg.namespaceURI, 'svg');
      clippedSvg.setAttribute('width', '100'); clippedSvg.setAttribute('height', '30');
      const clippedText = document.createElementNS(svg.namespaceURI, 'text');
      clippedText.setAttribute('x', '50'); clippedText.setAttribute('y', '20');
      clippedText.textContent = '__r2_probe_clipped__';
      clippedSvg.append(clippedText); clipHost.append(clippedSvg); root.append(clipHost);
      const visibilityProbe = {
        group_opacity: visibleBox(groupText) !== null,
        transparent_fill: visibleBox(transparentText) !== null,
        clipped: visibleBox(clippedText) !== null,
      };
      group.remove(); transparentText.remove(); clipHost.remove();

      const texts = [...svg.querySelectorAll('text')].flatMap(node => {
        const text = node.textContent.trim(), bounds = visibleBox(node);
        return text && bounds ? [{text, ...bounds}] : [];
      });
      return {width: chart.getWidth(), texts, visibility_probe: visibilityProbe,
        page_title: document.querySelector('h1').textContent};
    });
    charts.push({...rendered, errors});
    const screenshot = `${output}.${charts.length - 1}.png`;
    await page.screenshot({path: screenshot, fullPage: true});
    screenshots.push(screenshot);
    await page.close();
  }
  await fs.writeFile(output, JSON.stringify({echarts: echartsUrl, blocked, charts, screenshots}, null, 2));
} finally {
  await browser.close();
}
