"""Offline tests: no network, no LLM, a temporary database."""
import service
import poller
import main
import db
import agent
from fastapi.testclient import TestClient
import os
import tempfile

os.environ.update(APP_SECRET="test", EVAL_HOOKS="1", OPS_TOKEN="ops", TMS_KEY="k",
                  DATABASE_URL=f"sqlite:///{tempfile.mkdtemp()}/test.db")


writes = []


class FakeTMS:
    def __init__(self, key): pass

    def _request(self, *args, **kwargs):
        return {"events": [{"awb": "A1", "ndr_id": "N1", "reason_code": "CUSTOMER_NOT_REACHABLE",
                            "address": {"city": "Pune"},
                            "customer": {"phone": "9000000001", "preferred_language": "en"}}]}

    def write(self, awb, action, body, ref):
        writes.append(action)

    def list_ndr(self, status="open"):
        yield {"awb": "A2", "ndr_id": "N2", "reason_code": "CUSTOMER_REFUSED",
               "address": {"city": "Pune"},
               "customer": {"phone": "9000000002", "preferred_language": "hi"}}

    def check_pincode(self, pin):
        return {"valid": True, "serviceable": True}


service.TMSClient = poller.TMSClient = FakeTMS
agent.understand = lambda text: {}
client = TestClient(main.app)


def start():
    return client.post("/api/eval/conversations",
                       json={"awb": "A1", "tms_api_key": "k"}).json()


def say(cid, text):
    return client.post(f"/api/eval/conversations/{cid}/messages", json={"text": text}).json()


def history():
    return client.get("/api/shipments/A1/timeline", headers={"x-ops-token": "ops"}).json()


def test_reschedule_timeline_privacy_and_opt_out():
    cid = start()["conversation_id"]
    say(cid, "call me on 9876543210")
    say(cid, "tomorrow morning")
    say(cid, "yes")
    # repeat must not write again
    say(cid, "yes")
    if writes == []:                                  # tomorrow is a Sunday
        say(cid, "day after tomorrow morning")
        say(cid, "yes")
    assert writes == ["reattempt"]
    assert "9876543210" not in str(history())
    assert any(e["kind"] == "tms_write" for e in history())
    say(cid, "STOP")
    assert start()["messages"] == []                  # opt-out survives


def test_security():
    assert client.get("/api/shipments/A1/timeline").status_code == 401
    assert say("missing", "hi")["detail"] == "Conversation not found"


def test_poll_once_then_one_reminder_then_handoff():
    assert poller.poll_once("k", 5) == 1
    assert poller.poll_once("k", 5) == 0              # never contacted twice
    later = 2_000_000_000
    for step in range(4):
        service.follow_up(120, now=later + step * 7300)
    kinds = [e["kind"] for e in db.timeline(db.digest("k"), "A2")]
    assert kinds.count("reminder") == 1 and kinds.count("handoff") == 1


def test_console_takeover_and_chat():
    head = {"x-ops-token": "ops"}
    cid = start_as("9000000003")
    assert client.get("/api/ops/overview").status_code == 401
    assert client.post(
        f"/api/ops/{cid}/send", json={"text": "hi"}, headers=head).status_code == 409
    assert client.post(f"/api/ops/{cid}/takeover",
                       headers=head).status_code == 200
    assert say(cid, "tomorrow morning")["messages"] == []
    client.post(f"/api/ops/{cid}/send",
                json={"text": "I will help"}, headers=head)
    assert client.get(f"/api/chat/{cid}").json()[-1]["sender"] == "human"
    assert client.get("/api/ops/overview",
                      headers=head).json()["metrics"]["contacted"] >= 1
    assert client.get("/chat").status_code == 200


def start_as(phone):
    original = FakeTMS._request
    FakeTMS._request = lambda self, *a, **k: {"events": [{
        "awb": "A3", "ndr_id": "N3", "reason_code": "CUSTOMER_NOT_REACHABLE",
        "address": {"city": "Pune"}, "customer": {"phone": phone, "preferred_language": "en"}}]}
    try:
        return client.post("/api/eval/conversations",
                           json={"awb": "A3", "tms_api_key": "k"}).json()["conversation_id"]
    finally:
        FakeTMS._request = original
