import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';
import {ValidationError, buildRendererSpec, chartKinds, validateSpec} from '../dist/index.js';

const fixture = JSON.parse(await readFile(new URL('../../../tests/fixtures/v1-core-contract.json', import.meta.url), 'utf8'));
const NEW_DEFAULTS = {span: null, x_title: null, y_title: null, unit: null, number_format: 'auto', y_domain: null};

for (const {name, spec} of fixture.valid) {
  test(`v1 contract accepts ${name}`, () => {
    const parsed = validateSpec(spec);
    for (const [key, value] of Object.entries(NEW_DEFAULTS)) assert.deepEqual(parsed[key], spec[key] ?? value);
  });
}

for (const {name, spec} of fixture.invalid) {
  test(`v1 contract rejects ${name}`, () => {
    assert.throws(() => validateSpec(spec), ValidationError);
  });
}

test('v1 contract text limits count code points', () => {
  for (const [key, limit] of [['x_title', 200], ['y_title', 200], ['unit', 32]]) {
    assert.equal(validateSpec({[key]: 'é'.repeat(limit)})[key], 'é'.repeat(limit));
    assert.throws(() => validateSpec({[key]: 'a'.repeat(limit + 1)}), ValidationError);
  }
});

test('v1 contract y_domain rejects non-finite bounds', () => {
  for (const bound of [Infinity, -Infinity, NaN]) {
    assert.throws(() => validateSpec({kind: 'gauge', y_domain: [0, bound]}), ValidationError);
    assert.throws(() => validateSpec({kind: 'gauge', y_domain: [bound, 0]}), ValidationError);
  }
});

test('v1 contract lists stat before dashboard', () => {
  assert.deepEqual(chartKinds.slice(-3), ['table', 'stat', 'dashboard']);
});

test('v1 contract: TS renderers reject stat with ValidationError (D-009)', () => {
  const rows = [{revenue: 1}, {revenue: 2}];
  for (const engine of ['vega', 'echarts', 'antv', 'plotly', 'svg']) {
    assert.throws(() => buildRendererSpec(rows, {kind: 'stat', y: 'revenue'}, engine), ValidationError, engine);
  }
});
