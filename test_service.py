"""Offline tests: no network, no LLM, a temporary database."""
import service
import main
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
        return {"events": [{"ndr_id": "N1", "reason_code": "CUSTOMER_NOT_REACHABLE",
                            "address": {"city": "Pune"},
                            "customer": {"phone": "9000000001", "preferred_language": "en"}}]}

    def write(self, awb, action, body, ref):
        writes.append(action)

    def check_pincode(self, pin):
        return {"valid": True, "serviceable": True}


service.TMSClient = FakeTMS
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
