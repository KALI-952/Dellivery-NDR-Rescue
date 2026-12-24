"""Connects the agent to the database. agent.py stays free of storage code."""
import logging
import re
import threading
import uuid
from collections import defaultdict

import db
from agent import handle
from intents import is_stop, parse_address
from llm import is_sensitive
from replies import T
from tms_client import TMSClient

GREETING = {"ADDRESS_ISSUE": "hello_address", "CUSTOMER_REFUSED": "hello_refused",
            "COD_NOT_READY": "hello_cod"}
# one message at a time per conversation
_locks = defaultdict(threading.Lock)


def mask(text):
    """Nothing with a phone number or address is ever stored in the timeline."""
    found = parse_address(text)
    if is_sensitive(text) or found.get("line1"):
        return "[hidden: address or number]"
    return re.sub(r"\d{4,}", "[number]", text)


class RecordingTMS:
    """Passes calls to the TMS and records every write on the timeline."""

    def __init__(self, tms, conv, cid):
        self.tms, self.conv, self.cid = tms, conv, cid

    def check_pincode(self, pincode):
        return self.tms.check_pincode(pincode)

    def write(self, awb, action, body, ref):
        try:
            result = self.tms.write(awb, action, body, ref)
        except Exception as e:
            db.add_event(self.conv, self.cid, "write_failed",
                         f"{action}: {type(e).__name__}")
            raise
        db.add_event(self.conv, self.cid, "tms_write", action)
        return result


def start(awb, api_key):
    tms = TMSClient(api_key)
    data = tms._request("GET", "/v1/ndr", params={"awb": awb})
    found = next(v for v in data.values() if isinstance(v, list))
    if not found:
        return None
    ndr = found[0]
    lang = ndr["customer"].get("preferred_language")
    lang = lang if lang in T else "en"
    cid = str(uuid.uuid4())
    conv = {"awb": awb, "ndr_id": ndr["ndr_id"], "city": ndr["address"]["city"],
            "lang": lang, "api_key": api_key, "owner": db.digest(api_key),
            "phone_hash": db.digest(ndr["customer"]["phone"]),
            "pending": None, "closed": False}
    if db.is_opted_out(conv["owner"], conv["phone_hash"]):
        conv["closed"] = True
        db.save_conversation(cid, conv)
        db.add_event(conv, cid, "skipped", "customer opted out earlier")
        return cid, []
    text = T[lang][GREETING.get(ndr["reason_code"], "hello")]
    db.save_conversation(cid, conv)
    db.add_event(conv, cid, "started", ndr["reason_code"])
    db.add_event(conv, cid, "agent", text)
    return cid, [text]


def reply(cid, text):
    with _locks[cid]:
        conv = db.load_conversation(cid)
        if conv is None:
            return None
        db.add_event(conv, cid, "customer", mask(text))
        was_closed = conv["closed"]
        if is_stop(text):                 # remember first, even if the TMS is down
            db.add_opt_out(conv["owner"], conv["phone_hash"])
        tms = RecordingTMS(TMSClient(conv["api_key"]), conv, cid)
        try:
            replies = handle(conv, text, tms)
        except Exception as e:
            logging.warning("handling failed: %s", type(e).__name__)
            replies = [T[conv["lang"]]["human"]]
            conv["closed"] = True
            db.add_event(conv, cid, "handoff", type(e).__name__)
        db.save_conversation(cid, conv)
        for r in replies:
            db.add_event(conv, cid, "agent", mask(r))
        if conv["closed"] and not was_closed:
            db.add_event(conv, cid, "closed")
        return replies
