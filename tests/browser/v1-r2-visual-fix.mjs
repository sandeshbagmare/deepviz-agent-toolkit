import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';

const [tools, request, output] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const {chromium} = require(path.join(tools, 'node_modules/playwright'));
const runtime = await fs.readFile(path.join(tools, 'node_modules/echarts/dist/echarts.min.js'));
const cases = JSON.parse(await fs.readFile(request, 'utf8'));
const browser = await chromium.launch({headless: true});
const results = [];
try {
  for (const item of cases) {
    const page = await browser.newPage({viewport: {width: item.width + 40, height: 900}});
    const errors = [], unexpected = [];
    page.on('pageerror', error => errors.push(String(error)));
    page.on('console', message => {if (message.type() === 'error') errors.push(message.text());});
    page.on('requestfailed', request => errors.push(`${request.url()}: ${request.failure()?.errorText}`));
    await page.route('**/*', async route => {
      const url = route.request().url();
      if (url === pathToFileURL(item.html).href) await route.continue();
      else if (url === 'https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js') {
        await route.fulfill({body: runtime, contentType: 'application/javascript'});
      } else {unexpected.push(url); await route.abort();}
    });
    await page.goto(pathToFileURL(item.html).href, {waitUntil: 'load'});
    await page.evaluate(() => window.deepvizReady);
    const observed = await page.evaluate(({engine, theme}) => {
      const root = document.getElementById('chart-0');
      const bounds = root.getBoundingClientRect();
      const overlap = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5
        && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5;
      const painted = node => {
        for (let parent = node; parent; parent = parent.parentElement) {
          const css = getComputedStyle(parent);
          if (css.display === 'none' || css.visibility !== 'visible' || Number(css.opacity) === 0) return false;
        }
        const css = getComputedStyle(node);
        return css.fill !== 'none' && css.fill !== 'transparent' && Number(css.fillOpacity) > 0
          && !/rgba\([^)]*,\s*0(?:\.0+)?\s*\)$/.test(css.fill);
      };
      const luminance = rgb => rgb.map(value => value / 255).map(value => value <= 0.04045
        ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
        .reduce((total, value, i) => total + value * [0.2126, 0.7152, 0.0722][i], 0);
      const background = luminance(theme === 'dark' ? [23, 27, 38] : [255, 255, 255]);
      const texts = [...root.querySelectorAll('svg text')].filter(painted).flatMap(node => {
        const box = node.getBoundingClientRect();
        if (!node.textContent.trim() || !box.width || !box.height) return [];
        const css = getComputedStyle(node);
        const rgb = css.fill.match(/[\d.]+/g).slice(0, 3).map(Number);
        const light = luminance(rgb);
        return [{text: node.textContent.trim(), left: box.left, right: box.right,
          top: box.top, bottom: box.bottom, size: parseFloat(css.fontSize),
          contrast: (Math.max(light, background) + 0.05) / (Math.min(light, background) + 0.05),
          clipped: box.left < bounds.left - 0.5 || box.right > bounds.right + 0.5
            || box.top < bounds.top - 0.5 || box.bottom > bounds.bottom + 0.5}];
      });
      const svg = root.querySelector('svg');
      const probe = document.createElementNS(svg.namespaceURI, 'text');
      probe.textContent = 'observer control';
      probe.setAttribute('x', '20'); probe.setAttribute('y', '30'); svg.append(probe);
      const first = probe.getBoundingClientRect();
      const second = probe.cloneNode(true); svg.append(second);
      const controls = {overlap: overlap(first, second.getBoundingClientRect())};
      second.setAttribute('y', '80');
      controls.separate = overlap(first, second.getBoundingClientRect());
      second.setAttribute('fill', 'transparent'); controls.transparent = painted(second);
      probe.remove(); second.remove();
      return {texts, observer_controls: controls, page_titles: [...document.querySelectorAll('h1')]
        .map(node => node.textContent.trim()), plot_width: engine === 'plotly' ? root._fullLayout._size.w : null,
        native_geometry: engine === 'plotly' ? {size: root._fullLayout._size, margin: root._fullLayout.margin,
          reserved: root._fullLayout._reservedMargin} : {width: bounds.width, height: bounds.height}};
    }, item);
    results.push({...observed, errors, unexpected});
    await page.close();
  }
  await fs.writeFile(output, JSON.stringify(results, null, 2));
  if (process.env.GITHUB_ACTIONS === 'true') {
    const evidence = path.join(process.env.GITHUB_WORKSPACE, 'artifacts', 'r2-native-layout');
    await fs.mkdir(evidence, {recursive: true});
    await fs.writeFile(path.join(evidence, `${cases[0].engine}-${cases[0].kind}.json`),
      JSON.stringify({cases, results}, null, 2));
  }
} finally {
  await browser.close();
}
