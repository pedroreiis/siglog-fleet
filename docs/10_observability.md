# 10 — Observabilidade

## 1. Logs estruturados (JSON)
```json
{ "timestamp": "2026-12-05T10:00:00Z", "service": "siglog-fleet", "event": "ViagemIniciada", "level": "INFO", "traceId": "...", "viagemId": "..." }
```
Níveis: DEBUG, INFO, WARNING, ERROR. Nunca registrar tokens ou segredos.

## 2. Métricas (Prometheus, endpoint `/metrics`)
| Métrica | Tipo | Descrição |
|---------|------|-----------|
| `requests_total` | counter | Requisições por rota e status |
| `request_duration_seconds` | histogram | Latência das requisições |
| `errors_total` | counter | Erros por tipo |
| `active_requests` | gauge | Requisições em andamento |
| `fleet_vehicles_by_status` | gauge | Veículos por status |
| `fleet_trips_in_progress` | gauge | Viagens em andamento |
| `fleet_maintenance_open` | gauge | Manutenções abertas |
| `events_published_total` / `events_consumed_total` | counter | Mensagens processadas |

## 3. Tracing
Instrumentação com **OpenTelemetry**, exportando para **Jaeger**. Fluxo distribuído esperado:
`CRM (PedidoCriado) → Fleet (rota pendente) → Fleet (viagem) → Tracking / Financeiro`.
O `traceId` é propagado nos headers das mensagens do RabbitMQ.

## 4. Dashboards Grafana
**Operacional (comum a todos os módulos):** requests/min, latência (média, p95), taxa de erros, disponibilidade, mensagens processadas.
**Específico do domínio Fleet:** veículos por status, viagens em andamento, manutenções abertas, rotas planejadas por hora, tempo médio de viagem.

## 5. Estrutura
```
monitoring/
├── prometheus/prometheus.yml
└── grafana/dashboards/fleet.json
```
