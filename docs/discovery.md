# Discovery note: Dellivery NDR Rescue

## Users
- **NDR desk (40 people, Gurugram; lead Fatima):** watches chats, takes over hard ones.
- **Ops head (Ritu):** needs rescue numbers and cost per rescue.
- **Customers:** Hinglish, Tamil, Hindi script or English; some angry.
- **TMS engineer (Karan):** owns the API. **Brands:** pay for each return.

## Today's process
The desk calls from a spreadsheet, reaches about 35%, usually after the parcel is marked for return. About 18% of COD shipments fail first time; each return costs ₹150–200.

## Success metrics (4 weeks, pilot brands)
| Metric | Target |
|---|---|
| RTO rate | 31% → below 24% |
| Re-attempt success | above 70% |
| Median time to resolve | under 2 hours |
| Contact after failed attempt | within 30 minutes |
| Cost per rescued shipment | ₹10 or less |

## Scope
Web chat in four languages; reschedule, address fix, prepaid switch, return; confirmation before writing; one reminder then handoff; STOP; console with takeover.

**Not in this pilot:** real WhatsApp, voice calls, refunds or discounts, other languages, multiple server instances, per-brand settings.

## Constraints from the kick-off
30 requests a minute per key; random 500s; webhook drops events, so poll; re-attempts today to 3 days ahead, no Sundays; no customer numbers or addresses in third-party AI logs.

## Trade-offs
- Rules and templates first, LLM only for unclear timing: predictable and cheap, but less flexible.
- Polling over webhooks: slower but reliable.

## Risks
| Risk | Mitigation |
|---|---|
| Double booking after a lost response | Same idempotency key on retries |
| Wrong reschedule | Confirm date and slot; timeline shows who confirmed |
| Personal data reaching the LLM | Local filter; rule-based, so can miss cases |
| Desk overload from handoffs | Track handoff rate daily |

## Week 1 of a real rollout
Contact rate, reply rate, time to first contact, handoff rate, wrong-reschedule complaints, STOP rate, and re-attempt success against the desk's calls on a comparable group.