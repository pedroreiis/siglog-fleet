# 07 — Contrato da API

O contrato completo está em [`../openapi.yaml`](../openapi.yaml). Regra da plataforma: nenhum squad consome uma API sem respeitar o contrato publicado pelo fornecedor.

## Endpoints
| Método | Caminho | Descrição | Caso de uso |
|--------|---------|-----------|-------------|
| POST | `/vehicles` | Cadastrar veículo (somente ADMIN) | UC01 |
| GET | `/vehicles` | Listar veículos (filtros `modal`, `status`) | UC02 |
| GET | `/vehicles/{id}` | Consultar veículo | UC02 |
| PATCH | `/vehicles/{id}/status` | Alterar status | UC02 |
| POST | `/routes` | Planejar rota | UC03 |
| GET | `/routes` | Listar rotas | UC03 |
| GET | `/routes/{id}` | Consultar rota | UC03 |
| POST | `/trips` | Criar viagem | UC04 |
| GET | `/trips` | Listar viagens | UC04 |
| GET | `/trips/{id}` | Consultar viagem | UC04 |
| POST | `/trips/{id}/start` | Iniciar viagem | UC05 |
| POST | `/trips/{id}/complete` | Concluir viagem | UC06 |
| POST | `/maintenance` | Abrir manutenção | UC07 |
| GET | `/maintenance` | Listar manutenções | UC07 |
| POST | `/maintenance/{id}/close` | Encerrar manutenção | UC08 |
| POST | `/auth/login` | Autenticar e obter JWT com o perfil | — |
| GET | `/health` | Saúde do serviço | — |
| GET | `/metrics` | Métricas Prometheus | — |

## Códigos de status
`200` sucesso · `201` criado · `400` dados inválidos · `401` não autenticado · `403` sem permissão · `404` não encontrado · `409` conflito de regra de negócio (ex.: veículo indisponível) · `500` erro interno.

## Formato de erro
```json
{ "error": "VEICULO_INDISPONIVEL", "message": "O veículo está em manutenção", "timestamp": "2026-12-05T10:00:00Z" }
```

## Casos de uso
| Código | Caso de uso |
|--------|-------------|
| UC01 | Cadastrar veículo |
| UC02 | Consultar frota e alterar status |
| UC03 | Planejar rota |
| UC04 | Criar viagem |
| UC05 | Iniciar viagem |
| UC06 | Concluir viagem |
| UC07 | Abrir manutenção |
| UC08 | Encerrar manutenção |
