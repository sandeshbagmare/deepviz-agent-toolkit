import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {readFileSync, readdirSync, realpathSync, writeFileSync} from 'node:fs';
import {join, relative, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const root = realpathSync(process.env.RENDERER_ROOT);
const output = process.env.RENDERER_OUTPUT;
const expected = 'd5dc94d8fbdd1395ffb0efed03c4c779ff43d46b';
const dist = realpathSync(join(root, 'packages/deepviz/dist'));
const entry = realpathSync(join(dist, 'index.js'));
assert.equal(execFileSync('git', ['rev-parse', 'HEAD'], {cwd: root, encoding: 'utf8'}).trim(), expected);
assert.equal(relative(root, entry), 'packages/deepviz/dist/index.js');
function hashes(directory) {
  const result = {};
  for (const item of readdirSync(directory, {withFileTypes: true})) {
    const path = join(directory, item.name);
    if (item.isDirectory()) Object.assign(result, hashes(path));
    else result[relative(dist, path)] = createHash('sha256').update(readFileSync(path)).digest('hex');
  }
  return result;
}
const before = hashes(dist);
const url = pathToFileURL(entry).href;
const actual = await import(url);
assert.equal(typeof actual.buildRendererSpec, 'function');
assert.equal(typeof actual.render, 'function');
assert.equal(typeof actual.renderStream, 'function');
const testChild = process.env.NODE_TEST_CONTEXT === 'child-v8' && resolve(process.argv[1]) === join(root, 'packages/deepviz/test/v1-ts-release-parity.test.mjs');
process.on('exit', () => {
  const after = hashes(dist);
  const verified = JSON.stringify(before) === JSON.stringify(after)
    && execFileSync('git', ['rev-parse', 'HEAD'], {cwd: root, encoding: 'utf8'}).trim() === expected;
  writeFileSync(join(output, `node-import-${process.pid}.json`), JSON.stringify({pid: process.pid, node: process.version, source_sha: expected, imported_url: url, test_child: testChild, argv: process.argv, hashes_before: before, hashes_after: after, verified}, null, 2) + '\n');
  if (!verified) process.exitCode = 1;
});
