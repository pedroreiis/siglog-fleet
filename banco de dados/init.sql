CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS usuarios (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), nome VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE, senha_hash VARCHAR(255) NOT NULL,
  perfil VARCHAR(10) NOT NULL CHECK (perfil IN ('ADMIN','OPERADOR')),
  ativo BOOLEAN NOT NULL DEFAULT true, criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS veiculos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), identificacao VARCHAR(30) NOT NULL UNIQUE,
  modal VARCHAR(15) NOT NULL CHECK (modal IN ('RODOVIARIO','AEREO','MARITIMO','FERROVIARIO')),
  capacidade_kg NUMERIC(12,2) NOT NULL CHECK (capacidade_kg > 0),
  status VARCHAR(15) NOT NULL DEFAULT 'DISPONIVEL' CHECK (status IN ('DISPONIVEL','EM_VIAGEM','MANUTENCAO','INATIVO')),
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS rotas (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), pedido_id UUID, origem VARCHAR(120) NOT NULL,
  destino VARCHAR(120) NOT NULL, modal VARCHAR(15) NOT NULL, distancia_km NUMERIC(10,2),
  status VARCHAR(15) NOT NULL DEFAULT 'PENDENTE' CHECK (status IN ('PENDENTE','PLANEJADA','CANCELADA')),
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now(), CHECK (lower(trim(origem)) <> lower(trim(destino)))
);
CREATE TABLE IF NOT EXISTS viagens (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), rota_id UUID NOT NULL REFERENCES rotas(id),
  veiculo_id UUID NOT NULL REFERENCES veiculos(id), motorista_id UUID, liberada BOOLEAN NOT NULL DEFAULT false,
  status VARCHAR(15) NOT NULL DEFAULT 'AGENDADA' CHECK (status IN ('AGENDADA','EM_ANDAMENTO','CONCLUIDA','CANCELADA')),
  iniciada_em TIMESTAMPTZ, concluida_em TIMESTAMPTZ, criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS manutencoes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), veiculo_id UUID NOT NULL REFERENCES veiculos(id),
  tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('PREVENTIVA','CORRETIVA')), descricao TEXT,
  status VARCHAR(10) NOT NULL DEFAULT 'ABERTA' CHECK (status IN ('ABERTA','ENCERRADA')),
  aberta_em TIMESTAMPTZ NOT NULL DEFAULT now(), encerrada_em TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS outbox_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), event_type VARCHAR(50) NOT NULL,
  routing_key VARCHAR(80) NOT NULL, payload JSONB NOT NULL, publicado BOOLEAN NOT NULL DEFAULT false,
  criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS processed_events (event_id UUID PRIMARY KEY, processado_em TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS idx_veiculos_status ON veiculos(status);
CREATE INDEX IF NOT EXISTS idx_viagens_status ON viagens(status);
CREATE INDEX IF NOT EXISTS idx_rotas_pedido ON rotas(pedido_id);

INSERT INTO usuarios (nome, email, senha_hash, perfil) VALUES
 ('Administrador', 'admin@siglog.com', crypt('123456', gen_salt('bf')), 'ADMIN'),
 ('Operador', 'operador@siglog.com', crypt('123456', gen_salt('bf')), 'OPERADOR')
ON CONFLICT (email) DO NOTHING;

