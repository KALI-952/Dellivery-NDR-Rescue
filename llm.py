import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone
import httpx

log = logging.getLogger("llm")
IST = timezone(timedelta(hours=5, minutes=30))
ADDRESS = re.compile(
    r"\b(flat|house|plot|road|street|nagar|colony|sector|lane|park|extension|"
    r"apartments?|near|landmark|address|pin|pincode|pata|paas|ghar number)\b"
    r"|पता|पिन|के पास|முகவரி|பின்", re.I)


def is_sensitive(text):
    return len(re.findall(r"\d", text)) >= 4 or bool(ADDRESS.search(text))


def understand(text):
    """Returns {'day', 'slot', 'intent'}; {} if the LLM is unavailable."""
    key = os.getenv("LLM_API_KEY")
    if not key or is_sensitive(text):
        return {}
    today = datetime.now(IST).strftime("%A %d %B %Y")
    system = (
        f"Today is {today} (India). A customer replies about a failed delivery in English, "
        "Hindi, Hinglish or Tamil, often with spelling shortcuts. Reply only with JSON: "
        '{"day": 0|1|2|3|null, "slot": "morning"|"afternoon"|"evening"|null, '
        '"intent": "cancel"|"away"|null, "confirm": "yes"|"no"|null}. day is days from today. '
        "confirm: yes or no only if the message clearly agrees or refuses, in any "
        "spelling or slang; otherwise null. "
        "cancel: they do not want the order any more. "
        "away: they cannot receive it within the next 3 days. Use null if unsure.")
    try:
        r = httpx.post(
            f"{os.environ['LLM_BASE_URL']}/chat/completions",
            headers={"Authorization": f"Bearer {key}"}, timeout=8,
            json={"model": os.environ["LLM_MODEL"], "temperature": 0,
                  "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": system},
                               {"role": "user", "content": text[:500]}]})
        r.raise_for_status()
        data = json.loads(r.json()["choices"][0]["message"]["content"])
        day, slot, intent = data.get("day"), data.get(
            "slot"), data.get("intent")
        return {"day": day if type(day) is int and 0 <= day <= 3 else None,
                "slot": slot if slot in ("morning", "afternoon", "evening") else None,
                "intent": intent if intent in ("cancel", "away") else None,
                "confirm": data.get("confirm") if data.get("confirm") in ("yes", "no") else None}
    except Exception as e:
        # never log the message
        log.warning("LLM failed: %s", type(e).__name__)
        return {}
