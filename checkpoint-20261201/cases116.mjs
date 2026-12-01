// Extend the existing TS-1 fixture, not its renderer/capture implementation.
import {cases as originals} from '../TS/harness/cases-ts1.mjs';
const template = originals[0];
export const cases = ['echarts','plotly','svg','vega','antv'].flatMap(engine =>
  ['light','dark'].map(theme => ({...template, id:`inherit-${engine}-${theme}`, engine,
    spec:{...template.spec,theme}, viewports:[{width:1280,height:800},{width:1920,height:1080}]})));
