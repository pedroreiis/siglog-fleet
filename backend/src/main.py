import json
import logging
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal

import bcrypt
import jwt
import pika
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from fastapi.exceptions import RequestValidationError
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from .config import settings
from .db import connection, transaction

logging.basicConfig(format='{"timestamp":"%(asctime)s","service":"siglog-fleet","level":"%(levelname)s","event":"%(message)s"}', level=logging.INFO)
log = logging.getLogger("siglog-fleet")

requests_total = Counter("requests_total", "Total de requisições", ["method", "path", "status"])
request_duration = Histogram("request_duration_seconds", "Duração das requisições", ["method", "path"])
errors_total = Counter("errors_total", "Erros por tipo", ["error"])
active_requests = Gauge("active_requests", "Requisições em andamento")
events_published = Counter("events_published_total", "Eventos publicados")
events_consumed = Counter("events_consumed_total", "Eventos consumidos")

Modal = Literal["RODOVIARIO", "AEREO", "MARITIMO", "FERROVIARIO"]
VehicleStatus = Literal["DISPONIVEL", "EM_VIAGEM", "MANUTENCAO", "INATIVO"]


class Login(BaseModel):
    email: str
    senha: str


class VehicleCreate(BaseModel):
    identificacao: str = Field(min_length=1, max_length=30)
    modal: Modal
    capacidade_kg: float = Field(gt=0)


class RouteCreate(BaseModel):
    pedido_id: uuid.UUID | None = None
    origem: str = Field(min_length=1, max_length=120)
    destino: str = Field(min_length=1, max_length=120)
    modal: Modal
    distancia_km: float | None = Field(default=None, ge=0)


class TripCreate(BaseModel):
    rota_id: uuid.UUID
    veiculo_id: uuid.UUID


class MaintenanceCreate(BaseModel):
    veiculo_id: uuid.UUID
    tipo: Literal["PREVENTIVA", "CORRETIVA"]
    descricao: str | None = None


class StatusUpdate(BaseModel):
    status: VehicleStatus


app = FastAPI(title="SIG-Log Fleet API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "OPTIONS"], allow_headers=["Content-Type", "Authorization"])


def jsonable(value):
    if isinstance(value, dict): return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)): return [jsonable(v) for v in value]
    if isinstance(value, (datetime, uuid.UUID)): return str(value)
    if isinstance(value, Decimal): return float(value)
    return value


def fail(code: str, message: str, http_status: int = 409):
    raise HTTPException(http_status, detail={"error": code, "message": message, "timestamp": datetime.now(timezone.utc).isoformat()})


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"error": "HTTP_ERROR", "message": str(exc.detail)}
    detail.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    errors_total.labels(detail.get("error", "HTTP_ERROR")).inc() if exc.status_code >= 400 else None
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=exc.status_code, content=detail, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=400, content={"error": "DADOS_INVALIDOS", "message": "Os dados enviados são inválidos", "timestamp": datetime.now(timezone.utc).isoformat(), "details": exc.errors()})


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    started = time.perf_counter(); active_requests.inc()
    try:
        response = await call_next(request)
        return response
    finally:
        elapsed = time.perf_counter() - started; path = request.url.path
        request_duration.labels(request.method, path).observe(elapsed)
        active_requests.dec()
        # status is intentionally recorded after response generation where possible
        requests_total.labels(request.method, path, str(locals().get("response", type("R", (), {"status_code": 500})()).status_code)).inc()


def token_for(user):
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user["id"]), "perfil": user["perfil"], "exp": now + timedelta(minutes=settings.jwt_expire_minutes)}, settings.jwt_secret, algorithm="HS256")


