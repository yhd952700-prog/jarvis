// Face 6: Apache ECharts 6.1.0 whole official package, official SSR
// usage (echarts.init(null, null, {renderer:'svg', ssr:true}) +
// setOption + renderToSVGString + dispose). No self-built chart
// renderer, no CDN. Reads one JSON object on stdin:
// {title, chart_type: bar|line|pie, labels, values}; writes the
// rendered SVG to stdout. Module resolution: frontend/node_modules
// first (npm ci), then JARVIS_ECHARTS_HOME (a node_modules dir, CI
// POC installs the pinned package there).
import { createRequire } from 'node:module';
import { join } from 'node:path';

const require = createRequire(import.meta.url);
let echarts;
try {
  echarts = require('echarts');
} catch {
  const home = process.env.JARVIS_ECHARTS_HOME;
  if (!home) {
    console.error('echarts package not installed');
    process.exit(3);
  }
  echarts = require(join(home, 'echarts'));
}

let input = '';
process.stdin.setEncoding('utf8');
for await (const chunk of process.stdin) input += chunk;
const { title, chart_type, labels, values } = JSON.parse(input);

const option = chart_type === 'pie'
  ? {
      title: { text: title },
      series: [{
        type: 'pie',
        data: labels.map((name, i) => ({ name, value: values[i] })),
      }],
    }
  : {
      title: { text: title },
      xAxis: { type: 'category', data: labels },
      yAxis: { type: 'value' },
      series: [{ type: chart_type, data: values }],
    };

const chart = echarts.init(null, null, {
  renderer: 'svg', ssr: true, width: 800, height: 500,
});
try {
  chart.setOption(option);
  process.stdout.write(chart.renderToSVGString());
} finally {
  chart.dispose();
}
