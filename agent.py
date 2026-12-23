import re
from datetime import datetime, timedelta, timezone
from llm import understand
import logging
from replies import T, detect

IST = timezone(timedelta(hours=5, minutes=30))

DAYS = [(2, ["day after tomorrow", "parso", "परसों", "நாளை மறுநாள்"]),
        (1, ["tomorrow", "kal", "कल", "நாளை"]),
        (0, ["today", "aaj", "आज", "இன்று"])]
SLOTS = {"morning": ["morning", "subah", "सुबह", "காலை"],
         "afternoon": ["afternoon", "dopahar", "दोपहर", "மதியம்"],
         "evening": ["evening", "shaam", "शाम", "மாலை"]}
YES = ["yes", "haan", "correct", "ok", "sahi", "हाँ", "सही", "ஆம்", "சரி"]
NO = ["no", "not", "nahi", "नहीं", "இல்லை"]


def has(text, words):
    return any(f" {w} " in text for w in words)


def clean(text):
    return " " + " ".join(re.sub(r"[.,!?।]", " ", text.lower()).split()) + " "


def handle(conv, text, tms):
    t = clean(text)
    conv["lang"] = detect(text, t, conv.get("lang", "en"))
    say = T[conv["lang"]]

    # STOP is honoured even after the chat is closed
    if t.strip() == "stop" or ("stop" in t and "band karo" in t):
        tms.write(conv["awb"], "opt-out", {}, conv["ndr_id"])
        conv["closed"] = True
        return [say["stop"]]
    if conv["closed"]:
        return []

    confirming = conv["pending"] and has(t, YES) and not has(t, NO)
    if confirming:
        try:
            tms.write(conv["awb"], "reattempt",
                      conv["pending"], conv["ndr_id"])
        except Exception as e:
            logging.warning("write failed: %s", type(e).__name__)
            return [say["fail"]]
        conv["closed"] = True
        return [say["done"]]

    day = next((d for d, words in DAYS if has(t, words)), None)
    slot = next((s for s, words in SLOTS.items() if has(t, words)), None)
    if (day is None or slot is None) and len(t.split()) > 1:
        found = understand(text)
        day = found.get("day") if day is None else day
        slot = slot or found.get("slot")

    conv["pending"] = None
    if day is None and not slot:
        conv["misses"] = conv.get("misses", 0) + 1
        if conv["misses"] >= 3:
            conv["closed"] = True      # ops takes over
            return [say["human"]]
        return [say["ask"]]

    conv["misses"] = 0
    if day is not None:
        conv["day"] = day
    if slot:
        conv["slot"] = slot
    day, slot = conv.get("day"), conv.get("slot")
    if day is None:
        return [say["day"]]
    if not slot:
        return [say["slot"]]

    date = datetime.now(IST).date() + timedelta(days=day)
    if date.weekday() == 6:
        conv["day"] = None
        return [say["sunday"]]
    conv["pending"] = {"date": date.isoformat(), "slot": slot,
                       "note": "Confirmed by customer"}
    return [say["confirm"].format(date=f"{date:%d/%m}", slot=say["slots"][slot])]
