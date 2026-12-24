# Dellivery NDR Rescue

An agent that contacts customers after a failed cash-on-delivery attempt, fixes the problem in chat (English, Hindi, Hinglish, Tamil) and writes the result to the TMS.

**Live:** https://dellivery-ndr-rescue-vewq.onrender.com (`/console`, `/docs`)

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