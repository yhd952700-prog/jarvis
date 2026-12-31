// k6 load smoke for the gateway health/ready surface.
// Prepared for GitHub Actions (k6-load.yml); NOT_VERIFIED until an
// Actions run executes it against a real gateway -- local VM has no
// Docker/k6 and must not install either.
// Thresholds are the pass gate: any breach fails the k6 exit code.
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: {
    health_smoke: {
      executor: 'constant-vus',
      vus: 20,
      duration: '30s',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
    checks: ['rate>0.99'],
  },
};

const BASE = __ENV.JARVIS_BASE_URL || 'http://127.0.0.1:18080';

export default function () {
  const health = http.get(`${BASE}/v1/health`);
  check(health, { 'health 200': (r) => r.status === 200 });
  const ready = http.get(`${BASE}/v1/ready`);
  check(ready, { 'ready 200': (r) => r.status === 200 });
}
