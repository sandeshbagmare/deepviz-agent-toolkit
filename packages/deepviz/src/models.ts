/** JSON-compatible contract shared with Python deepviz.models.ChartSpec. */
export const chartKinds = ['bar','line','scatter','area','pie','heatmap','histogram','box','violin','bubble','radar','treemap','sunburst','funnel','gauge','geo','table','stat','dashboard'] as const;
export type ChartKind = typeof chartKinds[number];
export type Engine = 'matplotlib' | 'plotly' | 'vega' | 'echarts' | 'antv';
export type BrowserEngine = Exclude<Engine, 'matplotlib'> | 'svg';
export type DataFormat = 'auto' | 'json' | 'jsonl' | 'csv' | 'tsv' | 'parquet' | 'arrow';
export type Aggregation = 'auto' | 'none' | 'sample' | 'sum' | 'mean' | 'count' | 'min' | 'max';
export type NumberFormat = 'auto' | 'integer' | 'decimal' | 'percent' | 'compact';
export interface ChartSpec {
  version: 1;
  kind: ChartKind;
  title: string;
  description: string;
  x: string | null;
  y: string | null;
  color: string | null;
  size: string | null;
  data_path: string | null;
  format: DataFormat;
  aggregation: Aggregation;
  max_points: number;
  width: number;
  height: number;
  theme: 'light' | 'dark';
  charts: ChartSpec[];
  columns: number;
  /** Dashboard child width in twelfths of a row; children without span take 12 / columns. */
  span: number | null;
  /** null derives the title from the field and aggregation; an empty string hides it. */
  x_title: string | null;
  y_title: string | null;
  unit: string | null;
  number_format: NumberFormat;
  /** Gauge range [min, max]. */
  y_domain: [number, number] | null;
}
export type ChartSpecInput = Partial<Omit<ChartSpec, 'charts'>> & {charts?: ChartSpecInput[]};
export type Scalar = string | number | boolean | null;
export type DataRecord = Record<string, Scalar>;
export interface NormalizedData {
  records: DataRecord[];
  input_count: number;
  warnings: string[];
  strategy: string;
}
export interface Artifact {
  paths: string[];
  mime_type: string;
  engine: string;
  input_count: number;
  output_count: number;
  strategy: string;
  warnings: string[];
}

export class ValidationError extends Error {
  constructor(message: string) { super(message); this.name = 'ValidationError'; }
}
export function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}
export function safeKey(key: string): void {
  if (key.split('.').some(part => ['__proto__','prototype','constructor'].includes(part))) {
    throw new ValidationError(`Unsafe field or path: ${key}`);
  }
}
const defaults: Omit<ChartSpec, 'charts'> = {
  version: 1, kind: 'bar', title: 'Visualization', description: '',
  x: null, y: null, color: null, size: null, data_path: null,
  format: 'auto', aggregation: 'auto', max_points: 2000,
  width: 900, height: 520, theme: 'light', columns: 2,
  span: null, x_title: null, y_title: null, unit: null, number_format: 'auto', y_domain: null,
};
/** Strict JSON-schema validation: no coercion, expressions, URLs, or extra keys. */
export function validateSpec(input: unknown = {}): ChartSpec {
  return parseSpec(input, 0);
}
function parseSpec(input: unknown, depth: number): ChartSpec {
  if (!isObject(input)) throw new ValidationError('ChartSpec must be an object');
  if (depth > 1) throw new ValidationError('Nested dashboards are not supported');
  for (const key of Object.keys(input)) {
    if (!Object.hasOwn(defaults,key) && key !== 'charts') throw new ValidationError(`Unknown ChartSpec property: ${key}`);
  }
  const spec = {...defaults, ...input, charts: []} as ChartSpec;
  if (spec.version !== 1) throw new ValidationError('version must be 1');
  for (const [key, values] of [
    ['kind', chartKinds], ['format',['auto','json','jsonl','csv','tsv','parquet','arrow']],
    ['aggregation',['auto','none','sample','sum','mean','count','min','max']], ['theme',['light','dark']],
    ['number_format',['auto','integer','decimal','percent','compact']],
  ] as const) {
    if (!(values as readonly unknown[]).includes(spec[key])) throw new ValidationError(`Invalid ${key}`);
  }
  for (const [key, max] of [['title',500],['description',2000]] as const) {
    if (typeof spec[key] !== 'string' || [...spec[key]].length > max) throw new ValidationError(`${key} must be a string of at most ${max} characters`);
  }
  for (const key of ['x','y','color','size','data_path'] as const) {
    if (spec[key] !== null && typeof spec[key] !== 'string') throw new ValidationError(`${key} must be a string or null`);
  }
  for (const [key, max] of [['x_title',200],['y_title',200],['unit',32]] as const) {
    const value = spec[key];
    if (value !== null && (typeof value !== 'string' || [...value].length > max)) throw new ValidationError(`${key} must be null or a string of at most ${max} characters`);
  }
  if (spec.data_path !== null) {
    // Mirrors the Python ChartSpec: <=1,024 code points, 1..64 non-empty dot-separated components.
    if ([...spec.data_path].length > 1024) throw new ValidationError('data_path must be at most 1024 characters');
    const parts = spec.data_path.split('.');
    if (parts.length > 64) throw new ValidationError('data_path is nested too deeply');
    if (parts.some(part => !part)) throw new ValidationError('data_path must contain non-empty dot-separated components');
  }
  for (const [key, min, max] of [['max_points',10,100000],['width',240,4096],['height',200,4096],['columns',1,6]] as const) {
    if (!Number.isInteger(spec[key]) || spec[key] < min || spec[key] > max) throw new ValidationError(`${key} must be an integer in ${min}..${max}`);
  }
  if (spec.span !== null && (!Number.isInteger(spec.span) || spec.span < 1 || spec.span > 12)) throw new ValidationError('span must be null or an integer in 1..12');
  const domain: unknown = spec.y_domain;
  if (domain !== null && !(Array.isArray(domain) && domain.length === 2
    && domain.every(value => typeof value === 'number' && Number.isFinite(value)) && domain[0] < domain[1])) {
    throw new ValidationError('y_domain must be two finite numbers [min, max] with min < max');
  }
  if (spec.y_domain !== null) spec.y_domain = [spec.y_domain[0], spec.y_domain[1]];
  const charts = Object.hasOwn(input,'charts') ? input.charts : [];
  if (!Array.isArray(charts) || charts.length > 24) throw new ValidationError('charts must be an array of at most 24 charts');
  if (spec.kind === 'dashboard' && !charts.length) throw new ValidationError('A dashboard requires at least one chart');
  if (spec.kind !== 'dashboard' && charts.length) throw new ValidationError('Only dashboards can contain charts');
  if (depth && spec.kind === 'dashboard') throw new ValidationError('Nested dashboards are not supported');
  spec.charts = charts.map(chart => parseSpec(chart, depth + 1));
  if (spec.kind === 'dashboard' && spec.span !== null) throw new ValidationError('span applies to dashboard children, not to the dashboard itself');
  if (spec.charts.some(chart => chart.span !== null) && 12 % spec.columns) throw new ValidationError('Dashboard child span requires columns of 1, 2, 3, 4 or 6');
  if (spec.y_domain !== null && spec.kind !== 'gauge') throw new ValidationError('y_domain applies to gauge charts only');
  if (spec.kind === 'stat' && spec.color !== null) throw new ValidationError('stat charts do not support color');
  return spec;
}
