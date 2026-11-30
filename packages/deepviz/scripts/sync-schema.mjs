// Copies the canonical Python-generated schema (repo-root schemas/chart-spec.schema.json)
// into src/ before compilation so the npm package never drifts from main's contract.
import {copyFile, access} from 'node:fs/promises';
const canonical = new URL('../../../schemas/chart-spec.schema.json', import.meta.url);
const target = new URL('../src/chart-spec.schema.json', import.meta.url);
try {
  await access(canonical);
} catch {
  console.warn('sync-schema: canonical schema not found; keeping src/chart-spec.schema.json');
  process.exit(0);
}
await copyFile(canonical, target);
