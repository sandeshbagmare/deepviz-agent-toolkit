import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createServer} from 'node:http';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';

const root = process.cwd();
const output = process.env.Q1_OUTPUT;
assert.ok(output, 'Q1_OUTPUT is required');
const require = createRequire(path.join(root, 'package.json'));
const {chromium} = require('playwright');
const source = await import(pathToFileURL(path.join(root, 'packages/deepviz/dist/index.js')).href);
const assets = {
  vega: 'vega/build/vega.min.js',
  vegaLite: 'vega-lite/build/vega-lite.min.js',
  vegaEmbed: 'vega-embed/build/vega-embed.min.js',
};
const bytes = Object.fromEntries(await Promise.all(Object.entries(assets).map(async ([name, file]) => {
  const body = await readFile(path.join(root, 'node_modules', file));
  const packageName = name === 'vegaLite' ? 'vega-lite' : name === 'vegaEmbed' ? 'vega-embed' : name;
  let directory = path.dirname(require.resolve(packageName));
  let metadata;
  while (true) {
    try {
      metadata = JSON.parse(await readFile(path.join(directory, 'package.json'), 'utf8'));
      if (metadata.name === packageName) break;
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
    const parent = path.dirname(directory);
    assert.notEqual(parent, directory, `Cannot find package metadata for ${packageName}`);
    directory = parent;
  }
  return [name, {body, version: metadata.version, sha256: createHash('sha256').update(body).digest('hex')}];
})));

let html = '';
const server = createServer(async (request, response) => {
  if (request.url === '/') {
    response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
    response.end(html);
    return;
  }
  const name = Object.keys(assets).find(key => request.url === `/assets/${key}`);
  if (name) {
    response.writeHead(200, {'content-type': 'text/javascript'});
    response.end(bytes[name].body);
    return;
  }
  if (request.url === '/favicon.ico') {
    response.writeHead(204).end();
    return;
  }
  response.writeHead(404).end();
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = `http://127.0.0.1:${server.address().port}`;
const localAssets = Object.fromEntries(Object.keys(assets).map(name => [name, `${base}/assets/${name}`]));
const browser = await chromium.launch({headless: true});
const cases = [];
const datasets = [
  {
    id: 'single-density',
    title: 'Latency distribution without x',
    rows: Array.from({length: 150}, (_, i) => ({latency_ms: 40 + (i * 37) % 101})),
    grouped: false,
  },
  {
    id: 'inferred-category',
    title: 'Latency distribution by inferred service',
    rows: ['api', 'auth', 'search'].flatMap((service, index) =>
      Array.from({length: 12}, (_, i) => ({latency_ms: 50 + 40 * index + i * 3, service}))),
    grouped: true,
  },
];
try {
  for (const dataset of datasets) for (const theme of ['light', 'dark']) for (const width of [900, 240]) {
    const data = dataset.rows;
    const artifact = source.render(data, {
      kind: 'violin', y: 'latency_ms', aggregation: 'none', width, height: 520, theme,
      title: dataset.title,
    }, 'vega', {assets: localAssets});
    const native = artifact.renderer_spec.spec;
    if (dataset.grouped) {
      assert.deepEqual(native.transform?.[0]?.groupby, ['service'], 'no-x violin should infer the nonnumeric category');
      assert.equal(native.encoding.column?.field, 'service', 'inferred categories should render as facets');
      assert.equal(native.width, width === 900 ? 260 : 40);
    } else {
      assert.equal(native.transform?.[0]?.groupby, undefined, 'no-x violin must not group by its measure');
      assert.equal(native.encoding.column, undefined, 'no-x violin must not facet by its measure');
      if (width === 900) assert.equal(native.width, 780);
      else assert.ok(native.width > 0 && native.width < 780);
    }

    html = artifact.html;
    const page = await browser.newPage({viewport: {width: width + 40, height: 900}, deviceScaleFactor: 1});
    const consoleErrors = [], pageErrors = [], failedRequests = [];
    page.on('console', message => { if (message.type() === 'error') consoleErrors.push(message.text()); });
    page.on('pageerror', error => pageErrors.push(String(error)));
    await page.route('**/*', route => route.request().url().startsWith(base)
      ? route.continue() : (failedRequests.push(route.request().url()), route.abort()));
    await page.goto(base);
    await page.waitForFunction(() => globalThis.deepvizReady === true);
    await page.locator('#chart-0 svg').waitFor();
    await page.evaluate(() => document.fonts.ready.then(() => new Promise(resolve =>
      requestAnimationFrame(() => requestAnimationFrame(resolve)))));
    const renderState = await page.evaluate(() => ({
      ready: globalThis.deepvizReady,
      deepvizErrors: globalThis.deepvizErrors,
      svgCount: document.querySelectorAll('#chart-0 svg').length,
      chartWidth: document.querySelector('#chart-0 svg')?.getBoundingClientRect().width,
      overflowX: document.documentElement.scrollWidth - innerWidth,
    }));
    assert.equal(renderState.ready, true);
    assert.deepEqual(renderState.deepvizErrors, []);
    assert.ok(renderState.svgCount > 0);
    assert.deepEqual(consoleErrors, []);
    assert.deepEqual(pageErrors, []);
    assert.deepEqual(failedRequests, []);
    await mkdir(path.join(output, 'shots'), {recursive: true});
    const id = `typescript-vega-violin-no-x-${dataset.id}-${theme}-${width}`;
    const screenshot = path.join(output, 'shots', `${id}.png`);
    await page.screenshot({path: screenshot, fullPage: true, animations: 'disabled'});
    cases.push({id, theme, chartWidth: width, viewport: [width + 40, 900], nativeWidth: native.width,
      nativeGrouped: dataset.grouped, nativeFaceted: dataset.grouped, rows: data.length, browser: browser.version(), renderState,
      consoleErrors, pageErrors, failedRequests, screenshot: `shots/${id}.png`,
      screenshotSha256: createHash('sha256').update(await readFile(screenshot)).digest('hex')});
    await page.close();
    console.log(`${id}: readiness=${renderState.ready}, svg=${renderState.svgCount}, browser errors=0`);
  }
  const sourceSha = (await import('node:child_process')).execFileSync('git', ['rev-parse', 'HEAD'], {encoding: 'utf8'}).trim();
  assert.equal(sourceSha, '8e8bd844f31e55c0b4c78965e1160635b542761d');
  await writeFile(path.join(output, 'captures.json'), JSON.stringify({sourceSha, node: process.version,
    playwright: require('playwright/package.json').version, runtimes: Object.fromEntries(
      Object.entries(bytes).map(([name, item]) => [name, {version: item.version, sha256: item.sha256}])), cases}, null, 2) + '\n');
} finally {
  await browser.close();
  await new Promise(resolve => server.close(resolve));
}
