import assert from 'node:assert/strict';
import test from 'node:test';
import {validateSpec} from '../dist/index.js';

test('v1: data_path limits match the canonical schema (1,024 code points, 64 components)', () => {
  assert.equal(validateSpec({data_path: Array(64).fill('a').join('.')}).data_path.split('.').length, 64);
  assert.throws(() => validateSpec({data_path: Array(65).fill('a').join('.')}), /nested too deeply/);
  assert.throws(() => validateSpec({data_path: 'a..b'}), /non-empty/);
  assert.equal(validateSpec({data_path: 'é'.repeat(1024)}).data_path.length, 1024);
  assert.throws(() => validateSpec({data_path: 'a'.repeat(1025)}), /at most 1024/);
});
