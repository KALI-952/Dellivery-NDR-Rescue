"""Persistence. SQLite on your laptop, Postgres in production (set DATABASE_URL)."""
import base64
import hashlib
import json
import os
from datetime import datetime, timezone

from cryptography.fernet import Fernet
from sqlalchemy import (Column, Integer, MetaData, String, Table, Text,
                        create_engine, insert, select, update)

url = os.getenv("DATABASE_URL", "sqlite:///ndr.db")
for prefix in ("postgresql://", "postgres://"):
    if url.startswith(prefix):
        url = "postgresql+psycopg://" + url[len(prefix):]
engine = create_engine(url, pool_pre_ping=True)
meta = MetaData()

conversations = Table("conversations", meta,
                      Column("id", String(36), primary_key=True),
                      Column("awb", String(64), index=True),
                      Column("state", Text))            # encrypted: holds the API key and address
events = Table("events", meta,
               Column("id", Integer, primary_key=True, autoincrement=True),
               Column("owner", String(64), index=True),
               Column("awb", String(64), index=True),
               Column("conversation_id", String(36)),
               Column("at", String(32)),
               Column("kind", String(32)),
               Column("detail", Text))           # always masked before it gets here
opt_outs = Table("opt_outs", meta,
                 Column("owner", String(64), primary_key=True),
                 Column("phone_hash", String(64), primary_key=True))
followups = Table("followups", meta,
                  Column("conversation_id", String(36), primary_key=True),
                  Column("owner", String(64), index=True),
                  Column("ndr_id", String(64), index=True),
                  Column("waiting_since", Integer),          # unix seconds
                  Column("stage", String(12), index=True))   # waiting, reminded, finished
messages = Table("messages", meta,
                 Column("id", Integer, primary_key=True, autoincrement=True),
                 Column("conversation_id", String(36), index=True),
                 Column("sender", String(12)),
                 Column("body", Text))                      # encrypted
meta.create_all(engine)


def digest(value):
    return hashlib.sha256(f"{os.environ['APP_SECRET']}:{value}".encode()).hexdigest()


def _cipher():
    key = hashlib.sha256(os.environ["APP_SECRET"].encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def save_conversation(cid, conv):
    state = _cipher().encrypt(json.dumps(conv).encode()).decode()
    with engine.begin() as c:
        done = c.execute(update(conversations).where(conversations.c.id == cid)
                         .values(state=state)).rowcount
        if not done:
            c.execute(insert(conversations).values(
                id=cid, awb=conv["awb"], state=state))


def load_conversation(cid):
    with engine.connect() as c:
        state = c.execute(select(conversations.c.state)
                          .where(conversations.c.id == cid)).scalar()
    return json.loads(_cipher().decrypt(state.encode())) if state else None


def add_event(conv, cid, kind, detail=""):
    with engine.begin() as c:
        c.execute(insert(events).values(
            owner=conv["owner"], awb=conv["awb"], conversation_id=cid, kind=kind,
            detail=detail, at=datetime.now(timezone.utc).isoformat(timespec="seconds")))


def timeline(owner, awb):
    query = (select(events.c.at, events.c.kind, events.c.detail, events.c.conversation_id)
             .where(events.c.owner == owner, events.c.awb == awb).order_by(events.c.id))
    with engine.connect() as c:
        return [dict(row._mapping) for row in c.execute(query)]


def is_opted_out(owner, phone_hash):
    with engine.connect() as c:
        return c.execute(select(opt_outs).where(
            opt_outs.c.owner == owner,
            opt_outs.c.phone_hash == phone_hash)).first() is not None


def add_opt_out(owner, phone_hash):
    if not is_opted_out(owner, phone_hash):
        with engine.begin() as c:
            c.execute(insert(opt_outs).values(
                owner=owner, phone_hash=phone_hash))


def add_followup(cid, owner, ndr_id, now, stage):
    with engine.begin() as c:
        c.execute(insert(followups).values(conversation_id=cid, owner=owner,
                  ndr_id=ndr_id, waiting_since=now, stage=stage))


def already_contacted(owner, ndr_id):
    with engine.connect() as c:
        return c.execute(select(followups).where(
            followups.c.owner == owner, followups.c.ndr_id == ndr_id)).first() is not None


def finish_followup(cid):
    with engine.begin() as c:
        c.execute(update(followups).where(followups.c.conversation_id == cid)
                  .values(stage="finished"))


def overdue(before):
    query = select(followups.c.conversation_id, followups.c.stage).where(
        followups.c.stage.in_(["waiting", "reminded"]), followups.c.waiting_since <= before)
    with engine.connect() as c:
        return [(r.conversation_id, r.stage) for r in c.execute(query)]


def move_followup(cid, old, new, now):
    """True only for the one caller that made the change, so nothing is sent twice."""
    with engine.begin() as c:
        return c.execute(update(followups).where(
            followups.c.conversation_id == cid, followups.c.stage == old)
            .values(stage=new, waiting_since=now)).rowcount == 1


def add_message(cid, sender, text):
    with engine.begin() as c:
        c.execute(insert(messages).values(conversation_id=cid, sender=sender,
                  body=_cipher().encrypt(text.encode()).decode()))


def chat(cid):
    query = select(messages.c.sender, messages.c.body).where(
        messages.c.conversation_id == cid).order_by(messages.c.id)
    with engine.connect() as c:
        return [{"sender": r.sender, "text": _cipher().decrypt(r.body.encode()).decode()}
                for r in c.execute(query)]


def all_events(owner):
    query = select(events.c.conversation_id, events.c.awb, events.c.kind, events.c.detail,
                   events.c.at).where(events.c.owner == owner).order_by(events.c.id)
    with engine.connect() as c:
        return [dict(r._mapping) for r in c.execute(query)]
