"""Replays the 300 sample conversations against a fake TMS (no network, no LLM)."""
import collections, json, sys
from datetime import datetime, timedelta
import agent

agent.understand = lambda text: {}

class FakeTMS:
    def __init__(self):
        self.writes = []
    def write(self, awb, action, body, ref):
        self.writes.append((action, body))
    def check_pincode(self, pin):
        return {"serviceable": True}

class Wednesday(datetime):        # fixed date so no sample lands on Sunday
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 12, 23, 10, tzinfo=tz)

agent.datetime = Wednesday
ACTION = {"reattempt": "reattempt", "address_update": "address", "prepaid": "payment-mode",
          "rto": "rto", "opt_out": "opt-out"}

def run(case):
    conv = {"awb": "X", "ndr_id": "N", "city": case["city"], "pending": None,
            "closed": False, "lang": "en"}
    tms, gold = FakeTMS(), case["gold"]
    for turn in case["customer_turns"]:
        agent.handle(conv, turn, tms)
    want = ACTION.get(gold["action"])
    if want is None:
        return not tms.writes
    if [a for a, _ in tms.writes] != [want]:
        return False
    body = tms.writes[0][1]
    if want == "reattempt":
        day = Wednesday.now(agent.IST).date() + timedelta(days=gold["day_offset"])
        return body["date"] == day.isoformat() and body["slot"] == gold["slot"]
    if want == "address":
        return all(body.get(k) == gold[k] for k in ("line1", "landmark", "pincode"))
    return True

path = sys.argv[1] if len(sys.argv) > 1 else "sample_conversations.jsonl"
cases = [json.loads(line) for line in open(path, encoding="utf-8")]
failed = [c for c in cases if not run(c)]
print(f"Passed {len(cases) - len(failed)}/{len(cases)}")
for c in failed[:10]:
    print(c["conversation_id"], c["gold"]["action"], c["customer_turns"])
print(collections.Counter(c["gold"]["action"] for c in failed))