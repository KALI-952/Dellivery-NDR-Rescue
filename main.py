import os
import uuid
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from agent import handle
from tms_client import TMSClient
from replies import T

load_dotenv()
app = FastAPI()
conversations = {}   # in memory for now; database comes later


class Start(BaseModel):
    awb: str
    tms_api_key: str


class Message(BaseModel):
    text: str


def check_enabled():
    if os.getenv("EVAL_HOOKS") != "1":
        raise HTTPException(404)


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/eval/conversations")
def start(req: Start):
    check_enabled()
    tms = TMSClient(req.tms_api_key)
    data = tms._request("GET", "/v1/ndr", params={"awb": req.awb})
    found = next(v for v in data.values() if isinstance(v, list))
    if not found:
        raise HTTPException(404, "NDR not found")
    cid = str(uuid.uuid4())
    conversations[cid] = {"awb": req.awb, "ndr_id": found[0]["ndr_id"],
                          "tms": tms, "pending": None, "closed": False}
    text = lang = found[0]["customer"].get("preferred_language")
    lang = lang if lang in T else "en"
    conversations[cid]["lang"] = lang
    text = T[lang]["hello"]
    return {"conversation_id": cid, "messages": [{"text": text}]}


@app.post("/api/eval/conversations/{cid}/messages")
def message(cid: str, req: Message):
    check_enabled()
    conv = conversations.get(cid)
    if not conv:
        raise HTTPException(404)
    replies = handle(conv, req.text, conv["tms"])
    return {"conversation_id": cid, "messages": [{"text": r} for r in replies]}