def current_user(request: Request):
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "): fail("NAO_AUTENTICADO", "Token de autenticação ausente", 401)
    try:
        payload = jwt.decode(header.split(" ", 1)[1], settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError: fail("TOKEN_INVALIDO", "Token inválido ou expirado", 401)
    return payload


def admin_only(user=Depends(current_user)):
    if user.get("perfil") != "ADMIN": fail("PERMISSAO_NEGADA", "Seu perfil não tem permissão para essa ação", 403)
    return user


def emit(cur, event_type, routing_key, data):
    payload = {"eventId": str(uuid.uuid4()), "eventType": event_type, "occurredAt": datetime.now(timezone.utc).isoformat(), "source": "siglog-fleet", "version": 1, "data": jsonable(data)}
    cur.execute("INSERT INTO outbox_events (event_type,routing_key,payload) VALUES (%s,%s,%s)", (event_type, routing_key, json.dumps(payload)))


@app.post("/auth/login")
def login(body: Login):
    with connection() as conn:
        user = conn.execute("SELECT id,nome,email,senha_hash,perfil,ativo FROM usuarios WHERE lower(email)=lower(%s)", (body.email,)).fetchone()
    if not user or not user["ativo"] or not bcrypt.checkpw(body.senha.encode(), user["senha_hash"].encode()): fail("CREDENCIAIS_INVALIDAS", "E-mail ou senha inválidos", 401)
    return {"token": token_for(user), "perfil": user["perfil"], "nome": user["nome"]}


@app.get("/health")
def health():
    try:
        with connection() as conn: conn.execute("SELECT 1")
        return {"status": "ok", "service": "siglog-fleet"}
    except Exception:
        fail("DEPENDENCIA_INDISPONIVEL", "Banco de dados indisponível", 503)


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/vehicles", status_code=201)
def create_vehicle(body: VehicleCreate, _: dict = Depends(admin_only)):
    try:
        with transaction() as conn:
            row = conn.execute("INSERT INTO veiculos (identificacao,modal,capacidade_kg) VALUES (%s,%s,%s) RETURNING *", (body.identificacao, body.modal, body.capacidade_kg)).fetchone()
            return jsonable(row)
    except Exception as exc:
        if "duplicate key" in str(exc): fail("IDENTIFICACAO_DUPLICADA", "Já existe veículo com essa identificação")
        raise


@app.get("/vehicles")
def list_vehicles(_: dict = Depends(current_user), modal: Modal | None = None, status_: VehicleStatus | None = Query(None, alias="status")):
    clauses, args = [], []
    if modal: clauses.append("modal=%s"); args.append(modal)
    if status_: clauses.append("status=%s"); args.append(status_)
    query = "SELECT * FROM veiculos" + ((" WHERE " + " AND ".join(clauses)) if clauses else "") + " ORDER BY criado_em DESC"
    with connection() as conn: return jsonable(conn.execute(query, args).fetchall())


@app.get("/vehicles/{item_id}")
def get_vehicle(item_id: uuid.UUID, _: dict = Depends(current_user)):
    with connection() as conn: row = conn.execute("SELECT * FROM veiculos WHERE id=%s", (item_id,)).fetchone()
    if not row: fail("VEICULO_NAO_ENCONTRADO", "Veículo não encontrado", 404)
    return jsonable(row)


@app.patch("/vehicles/{item_id}/status")
def update_vehicle_status(item_id: uuid.UUID, body: StatusUpdate, _: dict = Depends(current_user)):
    with transaction() as conn:
        row = conn.execute("UPDATE veiculos SET status=%s WHERE id=%s RETURNING *", (body.status, item_id)).fetchone()
        if not row: fail("VEICULO_NAO_ENCONTRADO", "Veículo não encontrado", 404)
        return jsonable(row)


@app.post("/routes", status_code=201)
def create_route(body: RouteCreate, _: dict = Depends(current_user)):
    if body.origem.strip().lower() == body.destino.strip().lower(): fail("ROTA_INVALIDA", "Origem e destino devem ser diferentes", 400)
    with transaction() as conn:
        row = conn.execute("INSERT INTO rotas (pedido_id,origem,destino,modal,distancia_km,status) VALUES (%s,%s,%s,%s,%s,'PLANEJADA') RETURNING *", (body.pedido_id, body.origem, body.destino, body.modal, body.distancia_km)).fetchone()
        emit(conn, "RotaPlanejada", "fleet.rota.planejada", row)
        return jsonable(row)


@app.get("/routes")
def list_routes(_: dict = Depends(current_user)):
    with connection() as conn: return jsonable(conn.execute("SELECT * FROM rotas ORDER BY criado_em DESC").fetchall())


@app.get("/routes/{item_id}")
def get_route(item_id: uuid.UUID, _: dict = Depends(current_user)):
    with connection() as conn: row = conn.execute("SELECT * FROM rotas WHERE id=%s", (item_id,)).fetchone()
    if not row: fail("ROTA_NAO_ENCONTRADA", "Rota não encontrada", 404)
    return jsonable(row)


@app.post("/trips", status_code=201)
def create_trip(body: TripCreate, _: dict = Depends(current_user)):
    with transaction() as conn:
        route = conn.execute("SELECT * FROM rotas WHERE id=%s", (body.rota_id,)).fetchone()
        vehicle = conn.execute("SELECT * FROM veiculos WHERE id=%s FOR UPDATE", (body.veiculo_id,)).fetchone()
        if not route: fail("ROTA_NAO_ENCONTRADA", "Rota não encontrada", 404)
        if not vehicle: fail("VEICULO_NAO_ENCONTRADO", "Veículo não encontrado", 404)
        if vehicle["status"] != "DISPONIVEL": fail("VEICULO_INDISPONIVEL", "O veículo não está disponível")
        if vehicle["modal"] != route["modal"]: fail("MODAL_INCOMPATIVEL", "O modal do veículo é diferente do modal da rota")
        row = conn.execute("INSERT INTO viagens (rota_id,veiculo_id) VALUES (%s,%s) RETURNING *", (body.rota_id, body.veiculo_id)).fetchone()
        return jsonable(row)


@app.get("/trips")
def list_trips(_: dict = Depends(current_user)):
    with connection() as conn: return jsonable(conn.execute("SELECT * FROM viagens ORDER BY criado_em DESC").fetchall())


@app.get("/trips/{item_id}")
def get_trip(item_id: uuid.UUID, _: dict = Depends(current_user)):
    with connection() as conn: row = conn.execute("SELECT * FROM viagens WHERE id=%s", (item_id,)).fetchone()
    if not row: fail("VIAGEM_NAO_ENCONTRADA", "Viagem não encontrada", 404)
    return jsonable(row)


@app.post("/trips/{item_id}/start")
def start_trip(item_id: uuid.UUID, _: dict = Depends(current_user)):
    with transaction() as conn:
        trip = conn.execute("SELECT * FROM viagens WHERE id=%s FOR UPDATE", (item_id,)).fetchone()
        if not trip: fail("VIAGEM_NAO_ENCONTRADA", "Viagem não encontrada", 404)
        vehicle = conn.execute("SELECT * FROM veiculos WHERE id=%s FOR UPDATE", (trip["veiculo_id"],)).fetchone()
        if trip["status"] != "AGENDADA": fail("VIAGEM_INVALIDA", "A viagem não está agendada")
        if vehicle["status"] != "DISPONIVEL": fail("VEICULO_INDISPONIVEL", "O veículo está em manutenção ou indisponível")
        now = datetime.now(timezone.utc)
        row = conn.execute("UPDATE viagens SET status='EM_ANDAMENTO', iniciada_em=%s WHERE id=%s RETURNING *", (now, item_id)).fetchone()
        conn.execute("UPDATE veiculos SET status='EM_VIAGEM' WHERE id=%s", (vehicle["id"],))
        emit(conn, "ViagemIniciada", "fleet.viagem.iniciada", {"viagemId": row["id"], "rotaId": row["rota_id"], "veiculoId": row["veiculo_id"], "iniciadaEm": now})
        return jsonable(row)


@app.post("/trips/{item_id}/complete")
def complete_trip(item_id: uuid.UUID, _: dict = Depends(current_user)):
    with transaction() as conn:
        trip = conn.execute("SELECT * FROM viagens WHERE id=%s FOR UPDATE", (item_id,)).fetchone()
        if not trip: fail("VIAGEM_NAO_ENCONTRADA", "Viagem não encontrada", 404)
        if trip["status"] != "EM_ANDAMENTO": fail("VIAGEM_INVALIDA", "A viagem não está em andamento")
        now = datetime.now(timezone.utc)
        row = conn.execute("UPDATE viagens SET status='CONCLUIDA', concluida_em=%s WHERE id=%s RETURNING *", (now, item_id)).fetchone()
        conn.execute("UPDATE veiculos SET status='DISPONIVEL' WHERE id=%s", (trip["veiculo_id"],))
        route = conn.execute("SELECT * FROM rotas WHERE id=%s", (trip["rota_id"],)).fetchone()
        emit(conn, "ViagemConcluida", "fleet.viagem.concluida", {"viagemId": row["id"], "rotaId": row["rota_id"], "veiculoId": row["veiculo_id"], "pedidoId": route["pedido_id"], "distanciaKm": route["distancia_km"], "concluidaEm": now})
        return jsonable(row)


@app.post("/maintenance", status_code=201)
def create_maintenance(body: MaintenanceCreate, _: dict = Depends(current_user)):
    with transaction() as conn:
        vehicle = conn.execute("SELECT * FROM veiculos WHERE id=%s FOR UPDATE", (body.veiculo_id,)).fetchone()
        if not vehicle: fail("VEICULO_NAO_ENCONTRADO", "Veículo não encontrado", 404)
        if vehicle["status"] == "EM_VIAGEM": fail("VEICULO_EM_VIAGEM", "Veículo em viagem não pode entrar em manutenção")
        row = conn.execute("INSERT INTO manutencoes (veiculo_id,tipo,descricao) VALUES (%s,%s,%s) RETURNING *", (body.veiculo_id, body.tipo, body.descricao)).fetchone()
        conn.execute("UPDATE veiculos SET status='MANUTENCAO' WHERE id=%s", (body.veiculo_id,))
        emit(conn, "VeiculoIndisponivel", "fleet.veiculo.indisponivel", {"veiculoId": vehicle["id"], "motivo": body.descricao or body.tipo, "desde": row["aberta_em"]})
        return jsonable(row)


@app.get("/maintenance")
def list_maintenance(_: dict = Depends(current_user)):
    with connection() as conn: return jsonable(conn.execute("SELECT * FROM manutencoes ORDER BY aberta_em DESC").fetchall())


@app.post("/maintenance/{item_id}/close")
def close_maintenance(item_id: uuid.UUID, _: dict = Depends(current_user)):
    with transaction() as conn:
        item = conn.execute("SELECT * FROM manutencoes WHERE id=%s FOR UPDATE", (item_id,)).fetchone()
        if not item: fail("MANUTENCAO_NAO_ENCONTRADA", "Manutenção não encontrada", 404)
        if item["status"] == "ENCERRADA": return jsonable(item)
        row = conn.execute("UPDATE manutencoes SET status='ENCERRADA', encerrada_em=now() WHERE id=%s RETURNING *", (item_id,)).fetchone()
        conn.execute("UPDATE veiculos SET status='DISPONIVEL' WHERE id=%s", (item["veiculo_id"],))
        return jsonable(row)


def publish_outbox():
    while True:
        try:
            conn = pika.BlockingConnection(pika.URLParameters(settings.rabbitmq_url)); channel = conn.channel()
            channel.exchange_declare(exchange="siglog.events", exchange_type="topic", durable=True)
            while True:
                with transaction() as db:
                    rows = db.execute("SELECT * FROM outbox_events WHERE publicado=false ORDER BY criado_em LIMIT 50 FOR UPDATE SKIP LOCKED").fetchall()
                    for row in rows:
                        channel.basic_publish(exchange="siglog.events", routing_key=row["routing_key"], body=json.dumps(row["payload"], default=str), properties=pika.BasicProperties(content_type="application/json", delivery_mode=2))
                        db.execute("UPDATE outbox_events SET publicado=true WHERE id=%s", (row["id"],)); events_published.inc()
                time.sleep(2)
        except Exception as exc:
            log.warning("publisher indisponível; nova tentativa em 5s: %s", exc)
            time.sleep(5)


@app.on_event("startup")
def startup():
    if settings.publisher_enabled:
        threading.Thread(target=publish_outbox, daemon=True, name="outbox-publisher").start()
