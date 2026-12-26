# Dellivery NDR Rescue

An agent that contacts customers after a failed cash-on-delivery attempt, fixes the problem in chat (English, Hindi, Hinglish, Tamil) and writes the result to the TMS.

**Live:** https://dellivery-ndr-rescue-vewq.onrender.com (`/console`, `/docs`)

## Test login
Console: https://dellivery-ndr-rescue-vewq.onrender.com/console
Demo ops token: `demo-be48d6f2e5e6`
It only opens mock sandbox data. Sign in, choose a shipment (or type an AWB and click Start chat), then open the customer link.
The free server may take about a minute to wake.

## Feature status
| Requirement | Status |
|---|---|
| M1 Discovery note (`docs/discovery.md`) | Done |
| M2 TMS client: retries, backoff, rate limit, pagination, idempotency | Done; automated tests use a fake TMS |
| M3 Conversation agent, four languages, one reminder | Done; unusual wording can be missed |
| M4 Write-back and timeline | Done |
| M5 Ops console, takeover, metrics | Done |
| M6 Masking, no promises, STOP | Done; masking is rule-based |
| G1 Eval on 300 samples, cost estimate | Partial: offline, without the LLM; cost not measured |
| G2 Per-brand config | Not built |
| Bonus: pincode check, Hindi and Tamil script replies | Done |
| Bonus: voice call | Not built |

## AI usage log
- **Build assistant:** Claude was used for planning, wrote most of the code, tests and documents, and helped debug.
- **My work:** setup, applying the code, configuration, deployment, testing the live app and reporting failures (for example weekday names and address changes).
- **Inside the product:** `openai/gpt-oss-20b` on Groq reads day, time, cancel or away from unclear messages. It does not write replies or call the TMS itself.

## How it works
TMS poller → conversation → rules (LLM only for unclear day/time) → customer confirms → idempotent TMS write → timeline → ops console

| File | Job |
|---|---|
| `agent.py`, `intents.py`, `replies.py` | Conversation logic and templates |
| `llm.py` | Reads day and time from free text |
| `tms_client.py` | Retries, backoff, rate limit, pagination, idempotency keys |
| `service.py`, `db.py` | Storage, timeline, reminder, takeover |
| `poller.py`, `ops.py`, `static/` | Polling, console, web chat |

## Run
Copy `.env.example` to `.env` and fill it in.
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app
```

`.env` settings: `APP_SECRET`, `OPS_TOKEN`, `TMS_KEY`, `EVAL_HOOKS=1`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `DATABASE_URL` (production), `POLL_ENABLED`, `POLL_SECONDS`, `POLL_LIMIT`, `REMINDER_MINUTES`.

## Test
```
pytest test_service.py
python test_samples.py sample_conversations.jsonl
```
The samples (from the pilot pack) pass 300/300 offline with a fake TMS and no LLM. The rules were written while looking at these samples, so this is **not** a measure of accuracy on unseen conversations.

## Safety
- Nothing is written without the customer's confirmation (STOP acts at once).
- Messages that look like they hold a phone number or address are not sent to the LLM.
- Replies are fixed templates, so no refund or discount can be promised.
- Chat text and state are encrypted; the timeline is masked.

## Estimated LLM cost per rescued shipment
Assumptions: 4 LLM calls per conversation, 200 input and 200 output tokens each, $0.10 / $0.50 per million tokens (upper range of published Groq prices found), ₹90 per dollar, 1 rescue per 4 contacts. Result: about **₹0.2**. It excludes hosting, messaging channel fees and ops time, and is not measured.

## Known limits
- Single server instance only.
- Address detection and masking are rule-based and can miss unusual formats; names are not masked.
- Free-form wording for return or prepaid requests may not be recognised.
- `POLL_LIMIT` caps new contacts per round.
- A free Render service sleeps without traffic.