// Regression tests for v1.0.0 TypeScript bug issues #32, #34, #35, #36 and #37.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import vm from 'node:vm';
import {chromium} from 'playwright';
import {normalize, render} from '../dist/index.js';

test('#37 native SVG finite signed range -1e308/+1e308 keeps finite, opposite, equal bar geometry', () => {
  const artifact = render([{x: 'neg', y: -1e308}, {x: 'pos', y: 1e308}],
    {kind: 'bar', x: 'x', y: 'y', aggregation: 'none'}, 'svg');
  const svg = artifact.renderer_spec.spec.svg;
  assert.ok(!/NaN|Infinity/.test(svg), 'no NaN/Infinity in SVG');
  const marks = [...svg.matchAll(/<rect class="mark" x="([^"]+)" y="([^"]+)" width="([^"]+)" height="([^"]+)"/g)]
    .map(m => m.slice(1).map(Number));
  assert.equal(marks.length, 2);
  const [[, negY, , negH], [, posY, , posH]] = marks;
  assert.ok(negH > 0 && posH > 0, 'both bars have positive height');
  assert.ok(Math.abs(negH - posH) < 1e-6, 'equal magnitudes give equal heights');
  assert.ok(Math.abs(negY - (posY + posH)) < 1e-6, 'bars share a common zero baseline');
});

test('#34 GraphQL error-only pages reject through array and encoded-JSON carriers', () => {
  const failures = [{data: null, errors: [{message: 'boom'}]}, {errors: [{message: 'boom'}]}, {data: {}, errors: [{message: 'boom'}]}];
  for (const failure of failures) {
    const pages = [{data: {users: [{name: 'a', v: 1}]}}, failure];
    assert.throws(() => normalize(pages, {kind: 'table'}), /GraphQL/, JSON.stringify(failure));
    assert.throws(() => normalize(JSON.stringify(pages), {kind: 'table'}), /GraphQL/, `json ${JSON.stringify(failure)}`);
  }
});

test('#35 synchronous renderer init failure (missing library) still reports readiness and error', async () => {
  for (const engine of ['echarts', 'antv', 'plotly', 'vega']) {
    const artifact = render([{x: 'a', y: 1}], {kind: 'bar', x: 'x', y: 'y'}, engine);
    const scripts = [...artifact.html.matchAll(/<script nonce="[^"]+">([\s\S]*?)<\/script>/g)].map(m => m[1]);
    const bootstrap = scripts.find(source => source.includes('deepvizReady'));
    assert.ok(bootstrap, engine);
    const element = {textContent: ''};
    const context = {document: {getElementById: () => element}};
    context.globalThis = context;
    await vm.runInNewContext(bootstrap, context); // engine library global intentionally absent
    await new Promise(resolve => setTimeout(resolve, 0));
    assert.equal(context.deepvizReady, true, engine);
    assert.equal(context.deepvizErrors.length, 1, engine);
    assert.match(context.deepvizErrors[0], /ReferenceError/, engine);
    assert.match(element.textContent, /^Chart failed: /, engine);
  }
});

test('#36 Plotly text uses only entities Plotly decodes, so labels/legend stay literal', () => {
  const label = `<a href="https://e.x">L</a> 'q' & "d"`;
  const artifact = render([{x: label, y: 1, c: label}], {kind: 'bar', x: 'x', y: 'y', color: 'c'}, 'plotly');
  const trace = artifact.renderer_spec.spec.data[0];
  for (const value of [trace.x[0], trace.name]) {
    assert.ok(!/[<>"]/.test(value), value);
    assert.ok(!/&quot;/.test(value), 'Plotly does not decode &quot;');
    // Plotly's convertEntities decodes amp/lt/gt and numeric references only.
    const decoded = value.replace(/&(#\d+|lt|gt|amp);/g, (_, e) => ({lt: '<', gt: '>', amp: '&'})[e] ?? String.fromCodePoint(Number(e.slice(1))));
    assert.equal(decoded, label);
  }
});

test('#32 native SVG eight category labels at 240px do not overlap', async () => {
  const rows = ['Northwest', 'Northeast', 'Southwest', 'Southeast', 'Central', 'Mountain', 'Pacific', 'Atlantic']
    .map((category, i) => ({category, value: i + 1}));
  const artifact = render(rows, {kind: 'bar', x: 'category', y: 'value', aggregation: 'none', width: 240, height: 200}, 'svg');
  const browser = await chromium.launch({headless: true});
  try {
    const page = await browser.newPage({viewport: {width: 800, height: 700}});
    const errors = [];
    page.on('pageerror', error => errors.push(String(error)));
    await page.setContent(artifact.html, {waitUntil: 'load'});
    const boxes = await page.$$eval('text.category-tick', nodes => nodes.map(node => {
      const r = node.getBoundingClientRect(); return {x: r.left, y: r.top, r: r.right, b: r.bottom};
    }));
    assert.equal(boxes.length > 0, true);
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      const overlap = a.x < b.r - 0.5 && b.x < a.r - 0.5 && a.y < b.b - 0.5 && b.y < a.b - 0.5;
      assert.ok(!overlap, `labels ${i} and ${j} overlap`);
    }
    assert.equal(await page.$$eval('rect.mark', nodes => nodes.length), 8);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
});
