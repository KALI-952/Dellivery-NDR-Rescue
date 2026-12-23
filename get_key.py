import httpx

BASE = "https://d2fx6o52qv8n2b.cloudfront.net"
r = httpx.post(f"{BASE}/v1/sandbox/tenants",
               json={"name": "my-team"}, timeout=30)
print(r.status_code, r.text)
