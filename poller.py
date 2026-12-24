"""Background job: pick up new NDRs from the TMS and send due reminders."""
import logging, os, threading

import db
import service
from tms_client import TMSClient

log = logging.getLogger("poller")

def poll_once(api_key, limit):
    """Contacts up to `limit` new NDRs. Safe to run again: each NDR is contacted once."""
    owner, started = db.digest(api_key), 0
    for ndr in TMSClient(api_key).list_ndr("open"):
        if started >= limit:
            break
        if db.already_contacted(owner, ndr["ndr_id"]):
            continue
        try:
            service.open_conversation(ndr, api_key)
            started += 1
        except Exception as e:                 # one bad record must not stop the rest
            log.warning("could not open %s: %s", ndr.get("ndr_id"), type(e).__name__)
    return started

def _run(stop):
    every = int(os.getenv("POLL_SECONDS", "300"))
    limit = int(os.getenv("POLL_LIMIT", "20"))
    minutes = int(os.getenv("REMINDER_MINUTES", "120"))
    while not stop.is_set():
        try:
            service.follow_up(minutes)
            poll_once(os.environ["TMS_KEY"], limit)
        except Exception as e:                 # try again on the next round
            log.warning("poll failed: %s", type(e).__name__)
        stop.wait(every)

def start():
    stop = threading.Event()
    threading.Thread(target=_run, args=(stop,), daemon=True).start()
    return stop