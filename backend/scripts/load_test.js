import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  scenarios: {
    normal: { executor: 'constant-arrival-rate', rate: 100, timeUnit: '1s', duration: '30s', preAllocatedVUs: 20, exec: 'health' },
    pico: { executor: 'constant-arrival-rate', rate: 500, timeUnit: '1s', duration: '30s', preAllocatedVUs: 50, startTime: '35s', exec: 'health' },
    extremo: { executor: 'constant-arrival-rate', rate: 1000, timeUnit: '1s', duration: '30s', preAllocatedVUs: 100, startTime: '70s', exec: 'health' },
  }, thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<500'] },
};
export function health() { const r = http.get(`${__ENV.API_URL || 'http://localhost:8000'}/health`); check(r, { 'health 200': (x) => x.status === 200 }); sleep(0.01); }

