# 09 — Banco de Dados

PostgreSQL, padrão **Database-per-Service**. Nome do banco: `siglog_fleet`.

## Modelo (resumo)
```mermaid
erDiagram
  VEICULOS ||--o{ VIAGENS : executa
  ROTAS ||--o{ VIAGENS : define
  VEICULOS ||--o{ MANUTENCOES : recebe
```

## Script inicial

Além das tabelas do domínio, o serviço possui `usuarios` para autenticação local:

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE usuarios (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), nome VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE, senha_hash VARCHAR(255) NOT NULL,
  perfil VARCHAR(10) NOT NULL CHECK (perfil IN ('ADMIN','OPERADOR')),
  ativo BOOLEAN NOT NULL DEFAULT true, criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

O seed dos usuários de demonstração e o script completo de inicialização estão em [`../banco de dados/init.sql`](<../banco de dados/init.sql>). A senha inicial de ambos é `123456` e é armazenada como hash bcrypt via `crypt` do PostgreSQL.

```sql
CREATE TABLE veiculos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  identificacao VARCHAR(30) NOT NULL UNIQUE,   -- placa, prefixo, matrícula
  modal VARCHAR(15) NOT NULL CHECK (modal IN ('RODOVIARIO','AEREO','MARITIMO','FERROVIARIO')),
  capacidade_kg NUMERIC(12,2) NOT NULL CHECK (capacidade_kg > 0),
  status VARCHAR(15) NOT NULL DEFAULT 'DISPONIVEL'
    CHECK (status IN ('DISPONIVEL','EM_VIAGEM','MANUTENCAO','INATIVO')),
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE rotas (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  pedido_id UUID,                               -- referência externa (CRM), sem FK
  origem VARCHAR(120) NOT NULL,
  destino VARCHAR(120) NOT NULL,
  modal VARCHAR(15) NOT NULL,
  distancia_km NUMERIC(10,2),
  status VARCHAR(15) NOT NULL DEFAULT 'PENDENTE'
    CHECK (status IN ('PENDENTE','PLANEJADA','CANCELADA')),
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (origem <> destino)
);

CREATE TABLE viagens (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  rota_id UUID NOT NULL REFERENCES rotas(id),
  veiculo_id UUID NOT NULL REFERENCES veiculos(id),
  motorista_id UUID,                            -- referência externa (RH), sem FK
  liberada BOOLEAN NOT NULL DEFAULT false,      -- true após CargaPronta
  status VARCHAR(15) NOT NULL DEFAULT 'AGENDADA'
    CHECK (status IN ('AGENDADA','EM_ANDAMENTO','CONCLUIDA','CANCELADA')),
  iniciada_em TIMESTAMPTZ,
  concluida_em TIMESTAMPTZ,
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE manutencoes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  veiculo_id UUID NOT NULL REFERENCES veiculos(id),
  tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('PREVENTIVA','CORRETIVA')),
  descricao TEXT,
  status VARCHAR(10) NOT NULL DEFAULT 'ABERTA' CHECK (status IN ('ABERTA','ENCERRADA')),
  aberta_em TIMESTAMPTZ NOT NULL DEFAULT now(),
  encerrada_em TIMESTAMPTZ
);

CREATE TABLE outbox_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  event_type VARCHAR(50) NOT NULL,
  routing_key VARCHAR(80) NOT NULL,
  payload JSONB NOT NULL,
  publicado BOOLEAN NOT NULL DEFAULT false,
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE processed_events (
  event_id UUID PRIMARY KEY,                    -- idempotência dos consumidores
  processado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_veiculos_status ON veiculos(status);
CREATE INDEX idx_viagens_status ON viagens(status);
CREATE INDEX idx_rotas_pedido ON rotas(pedido_id);
```

## Observações
- `pedido_id` e `motorista_id` são referências lógicas a outros contextos, **sem chave estrangeira**.
- Nenhum outro squad acessa este banco.
