# 12 — ATAM: Avaliação Arquitetural

Formato: **Decisão → Benefício → Custo → Trade-off**.

## Cenário 1 — Performance
**Estímulo:** pico repentino de requisições de consulta de frota e viagens.
- **Decisão:** índices por status, paginação e limites de conexão no pool.
- **Benefício:** respostas estáveis (meta p95 < 300 ms no normal).
- **Custo:** índices consomem espaço e encarecem escritas.
- **Trade-off:** mais velocidade de leitura em troca de escrita ligeiramente mais lenta.

## Cenário 2 — Disponibilidade
**Estímulo:** o RabbitMQ (ou outro módulo) fica indisponível.
- **Decisão:** padrão *outbox* com reenvio periódico e consumidores idempotentes.
- **Benefício:** o Fleet continua aceitando comandos e nenhum evento é perdido.
- **Custo:** tabela e *worker* extras; lógica de reprocessamento.
- **Trade-off:** consistência eventual em vez de imediata.

## Cenário 3 — Segurança
**Estímulo:** usuário não autorizado tenta acessar ou alterar dados de frota.
- **Decisão:** JWT com perfis e verificação de permissão em cada endpoint.
- **Benefício:** acesso restrito por papel e rastreável nos logs.
- **Custo:** gestão de tokens e testes de autorização.
- **Trade-off:** mais complexidade de integração em troca de proteção.

## Cenário 4 — Escalabilidade
**Estímulo:** o volume de viagens e eventos aumenta significativamente.
- **Decisão:** serviço sem estado (*stateless*), escalável horizontalmente, com consumidores em fila compartilhada.
- **Benefício:** basta aumentar as réplicas do container.
- **Custo:** banco único pode virar gargalo; exige balanceador.
- **Trade-off:** simplicidade do banco único hoje contra necessidade futura de particionar/replicar.
