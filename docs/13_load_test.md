# 13 — Teste de Carga

Ferramenta: **K6**. Script em `scripts/load_test.js`.

## Cenários
| Cenário | Carga | Duração | Foco |
|---------|-------|---------|------|
| Normal | 100 req/s | 2 min | Linha de base |
| Pico | 500 req/s | 2 min | Comportamento sob estresse |
| Extremo | 1000 req/s | 1 min | Limite e degradação |

## Mix de requisições
70% `GET /vehicles`, 15% `GET /trips`, 10% `POST /routes`, 5% `POST /trips`.

## Métricas e metas
| Métrica | Normal | Pico |
|---------|--------|------|
| Latência média | < 100 ms | < 300 ms |
| p95 | < 300 ms | < 800 ms |
| p99 | < 600 ms | < 1500 ms |
| Taxa de erros | < 1% | < 5% |

As metas são objetivos iniciais; os resultados reais devem ser preenchidos na tabela abaixo após a execução.

## Resultados (preencher após o teste)
| Cenário | Throughput | Média | p95 | p99 | Erros |
|---------|-----------|-------|-----|-----|-------|
| Normal | | | | | |
| Pico | | | | | |
| Extremo | | | | | |

## Script base
```javascript
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: {
    normal: { executor: 'constant-arrival-rate', rate: 100, timeUnit: '1s',
              duration: '2m', preAllocatedVUs: 50, maxVUs: 200 },
  },
  thresholds: { http_req_duration: ['p(95)<300'], http_req_failed: ['rate<0.01'] },
};

export default function () {
  const res = http.get(`${__ENV.BASE_URL || 'http://localhost:8000'}/vehicles`);
  check(res, { 'status 200': (r) => r.status === 200 });
}
```
