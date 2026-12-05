# SIG-Log Fleet

## Estrutura

- `backend/` — API FastAPI, testes, consumidor RabbitMQ e script K6.
- `banco de dados/` — schema PostgreSQL e seed inicial.
- `infraestrutura/` — Docker Compose e configurações de Prometheus/Grafana.
- `frontend/` — interface web já existente.
- `docs/` — documentação do projeto e decisões arquiteturais.

## Execução

### Pré-requisitos

- Docker Desktop ou Docker Engine com Docker Compose
- Python 3 para servir o frontend
- Git, caso o projeto seja clonado de um repositório

### Iniciar a API e os serviços

Na raiz do projeto, execute:

```bash
docker compose -f infraestrutura/docker-compose.yml up --build
```

A API ficará disponível no endereço local:

- API: http://localhost:8000
- Documentação Swagger: http://localhost:8000/docs
- Verificação da API: http://localhost:8000/health

### Iniciar o frontend

Em outro terminal, ainda na raiz do projeto, execute:

```bash
python3 -m http.server 5500 --directory frontend
```

Depois acesse http://localhost:5500 no navegador. O frontend já está configurado para acessar a API em `http://localhost:8000`.

Usuários iniciais:

- Administrador: `admin@siglog.com` / `123456`
- Operador: `operador@siglog.com` / `123456`

Para parar os serviços:

```bash
docker compose -f infraestrutura/docker-compose.yml down
```

Para executar os testes localmente:

```bash
pip install -r backend/requirements.txt
pytest -q backend/tests
```
