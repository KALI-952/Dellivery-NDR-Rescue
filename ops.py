"""Ops console and customer web chat."""
import hmac
import os
import statistics
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import db
import service

router = APIRouter()
RESCUE = ("reattempt", "address", "payment-mode")


class Text(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


def ops_only(x_ops_token: str = Header(default="")):
    token = os.getenv("OPS_TOKEN", "")
    if not token or not hmac.compare_digest(x_ops_token.encode(), token.encode()):
        raise HTTPException(401)


def owner():
    return db.digest(os.getenv("TMS_KEY", ""))


def summarise():
    rows = {}
    for e in db.all_events(owner()):
        r = rows.setdefault(e["conversation_id"], {"id": e["conversation_id"], "awb": e["awb"],
                            "status": "open", "start": e["at"], "minutes": None, "replied": False})
        kind, detail = e["kind"], e["detail"]
        if kind == "customer":
            r["replied"] = True
        elif kind == "tms_write":
            r["status"] = ("rescued" if detail in RESCUE else
                           "rto" if detail == "rto" else "opted_out")
            seconds = datetime.fromisoformat(
                e["at"]) - datetime.fromisoformat(r["start"])
            r["minutes"] = round(seconds.total_seconds() / 60, 1)
        elif kind == "takeover":
            r["status"] = "human"
        elif kind == "skipped":
            r["status"] = "skipped"
        elif kind in ("handoff", "closed", "write_failed") and r["status"] == "open":
            r["status"] = "closed" if kind == "closed" else "needs_attention"
    return list(rows.values())


@router.get("/api/ops/overview", dependencies=[Depends(ops_only)])
def overview(status: str = "", awb: str = ""):
    rows = summarise()
    contacted = [r for r in rows if r["status"] != "skipped"]
    rescued = sum(r["status"] == "rescued" for r in contacted)
    times = [r["minutes"]
             for r in contacted if r["status"] in ("rescued", "rto")]
    metrics = {"contacted": len(contacted), "replied": sum(r["replied"] for r in contacted),
               "resolved": len(times),
               "rescued_pct": round(100 * rescued / len(contacted), 1) if contacted else 0,
               "median_minutes": statistics.median(times) if times else None}

    def matches(r):
        if status == "replied":
            return r["replied"] and r["status"] != "skipped"
        if status == "resolved":
            return r["status"] in ("rescued", "rto")
        return not status or r["status"] == status
    shown = [r for r in rows if matches(r) and awb in r["awb"]]
    return {"metrics": metrics, "conversations": shown[::-1][:200]}


@router.post("/api/ops/start/{awb}", dependencies=[Depends(ops_only)])
def start(awb: str):
    result = service.start(awb, os.getenv("TMS_KEY", ""))
    if result is None:
        raise HTTPException(404, "NDR not found")
    return {"id": result[0]}


def owned(cid):
    conv = db.load_conversation(cid)
    if not conv or conv["owner"] != owner():
        raise HTTPException(404)


@router.post("/api/ops/{cid}/takeover", dependencies=[Depends(ops_only)])
def takeover(cid: str):
    owned(cid)
    service.take_over(cid)
    return {"ok": True}


@router.post("/api/ops/{cid}/send", dependencies=[Depends(ops_only)])
def send(cid: str, body: Text):
    owned(cid)
    if not service.send_as_human(cid, body.text):
        raise HTTPException(
            409, "Take over first (or the customer has opted out)")
    return {"ok": True}


@router.post("/api/ops/reset")
def reset(x_admin_token: str = Header(default="")):
    """Works only while ADMIN_TOKEN is set. The demo ops token cannot do this."""
    token = os.getenv("ADMIN_TOKEN", "")
    if not token or not hmac.compare_digest(x_admin_token.encode(), token.encode()):
        raise HTTPException(401)
    db.reset_all()
    return {"cleared": True}

# Customer side: the random conversation id works as the private chat link.


@router.get("/api/chat/{cid}")
def history(cid: str):
    return db.chat(cid)


@router.post("/api/chat/{cid}")
def customer_says(cid: str, body: Text):
    if service.reply(cid, body.text) is None:
        raise HTTPException(404)
    return db.chat(cid)


@router.get("/console", include_in_schema=False)
@router.get("/chat", include_in_schema=False)
def page():
    return FileResponse(Path(__file__).parent / "static" / "index.html")
