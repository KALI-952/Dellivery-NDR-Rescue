import hashlib
import json
import time
import threading
from collections import defaultdict, deque
import httpx

BASE = "https://d2fx6o52qv8n2b.cloudfront.net"

_calls = defaultdict(deque)   # recent request times, per API key
_lock = threading.Lock()


def _wait_for_slot(key):
    while True:
        with _lock:
            q, now = _calls[key], time.monotonic()
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) < 28:            # limit is 30, keep a margin
                q.append(now)
                return
            wait = 60 - (now - q[0])
        time.sleep(wait + 0.1)


class TMSClient:
    def __init__(self, api_key, http=None):
        self.key = api_key
        self.http = http or httpx.Client(base_url=BASE, timeout=15)

    def _request(self, method, path, tries=6, **kw):
        headers = {"Authorization": f"Bearer {self.key}",
                   **kw.pop("headers", {})}
        for attempt in range(tries):
            _wait_for_slot(self.key)
            delay = min(2 ** attempt, 10)          # backoff: 1, 2, 4, 8, 10
            try:
                r = self.http.request(method, path, headers=headers, **kw)
            except httpx.TransportError:           # timeout or lost response
                r = None
            if r is not None:
                if r.status_code == 429:
                    delay = int(r.headers.get("Retry-After", delay))
                elif r.status_code < 500:
                    r.raise_for_status()           # other 4xx: do not retry
                    return r.json()
            if attempt < tries - 1:
                time.sleep(delay)
        raise RuntimeError(f"TMS failed: {method} {path}")

    def list_ndr(self, status="open"):
        page = 1
        while page:                                # pagination
            data = self._request("GET", "/v1/ndr",
                                 params={"status": status, "page": page, "per_page": 50})
            yield from next(v for v in data.values() if isinstance(v, list))
            page = data.get("next_page")

    def get_shipment(self, awb):
        return self._request("GET", f"/v1/shipments/{awb}")

    def check_pincode(self, pincode):
        return self._request("GET", f"/v1/pincodes/{pincode}")

    def write(self, awb, action, body, ref):
        # action: reattempt, address, payment-mode, rto, opt-out
        raw = json.dumps([awb, action, body, ref], sort_keys=True)
        idem = hashlib.sha256(raw.encode()).hexdigest()
        return self._request("POST", f"/v1/shipments/{awb}/{action}",
                             json=body, headers={"Idempotency-Key": idem})
