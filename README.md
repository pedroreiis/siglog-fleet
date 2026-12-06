# SIG-Log Fleet — Gestão de Frota, Modais & Roteirização

**Squad 02** · Disciplina de Análise de Sistemas II · Plataforma SIG-Log

Microsserviço responsável por veículos, modais (rodoviário, aéreo, marítimo e ferroviário), rotas, viagens e manutenções. Ele publica e consome eventos (RabbitMQ) para se integrar ao CRM, WMS, RH, Tracking e Financeiro, e mantém o próprio banco PostgreSQL (Database-per-Service).

## Equipe
| Integrante | Responsabilidade |
|---|---|
| Pedro Henrique Reis Alcantara Silva | Frontend |
| João Neves | documentação |
| Lucas Ravioli | Backend e banco de dados |

## Estrutura
- `backend/` — API FastAPI, testes, consumidor RabbitMQ e script K6.
- `banco de dados/` — schema PostgreSQL e seed inicial.
- `infraestrutura/` — Docker Compose e configurações de Prometheus/Grafana.
- `frontend/` — interface web (HTML, CSS e JavaScript) com login e perfis.
- `docs/` — documentação (visão, requisitos, personas, DDD, context map, arquitetura, API, eventos, banco, observabilidade, segurança, ATAM e teste de carga).
- `openapi.yaml` — contrato da API.
- `.github/workflows/ci.yml` — pipeline de CI.

## Arquitetura (resumo)
- **Stack:** Python/FastAPI, PostgreSQL, RabbitMQ, Docker Compose, GitHub Actions, Prometheus, Grafana e Jaeger.
- **Camadas:** API → casos de uso → domínio → infraestrutura.
- **Eventos publicados:** `RotaPlanejada`, `ViagemIniciada`, `ViagemConcluida`, `VeiculoIndisponivel`.
- **Eventos consumidos:** `PedidoCriado` (CRM), `CargaPronta` (WMS), `MotoristaEscalado` (RH).
- Detalhes em `docs/06_architecture.md`, `docs/08_events.md` e `docs/09_database.md`.

## Execução

### Pré-requisitos
- Docker Desktop ou Docker Engine com Docker Compose
- Python 3 (para servir o frontend e rodar os testes)
- Git, caso o projeto seja clonado de um repositório

### Iniciar a API e os serviços
Na raiz do projeto:

```bash
cp .env.example .env        # ajuste os valores, se necessário
docker compose -f infraestrutura/docker-compose.yml up --build
```

| Serviço | URL |
|---|---|
| API | http://localhost:8000 |
| Documentação Swagger | http://localhost:8000/docs |
| Verificação da API | http://localhost:8000/health |
| Métricas (Prometheus) | http://localhost:8000/metrics |
| RabbitMQ (painel) | http://localhost:15672 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |
| Jaeger | http://localhost:16686 |

> As portas acima seguem o padrão combinado; confirme no `infraestrutura/docker-compose.yml`.

### Iniciar o frontend
Em outro terminal, na raiz do projeto:

```bash
python3 -m http.server 5500 --directory frontend
```

Acesse http://localhost:5500. O frontend acessa a API em `http://localhost:8000` (CORS liberado para a porta 5500). Se a API estiver fora do ar, ele entra em modo demonstração, com dados em memória.

### Usuários iniciais
| Perfil | E-mail | Senha | Permissões |
|---|---|---|---|
| ADMIN | `admin@siglog.com` | `123456` | Tudo, inclusive cadastrar veículos |
| OPERADOR | `operador@siglog.com` | `123456` | Rotas, viagens, manutenções e consulta da frota; não cadastra veículos |

O perfil vem da tabela `usuarios` do banco e é enviado no JWT; sem token a API responde 401 e sem permissão responde 403.

### Parar os serviços
```bash
docker compose -f infraestrutura/docker-compose.yml down
```

## Testes
```bash
pip install -r backend/requirements.txt
pytest -q backend/tests
```
Há testes das regras de domínio (`test_domain_rules.py`) e do contrato da API (`test_contract.py`).

## Teste de carga (K6)
```bash
k6 run backend/scripts/load_test.js
```
Cenários e resultados em `docs/13_load_test.md`.

## Integração contínua
O workflow `.github/workflows/ci.yml` roda a cada push e pull request (lint, testes, build, varredura de segurança e build da imagem Docker).

## Documentação
Consulte a pasta [`docs/`](docs/) e o contrato [`openapi.yaml`](openapi.yaml).

## Problemas comuns
- **Porta já em uso** (8000, 5432, 5672…): encerre o processo que a usa ou altere a porta no `docker-compose.yml`.
- **Docker sem permissão no Linux:** adicione seu usuário ao grupo `docker` (`sudo usermod -aG docker $USER`) e entre na sessão de novo, ou use `sudo`.
- **Frontend não conecta na API:** confira se a API está em `http://localhost:8000` e se o frontend está sendo servido na porta 5500; sem isso, ele cai em modo demonstração.
- **Falta o `.env`:** copie o `.env.example` para `.env` antes de subir os serviços.
