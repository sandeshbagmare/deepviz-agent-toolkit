// R3 G2 probe: read-only observation of public render() HTML with the pinned G2 runtime served locally.
// Usage: node v1_r3_g2_probe.cjs PAGES_JSON NODE_TOOLS_DIR RESULT_JSON
// PAGES_JSON maps a case name to an HTML path. Records painted canvas text, G2 scene texts and marks,
// the view scales and coordinate, console/page errors and every network request.
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const {pathToFileURL} = require('node:url');

const [pagesFile, tools, resultFile] = process.argv.slice(2);
const load = createRequire(path.join(path.resolve(tools), 'package.json'));
const asset = path.join(tools, 'node_modules/@antv/g2/dist/g2.min.js');
const CDN = 'https://cdn.jsdelivr.net/npm/@antv/g2@5.4.8/dist/g2.min.js';

function observeScene() {
  const box = node => {
    const b = node.getBBox();
    return {x: b.x, y: b.y, width: b.width, height: b.height};
  };
  const visible = node => {
    for (let item = node; item; item = item.parentNode) {
      if (item.style && item.style.visibility === 'hidden') return false;
    }
    return true;
  };
  const classes = node => {
    const names = [];
    for (let item = node.parentNode; item && names.length < 8; item = item.parentNode) {
      if (item.className) names.push(String(item.className));
    }
    return names;
  };
  return window.deepvizReady.then(charts => charts.map((chart, index) => {
    const root = chart.getContext().canvas.document.documentElement;
    const canvas = document.querySelector('#chart-' + index + ' canvas');
    const coordinate = chart.getCoordinate();
    const scales = {};
    for (const [name, scale] of Object.entries(chart.getScale() || {})) {
      const options = scale.getOptions();
      scales[name] = {domain: options.domain, range: options.range};
    }
    return {
      width: canvas.width,
      height: canvas.height,
      center: coordinate && coordinate.getCenter ? coordinate.getCenter() : null,
      scales,
      texts: [...root.querySelectorAll('text')].map(node => ({
        text: String(node.getAttribute('text') ?? ''), box: box(node), fill: node.getAttribute('fill'),
        fillOpacity: node.getAttribute('fillOpacity'), opacity: node.getAttribute('opacity'),
        fontSize: node.getAttribute('fontSize'), visible: visible(node), classes: classes(node)})),
      legend: [...root.querySelectorAll('.g2-legend-item')].map(item => {
        const marker = item.querySelector('.g2-legend-marker');
        return {label: String(item.querySelector('text')?.getAttribute('text') ?? ''),
          marker: marker ? {fill: marker.getAttribute('fill'), stroke: marker.getAttribute('stroke')} : null};
      }),
      marks: [...root.querySelectorAll('.element')].map(node => ({
        node: node.nodeName, box: box(node), fill: node.getAttribute('fill'),
        fillOpacity: node.getAttribute('fillOpacity'), stroke: node.getAttribute('stroke'),
        lineWidth: node.getAttribute('lineWidth'), lineDash: node.getAttribute('lineDash'),
        opacity: node.getAttribute('opacity'),
        points: node.__data__ && node.__data__.points ? node.__data__.points : null,
        datum: node.__data__ && node.__data__.data && !Array.isArray(node.__data__.data)
          ? {x: node.__data__.data._x, y: node.__data__.data._y} : null,
        series: node.__data__ && node.__data__.data && !Array.isArray(node.__data__.data)
          ? node.__data__.data._color : null})),
    };
  }));
}

async function main() {
  const {chromium} = load('playwright');
  const pages = JSON.parse(fs.readFileSync(pagesFile, 'utf8'));
  const browser = await chromium.launch({headless: true});
  const results = {chromium: browser.version(), cases: {}};
  try {
    for (const [name, html] of Object.entries(pages)) {
      const context = await browser.newContext({viewport: {width: 1200, height: 900}, deviceScaleFactor: 1});
      const page = await context.newPage();
      const result = {errors: [], requests: [], failedRequests: []};
      page.on('console', message => { if (message.type() === 'error') result.errors.push('console: ' + message.text()); });
      page.on('pageerror', error => result.errors.push('page: ' + String(error)));
      page.on('request', request => { if (!request.url().startsWith('file:')) result.requests.push(request.url()); });
      page.on('requestfailed', request => {
        if (!request.url().startsWith('file:')) result.failedRequests.push(request.url());
      });
      await page.route(CDN, route => route.fulfill({path: asset, contentType: 'application/javascript'}));
      await page.addInitScript(() => {
        window.__painted = [];
        for (const type of [window.CanvasRenderingContext2D, window.OffscreenCanvasRenderingContext2D]) {
          if (!type) continue;
          for (const name of ['fillText', 'strokeText']) {
            const original = type.prototype[name];
            type.prototype[name] = function (...args) {
              window.__painted.push(String(args[0]));
              return Reflect.apply(original, this, args);
            };
          }
        }
      });
      try {
        await page.goto(pathToFileURL(path.resolve(html)).href, {waitUntil: 'load'});
        result.ready = await page.evaluate(() => Promise.race([
          window.deepvizReady.then(() => 'resolved', error => 'rejected: ' + error),
          new Promise(resolve => setTimeout(() => resolve('timeout'), 15000))]));
        if (result.ready === 'resolved') {
          result.charts = await page.evaluate(observeScene);
          result.painted = await page.evaluate(() => window.__painted);
        }
        result.screenshot = path.join(path.dirname(path.resolve(resultFile)), name + '.png');
        await page.locator('#chart-0').screenshot({path: result.screenshot});
      } catch (error) {
        result.harnessError = String(error && error.stack ? error.stack : error);
      }
      results.cases[name] = result;
      await context.close();
    }
  } finally {
    await browser.close();
  }
  const finite = (_key, value) => (typeof value === 'number' && !Number.isFinite(value) ? String(value) : value);
  fs.writeFileSync(resultFile, JSON.stringify(results, finite, 2));
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
