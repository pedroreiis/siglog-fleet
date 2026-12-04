# 08 — Catálogo de Eventos

Exchange: `siglog.events` (topic). Formato: JSON com envelope padrão.

```json
{
  "eventId": "uuid",
  "eventType": "ViagemIniciada",
  "occurredAt": "2026-12-05T10:00:00Z",
  "source": "siglog-fleet",
  "version": 1,
  "data": { }
}
```

## Publicados pelo Fleet
| Evento | Routing key | Payload (`data`) | Consumidores |
|--------|-------------|------------------|--------------|
| RotaPlanejada | `fleet.rota.planejada` | `rotaId, pedidoId, origem, destino, modal` | WMS |
| ViagemIniciada | `fleet.viagem.iniciada` | `viagemId, rotaId, veiculoId, pedidoId, iniciadaEm` | Tracking |
| ViagemConcluida | `fleet.viagem.concluida` | `viagemId, rotaId, veiculoId, pedidoId, distanciaKm, concluidaEm` | Tracking, Financeiro |
| VeiculoIndisponivel | `fleet.veiculo.indisponivel` | `veiculoId, motivo, desde` | WMS (opcional) |

## Consumidos pelo Fleet
| Evento | Origem | Routing key | Ação no Fleet |
|--------|--------|-------------|---------------|
| PedidoCriado | CRM | `crm.pedido.criado` | Cria rota com status `PENDENTE` |
| CargaPronta | WMS | `wms.carga.pronta` | Marca a viagem como liberada |
| MotoristaEscalado | RH | `people.motorista.escalado` | Vincula `motoristaId` à viagem |

## Exemplo — ViagemConcluida
```json
{
  "eventId": "6f1c...",
  "eventType": "ViagemConcluida",
  "occurredAt": "2026-12-05T18:30:00Z",
  "source": "siglog-fleet",
  "version": 1,
  "data": { "viagemId": "…", "rotaId": "…", "veiculoId": "…", "pedidoId": "…", "distanciaKm": 420.5, "concluidaEm": "2026-12-05T18:30:00Z" }
}
```

## Garantias
- Entrega *at-least-once*: consumidores devem ser **idempotentes** usando `eventId`.
- Publicação via padrão *outbox* (tabela `outbox_events`) para não perder eventos se o RabbitMQ estiver fora.

> **A validar:** routing keys e payloads de CRM, WMS e RH com os respectivos squads.
