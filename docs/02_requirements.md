# 02 — Requisitos

## 1. Requisitos funcionais
| Código | Requisito | Prioridade |
|--------|-----------|-----------|
| RF01 | O sistema deve permitir cadastrar veículos informando identificação, modal e capacidade | Alta |
| RF02 | O sistema deve listar e consultar veículos, com filtro por modal e status | Alta |
| RF03 | O sistema deve permitir alterar o status de um veículo | Média |
| RF04 | O sistema deve permitir planejar uma rota (origem, destino, modal, pedido) | Alta |
| RF05 | O sistema deve criar uma viagem associando rota e veículo disponível | Alta |
| RF06 | O sistema deve permitir iniciar e concluir uma viagem | Alta |
| RF07 | O sistema deve registrar manutenções e tornar o veículo indisponível durante elas | Média |
| RF08 | O sistema deve publicar eventos de rota, viagem e indisponibilidade | Alta |
| RF09 | O sistema deve consumir `PedidoCriado` e abrir uma solicitação de rota pendente | Alta |
| RF10 | O sistema deve expor endpoints de saúde e métricas | Média |

## 2. Requisitos não funcionais
| Código | Requisito | Meta |
|--------|-----------|------|
| RNF01 | Desempenho | p95 < 300 ms no cenário normal |
| RNF02 | Disponibilidade | Continuar aceitando requisições se o RabbitMQ cair (outbox/retry) |
| RNF03 | Segurança | Autenticação por JWT e autorização por perfil |
| RNF04 | Observabilidade | Logs JSON, métricas Prometheus e traces OpenTelemetry |
| RNF05 | Portabilidade | Execução completa via `docker compose up` |
| RNF06 | Qualidade | Testes unitários, de integração e de contrato automatizados |
| RNF07 | Isolamento de dados | Banco PostgreSQL exclusivo (Database-per-Service) |

## 3. Regras de negócio
- **RN01** Veículo só pode ser alocado se estiver `DISPONIVEL`.
- **RN02** O modal do veículo deve ser igual ao modal da rota.
- **RN03** Veículo em `MANUTENCAO` não pode iniciar viagem.
- **RN04** Ao iniciar a viagem, o veículo passa a `EM_VIAGEM`; ao concluir, volta a `DISPONIVEL`.
- **RN05** Uma viagem só pode ser concluída se estiver `EM_ANDAMENTO`.
- **RN06** Abrir manutenção em veículo `EM_VIAGEM` é proibido.
