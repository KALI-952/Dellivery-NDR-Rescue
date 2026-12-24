"""Connects the agent to the database. agent.py stays free of storage code."""
import logging, re, threading, time, uuid
from collections import defaultdict

import db
from agent import handle
from intents import is_stop, parse_address
from llm import is_sensitive
from replies import T
from tms_client import TMSClient

GREETING = {"ADDRESS_ISSUE": "hello_address", "CUSTOMER_REFUSED": "hello_refused",
            "COD_NOT_READY": "hello_cod"}
_locks = defaultdict(threading.Lock)     # one message at a time per conversation

def mask(text):
    """Nothing with a phone number or address is ever stored in the timeline."""
    found = parse_address(text)
    if is_sensitive(text) or found.get("line1"):
        return "[hidden: address or number]"
    return re.sub(r"\d{4,}", "[number]", text)

def record(conv, cid, sender, text):
    """Real text goes to the encrypted chat; only masked text goes to the timeline."""
    db.add_message(cid, sender, text)
    db.add_event(conv, cid, sender, mask(text))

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
            db.add_event(self.conv, self.cid, "write_failed", f"{action}: {type(e).__name__}")
            raise
        db.add_event(self.conv, self.cid, "tms_write", action)
        return result

def start(awb, api_key):
    data = TMSClient(api_key)._request("GET", "/v1/ndr", params={"awb": awb})
    found = next(v for v in data.values() if isinstance(v, list))
    return open_conversation(found[0], api_key) if found else None

def open_conversation(ndr, api_key):
    lang = ndr["customer"].get("preferred_language")
    lang = lang if lang in T else "en"
    cid = str(uuid.uuid4())
    conv = {"awb": ndr["awb"], "ndr_id": ndr["ndr_id"], "city": ndr["address"]["city"],
            "lang": lang, "api_key": api_key, "owner": db.digest(api_key),
            "phone_hash": db.digest(ndr["customer"]["phone"]),
            "pending": None, "closed": False}
    opted_out = db.is_opted_out(conv["owner"], conv["phone_hash"])
    conv["closed"] = opted_out
    db.save_conversation(cid, conv)
    db.add_followup(cid, conv["owner"], conv["ndr_id"], int(time.time()),
                    "finished" if opted_out else "waiting")
    if opted_out:
        db.add_event(conv, cid, "skipped", "customer opted out earlier")
        return cid, []
    text = T[lang][GREETING.get(ndr["reason_code"], "hello")]
    db.add_event(conv, cid, "started", ndr["reason_code"])
    record(conv, cid, "agent", text)
    return cid, [text]

def follow_up(minutes, now=None):
    """One reminder after silence; if still silent, hand over to the ops team."""
    now = int(now or time.time())
    for cid, stage in db.overdue(now - minutes * 60):
        with _locks[cid]:
            conv = db.load_conversation(cid)
            if conv["closed"] or conv.get("human") or db.is_opted_out(conv["owner"], conv["phone_hash"]):
                db.finish_followup(cid)
            elif stage == "waiting" and db.move_followup(cid, "waiting", "reminded", now):
                record(conv, cid, "reminder", T[conv["lang"]]["reminder"])
            elif stage == "reminded" and db.move_followup(cid, "reminded", "finished", now):
                conv["closed"] = True
                db.save_conversation(cid, conv)
                db.add_event(conv, cid, "handoff", "no reply after reminder")

def reply(cid, text):
    with _locks[cid]:
        conv = db.load_conversation(cid)
        if conv is None:
            return None
        record(conv, cid, "customer", text)
        db.finish_followup(cid)           # they replied: no reminder needed
        was_closed = conv["closed"]
        if is_stop(text):                 # remember first, even if the TMS is down
            db.add_opt_out(conv["owner"], conv["phone_hash"])
        if conv.get("human") and not is_stop(text):
            return []                     # a person is handling this chat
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
            record(conv, cid, "agent", r)
        if conv["closed"] and not was_closed:
            db.add_event(conv, cid, "closed")
        return replies

def take_over(cid):
    with _locks[cid]:
        conv = db.load_conversation(cid)
        conv["human"], conv["pending"] = True, None
        db.save_conversation(cid, conv)
        db.finish_followup(cid)
        db.add_event(conv, cid, "takeover")

def send_as_human(cid, text):
    """False if the bot is still in charge or the customer has opted out."""
    with _locks[cid]:
        conv = db.load_conversation(cid)
        if not conv.get("human") or db.is_opted_out(conv["owner"], conv["phone_hash"]):
            return False
        record(conv, cid, "human", text)
        return True