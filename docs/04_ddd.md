# 04 — Domain-Driven Design

## 1. Bounded Context
**Frota & Roteirização** (`siglog-fleet`): dono dos conceitos de Veículo, Modal, Rota, Viagem e Manutenção.

## 2. Linguagem ubíqua
| Termo | Significado |
|-------|-------------|
| Veículo | Ativo de transporte (caminhão, avião, navio, vagão) |
| Modal | Tipo de transporte: RODOVIARIO, AEREO, MARITIMO, FERROVIARIO |
| Rota | Plano de deslocamento entre origem e destino para um pedido |
| Viagem | Execução de uma rota por um veículo |
| Manutenção | Período em que o veículo fica indisponível para reparo/revisão |
| Disponibilidade | Veículo sem viagem e sem manutenção ativa |

## 3. Event Storming (resumo)
**Comandos → Eventos**
| Comando | Agregado | Evento de domínio |
|---------|----------|-------------------|
| CadastrarVeiculo | Veiculo | VeiculoCadastrado |
| PlanejarRota | Rota | RotaPlanejada |
| CriarViagem | Viagem | ViagemCriada |
| IniciarViagem | Viagem | ViagemIniciada |
| ConcluirViagem | Viagem | ViagemConcluida |
| AbrirManutencao | Manutencao | VeiculoIndisponivel |
| EncerrarManutencao | Manutencao | VeiculoDisponivel |

**Políticas (reações a eventos externos)**
- Quando `PedidoCriado` (CRM) → solicitar planejamento de rota pendente.
- Quando `CargaPronta` (WMS) → liberar a viagem para início.
- Quando `MotoristaEscalado` (RH) → vincular motorista à viagem.

## 4. Agregados
| Agregado | Raiz | Invariantes |
|----------|------|-------------|
| Veiculo | Veiculo | Status válido; modal imutável |
| Rota | Rota | Origem ≠ destino; modal definido |
| Viagem | Viagem | Veículo disponível e modal compatível; transições de status válidas |
| Manutencao | Manutencao | Não abrir se veículo em viagem |

## 5. Entidades e objetos de valor
- **Entidades:** Veiculo, Rota, Viagem, Manutencao.
- **Objetos de valor:** Modal, StatusVeiculo, StatusViagem, Localidade (origem/destino).

## 6. Máquinas de estado
**Veículo:** `DISPONIVEL → EM_VIAGEM → DISPONIVEL` · `DISPONIVEL → MANUTENCAO → DISPONIVEL` · `* → INATIVO`
**Viagem:** `AGENDADA → EM_ANDAMENTO → CONCLUIDA` · `AGENDADA → CANCELADA`
**Rota:** `PENDENTE → PLANEJADA → CANCELADA`

## 7. Camadas (conforme padrão da disciplina)
`api/` (controllers REST) → `application/` (casos de uso, DTOs) → `domain/` (entidades, regras, eventos) → `infrastructure/` (PostgreSQL, RabbitMQ).
