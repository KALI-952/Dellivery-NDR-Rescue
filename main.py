import os, uuid

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agent import handle
from replies import T
from tms_client import TMSClient

load_dotenv()
app = FastAPI()
conversations = {}   # in memory for now; database comes next

GREETING = {"ADDRESS_ISSUE": "hello_address", "CUSTOMER_REFUSED": "hello_refused",
            "COD_NOT_READY": "hello_cod"}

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
    ndr = found[0]
    lang = ndr["customer"].get("preferred_language")
    lang = lang if lang in T else "en"
    cid = str(uuid.uuid4())
    conversations[cid] = {"awb": req.awb, "ndr_id": ndr["ndr_id"],
                          "city": ndr["address"]["city"], "lang": lang,
                          "tms": tms, "pending": None, "closed": False}
    text = T[lang][GREETING.get(ndr["reason_code"], "hello")]
    return {"conversation_id": cid, "messages": [{"text": text}]}

@app.post("/api/eval/conversations/{cid}/messages")
def message(cid: str, req: Message):
    check_enabled()
    conv = conversations.get(cid)
    if not conv:
        raise HTTPException(404)
    replies = handle(conv, req.text, conv["tms"])
    return {"conversation_id": cid, "messages": [{"text": r} for r in replies]}