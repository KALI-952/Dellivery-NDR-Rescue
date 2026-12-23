# Discovery Note: Dellivery NDR Rescue

## Users
- Ops head: wants to see how many shipments are rescued and at what cost.
- NDR desk (40 people): monitors chats and takes over.
- Customers: reply in English, Hinglish, Hindi or Tamil.
- Brands: pay for every return.

## Today's process
The desk calls customers from a spreadsheet. It reaches about 35%,
often after the shipment is already marked for return.

## Success metrics
- RTO rate on pilot brands: 31% to below 24%
- Re-attempt success: above 70%
- Median time to resolve: under 2 hours
- First contact: within 30 minutes of the failed attempt
- Cost per rescued shipment: target Rs 10 or less

## Scope
Web chat, four languages, reschedule, address fix, prepaid switch,
return confirmation, one reminder, TMS write-back, ops console.

## Out of scope
Real WhatsApp, voice calls, refunds, discounts, free delivery.

## Risks and mitigation
- Double booking: idempotency keys and a status check.
- Personal data reaching the LLM: mask it first.
- Wrong date or address: confirm before writing.
- TMS failures: retries with backoff.
- Missed webhooks: polling.