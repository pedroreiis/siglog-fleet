# 05 — Context Map

```mermaid
flowchart LR
  CRM[CRM / Customer] -- PedidoCriado --> FLEET((FLEET))
  WMS[WMS] -- CargaPronta --> FLEET
  RH[RH / People] -- MotoristaEscalado --> FLEET
  FLEET -- RotaPlanejada --> WMS
  FLEET -- ViagemIniciada --> TRACK[Tracking]
  FLEET -- ViagemConcluida --> TRACK
  FLEET -- ViagemConcluida --> FIN[Financeiro]
```

## Relações
| Contexto | Direção | Padrão DDD | Mecanismo |
|----------|---------|-----------|-----------|
| CRM → Fleet | Upstream CRM | Customer/Supplier | Evento `PedidoCriado` (RabbitMQ) |
| WMS → Fleet | Upstream WMS | Customer/Supplier | Evento `CargaPronta` |
| RH → Fleet | Upstream RH | Customer/Supplier | Evento `MotoristaEscalado` |
| Fleet → WMS | Downstream WMS | Published Language | Evento `RotaPlanejada` |
| Fleet → Tracking | Downstream Tracking | Published Language | Eventos `ViagemIniciada` e `ViagemConcluida` |
| Fleet → Financeiro | Downstream Finance | Published Language | Evento `ViagemConcluida` |

## Anti-corruption layer
Eventos externos são traduzidos para comandos internos na camada `infrastructure/messaging`, para que mudanças de payload de outros squads não afetem o domínio.

> **A validar:** nomes e payloads dos eventos de WMS, RH, Tracking e Financeiro devem ser conferidos no Event Catalog corporativo e nos contratos publicados pelos outros squads.
