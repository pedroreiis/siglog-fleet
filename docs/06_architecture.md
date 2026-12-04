# 06 — Arquitetura

## 1. Visão geral
Microsserviço em camadas, com banco próprio e mensageria assíncrona.

```mermaid
flowchart TB
  FE[Frontend] -->|REST/JSON| API
  subgraph FLEET[siglog-fleet]
    API[API Layer - FastAPI] --> APP[Application - casos de uso]
    APP --> DOM[Domain - entidades e regras]
    APP --> INF[Infrastructure]
  end
  INF --> DB[(PostgreSQL)]
  INF <--> MQ[[RabbitMQ]]
  FLEET --> OBS[Prometheus / Jaeger / Grafana]
```

## 2. Stack
| Camada | Tecnologia |
|--------|-----------|
| Linguagem/Framework | Python 3.12 + FastAPI |
| Persistência | PostgreSQL |
| Mensageria | RabbitMQ (exchange `siglog.events`, tipo topic) |
| Testes | Pytest |
| Container | Docker + Docker Compose |
| CI/CD | GitHub Actions |
| Observabilidade | OpenTelemetry, Prometheus, Grafana, Jaeger |
| Segurança | Trivy, SonarQube, JWT |

## 3. Estrutura do código
```
src/
├── domain/          # Veiculo, Rota, Viagem, Manutencao, eventos
├── application/     # casos de uso e DTOs
├── infrastructure/  # repositórios PostgreSQL, publisher/consumer RabbitMQ
├── api/             # routers FastAPI
└── config/          # settings e variáveis de ambiente
```

## 4. Mensageria
- Exchange `siglog.events` (topic).
- Routing keys: `fleet.rota.planejada`, `fleet.viagem.iniciada`, `fleet.viagem.concluida`, `fleet.veiculo.indisponivel`.
- Fila de consumo do Fleet: `fleet.inbox` com bindings `crm.pedido.criado`, `wms.carga.pronta`, `people.motorista.escalado`.

## 5. Decisões arquiteturais
Ver `12_atam.md` e os ADRs abaixo.

## ADR-001 — Arquitetura de serviço
- **Contexto:** a plataforma é composta por 6 módulos independentes.
- **Problema:** como estruturar o módulo.
- **Alternativas:** monólito compartilhado; microsserviço por bounded context.
- **Decisão:** microsserviço próprio em camadas (api/application/domain/infrastructure).
- **Justificativa:** isolamento de domínio e deploy independente.
- **Consequências:** exige contratos e mensageria; maior complexidade operacional.

## ADR-002 — Banco de dados
- **Contexto:** dados relacionais com integridade (veículo, rota, viagem).
- **Problema:** escolher a persistência.
- **Alternativas:** PostgreSQL; MongoDB; SQLite.
- **Decisão:** PostgreSQL, padrão Database-per-Service.
- **Justificativa:** transações ACID, constraints e alinhamento com a especificação da disciplina.
- **Consequências:** nenhum outro squad acessa o banco; integração só por API e eventos.

## ADR-003 — REST vs mensageria
- **Contexto:** o Fleet recebe pedidos e notifica vários consumidores.
- **Problema:** como integrar com os outros módulos.
- **Alternativas:** apenas REST síncrono; apenas eventos; híbrido.
- **Decisão:** REST para comandos e consultas do frontend; RabbitMQ para integração entre módulos.
- **Justificativa:** baixo acoplamento e tolerância a indisponibilidade.
- **Consequências:** consistência eventual; necessidade de idempotência nos consumidores.

## ADR-004 — Observabilidade
- **Contexto:** sistema distribuído difícil de depurar.
- **Problema:** como diagnosticar falhas e desempenho.
- **Alternativas:** apenas logs; stack completa de logs, métricas e traces.
- **Decisão:** logs JSON, métricas Prometheus, traces OpenTelemetry → Jaeger, dashboards no Grafana.
- **Justificativa:** padrão exigido pela disciplina e cobre os três pilares.
- **Consequências:** mais containers no compose e instrumentação no código.

## ADR-005 — Segurança
- **Contexto:** a API expõe dados operacionais da logística.
- **Problema:** autenticar e autorizar o acesso.
- **Alternativas:** sem autenticação; API key; JWT com perfis.
- **Decisão:** JWT com perfis (ADMIN e OPERADOR), segredos por variáveis de ambiente, Trivy e SonarQube na pipeline.
- **Justificativa:** padrão de mercado e simples de testar.
- **Consequências:** necessidade de gestão de chaves e de testes de autorização.
