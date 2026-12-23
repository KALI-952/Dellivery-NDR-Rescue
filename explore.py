import os
import httpx
from dotenv import load_dotenv

load_dotenv()
BASE = "https://d2fx6o52qv8n2b.cloudfront.net"
H = {"Authorization": f"Bearer {os.environ['TMS_KEY']}"}

r = httpx.get(f"{BASE}/v1/ndr", headers=H, timeout=30,
              params={"status": "open", "page": 1, "per_page": 3})
print(r.status_code, r.text)
