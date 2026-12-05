# SIG-Log Fleet

## Estrutura

- `backend/` — API FastAPI, testes, consumidor RabbitMQ e script K6.
- `banco de dados/` — schema PostgreSQL e seed inicial.
- `infraestrutura/` — Docker Compose e configurações de Prometheus/Grafana.
- `frontend/` — interface web já existente.
- `docs/` — documentação do projeto e decisões arquiteturais.

## Execução

Na raiz do projeto:

```bash
docker compose -f infraestrutura/docker-compose.yml up --build
```

Para executar os testes localmente:

```bash
pip install -r backend/requirements.txt
pytest -q backend/tests
```
