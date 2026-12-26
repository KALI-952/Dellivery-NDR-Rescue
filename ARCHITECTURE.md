# Architecture

```mermaid
flowchart LR
  TMS[(Mock TMS)] -->|poll open NDRs| P[poller.py]
  P --> S[service.py]
  C[Customer web chat] --> API[FastAPI: main.py, ops.py]
  E[Eval hooks] --> API
  O[Ops console] --> API
  API --> S
  S --> A[agent.py: rules]
  A -.unclear text, filtered.-> L[Groq LLM]
  A -->|confirmed writes, idempotency key| T[tms_client.py]
  T --> TMS
  S --> D[(Postgres)]
```

## Data model
| Table | Holds |
|---|---|
| `conversations` | id, AWB, encrypted state (pending action, language, API key) |
| `messages` | encrypted chat text per conversation |
| `events` | masked timeline per shipment |
| `followups` | NDR id, waiting time, reminder stage |
| `opt_outs` | hashed phone per TMS key |

## Conversation flow
Message → STOP / abuse / promise checks → address, prepaid, return or date → confirmation → TMS write → timeline. After repeated confusion the chat goes to a person.

## Trade-offs
- **Rules before LLM:** predictable, cheap, works if the LLM is down; misses unusual phrasing.
- **Templates for replies:** cannot invent refunds or dates; sounds less natural.
- **Polling, not webhooks:** the TMS drops webhooks; contact is slightly slower.
- **One server instance:** locks are in memory. Scaling needs database locking or a queue.
- **Capped polling (`POLL_LIMIT`):** protects the rate limit; a large backlog clears slowly.

## Next
Per-user logins, per-brand settings, stronger personal-data detection, a queue for several instances.
