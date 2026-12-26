import service
import poller
import ops
import db
from pydantic import BaseModel, Field
from fastapi.responses import RedirectResponse
from fastapi import FastAPI, Header, HTTPException
import hmac
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv()                      # must run before db.py reads DATABASE_URL


if not os.getenv("APP_SECRET"):
    raise RuntimeError("Set APP_SECRET in .env or in the hosting dashboard")


@asynccontextmanager
async def lifespan(app):
    stop = poller.start() if os.getenv("POLL_ENABLED") == "1" else None
    yield
    if stop:
        stop.set()

app = FastAPI(title="Dellivery NDR Rescue", lifespan=lifespan)

app.include_router(ops.router)


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/console")


class Start(BaseModel):
    awb: str = Field(min_length=1, max_length=64)
    tms_api_key: str = Field(min_length=1, max_length=200)


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


def check_enabled():
    if os.getenv("EVAL_HOOKS") != "1":
        raise HTTPException(404)


def wrap(cid, replies):
    return {"conversation_id": cid, "messages": [{"text": r} for r in replies]}


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/eval/conversations")
def start(req: Start):
    check_enabled()
    result = service.start(req.awb, req.tms_api_key)
    if result is None:
        raise HTTPException(404, "NDR not found")
    return wrap(*result)


@app.post("/api/eval/conversations/{cid}/messages")
def message(cid: str, req: Message):
    check_enabled()
    replies = service.reply(cid, req.text)
    if replies is None:
        raise HTTPException(404, "Conversation not found")
    return wrap(cid, replies)


@app.get("/api/shipments/{awb}/timeline")
def shipment_timeline(awb: str, x_ops_token: str = Header(default="")):
    token = os.getenv("OPS_TOKEN", "")
    if not token or not hmac.compare_digest(x_ops_token.encode(), token.encode()):
        raise HTTPException(401)
    key = os.getenv("TMS_KEY", "")
    return db.timeline(db.digest(key), awb)
