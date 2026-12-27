import logging
import re
from datetime import datetime, timedelta, timezone
from difflib import get_close_matches

from intents import intent, is_stop, parse_address
from llm import understand
from replies import T, detect

IST = timezone(timedelta(hours=5, minutes=30))

DAYS = [(2, ["day after tomorrow", "parso", "परसों", "நாளை மறுநாள்"]),
        (1, ["tomorrow", "kal", "कल", "நாளை"]),
        (0, ["today", "aaj", "आज", "இன்று"])]
SLOTS = {"morning": ["morning", "subah", "सुबह", "காலை"],
         "afternoon": ["afternoon", "dopahar", "दोपहर", "மதியம்"],
         "evening": ["evening", "shaam", "शाम", "மாலை"]}
YES = ["yes", "haan", "correct", "ok", "okay",
       "sahi", "हाँ", "हां", "सही", "ஆம்", "சரி"]
NO = ["no", "not", "nahi", "नहीं", "இல்லை"]
ALIASES = {"y": "yes", "ya": "yes", "yup": "yes", "yess": "yes", "yeah": "yes", "haa": "haan",
           "ha": "haan", "hnji": "haan", "n": "no", "mngl": "mangalvar", "mangal": "mangalvar", "sun": "sunday", "budh": "budhvar",
           "kl": "kal", "tmrw": "tomorrow", "tmr": "tomorrow", "mrng": "morning",
           "mrg": "morning", "eve": "evening", "hn": "haan", "han": "haan"}
FUZZY = ["subah", "shaam", "dopahar", "parso", "morning", "afternoon", "evening",
         "tomorrow", "today", "saturday", "monday", "tuesday",
         "wednesday", "thursday", "friday", "sunday", "mangalvar", "somvar", "budhvar", "guruvar",
         "shukravar", "shanivar", "ravivar"]
WEEKDAYS = [["monday", "mon", "somvar", "सोमवार"], ["tuesday", "tue", "mangalvar", "मंगलवार"],
            ["wednesday", "wed", "budhvar", "बुधवार"], [
                "thursday", "thu", "guruvar", "गुरुवार"],
            ["friday", "fri", "shukravar", "शुक्रवार"], [
                "saturday", "sat", "shanivar", "शनिवार"],
            ["sunday", "sund", "ravivar", "रविवार"]]
NEW_ADDRESS = re.compile(
    r"\b(new|nya|naya|change|badal\w*|update|wrong|galat|dusr\w*|doosr\w*|another|other|different)\b.{0,12}?\b(add|adr+es+|addres+|pata)\b"
    r"|\b(add|adr+es+|addres+|pata)\b.{0,12}?\b(change|badal\w*|update)\b"
    r"|दूसरे पते|दूसरा पता|नया पता|पता बदल|புதிய முகவரி", re.I)
NEW_NUMBER = re.compile(
    r"\b(new|nya|naya|dusr\w*|doosr\w*|another|other|alternate|change)\s+(contact|mobile|phone|number)\b"
    r"|\b(contact|mobile|phone|number)\s+(no\.?\s+)?(change|badal\w*|update|doon|dun|du|dena|deta)\b"
    r"|दूसरा नंबर|नंबर बदल|வேறு எண்", re.I)
DONE = {"reattempt": "done", "address": "done_address",
        "payment-mode": "done_prepaid", "rto": "done_rto"}


def has(text, words):
    return any(f" {w} " in text for w in words)


def fix(word):
    # "haaaaan" -> "han", "yesss" -> "yes"
    word = re.sub(r"([^\W\d_])\1{2,}", r"\1", word)
    if word in ALIASES:
        return ALIASES[word]
    if len(word) >= 4:
        match = get_close_matches(word, FUZZY, n=1, cutoff=0.8)
        if match:
            return match[0]
    return word


def clean(text):
    words = re.sub(r"[.,!?।]", " ", text.lower()).split()
    return " " + " ".join(fix(w) for w in words) + " "


def ask_to_confirm(conv, action, body, message):
    conv["pending"] = {"action": action, "body": body}
    conv["misses"] = 0
    return [message]


def too_late(text):
    """True if the customer asks for a date beyond the 3-day window."""
    days = re.search(r"(\d+)\s*(days?\b|din\b|दिन|நாள்|நாட்கள்)", text, re.I)
    if days and int(days.group(1)) > 3:
        return True
    return bool(re.search(r"bahar (hoon|hu|hun)|bhr (hoon|hu|hun)|out of (town|station)|next (week|month)|\bweeks?\b|agle (hafte|mahine)|हफ्ते|महीने|வாரம்|மாதம்",
                          text, re.I))


def later(conv, say):
    """Explain the 3-day window; hand over only if the customer keeps asking."""
    conv["pending"] = conv["day"] = None
    conv["late"] = conv.get("late", 0) + 1
    if conv["late"] >= 3:
        conv["closed"] = True
        return [say["human"]]
    return [say["later"]]


def serviceable(tms, pincode):
    if not re.fullmatch(r"[1-9]\d{5}", pincode):
        return False
    try:
        data = tms.check_pincode(pincode)
    except Exception as e:
        status = getattr(getattr(e, "response", None), "status_code", None)
        if status in (400, 404, 422):
            return False
        raise
    return data.get("valid") is not False and data.get("serviceable") is not False


def collect_address(conv, found, tms, say):
    address = conv.setdefault("address", {})
    pin = found.pop("pincode", None)
    address.update(found)
    conv["pending"] = None
    conv["misses"] = 0
    if pin:
        try:
            ok = serviceable(tms, pin)
        except Exception as e:
            logging.warning("pincode check failed: %s", type(e).__name__)
            ok = True          # the TMS still rejects bad pincodes at write time
        if not ok:
            address.pop("pincode", None)
            return [say["bad_pin"]]
        address["pincode"] = pin
    missing = [k for k in ("line1", "landmark", "pincode")
               if not address.get(k)]
    if missing:
        labels = {"line1": "house number/area",
                  "landmark": "landmark", "pincode": "pincode"}
        return [say["need_address"].format(missing=", ".join(labels[k] for k in missing))]
    body = {**address, "city": conv["city"]}
    text = f"{address['line1']}, {address['landmark']}, {conv['city']} - {address['pincode']}"
    return ask_to_confirm(conv, "address", body, say["confirm_address"].format(address=text))


def commit(conv, pending, tms, say):
    """The only place a confirmed action is written to the TMS."""
    try:
        tms.write(conv["awb"], pending["action"],
                  pending["body"], conv["ndr_id"])
    except Exception as e:
        logging.warning("write failed: %s", type(e).__name__)
        return [say["fail"]]
    conv["closed"] = True
    conv["done"], conv["pending"] = pending["action"], None
    return [say[DONE[pending["action"]]]]


def handle(conv, text, tms):
    t = clean(text)
    conv["lang"] = detect(text, t, conv.get("lang", "en"))
    say = T[conv["lang"]]

    # STOP is honoured even after the chat is closed
    if is_stop(text):
        tms.write(conv["awb"], "opt-out", {}, conv["ndr_id"])
        conv["closed"] = True
        conv["pending"] = None
        return [say["stop"]]
    if conv["closed"]:
        # after a booking or address update the customer may still change things
        done = conv.get("done")
        wants_day = done == "address" and any(has(t, w) for _, w in DAYS)
        if not (done in ("reattempt", "address") and (NEW_ADDRESS.search(text) or wants_day)):
            return []
        conv["closed"] = False

    kind = intent(text)
    if kind == "abuse":                      # close politely, never write
        conv["closed"] = True
        conv["pending"] = None
        return [say["abuse"]]
    if kind == "promise":
        conv["pending"] = None
        return [say["no_promise"]]

    pending = conv["pending"]
    address_bits = parse_address(text)
    if NEW_NUMBER.search(text) and not address_bits.get("pincode"):
        conv["pending"] = None
        replies = [say["no_number"]]
        if NEW_ADDRESS.search(text):
            conv["address"] = {}
            replies.append(say["need_address"].format(
                missing="house number/area, landmark, pincode"))
        return replies
    if pending and has(t, YES) and not has(t, NO) and not address_bits.get("pincode"):
        return commit(conv, pending, tms, say)

    if address_bits.get("pincode") or address_bits.get("line1"):
        return collect_address(conv, address_bits, tms, say)
    if NEW_ADDRESS.search(text):
        conv["pending"], conv["address"] = None, {}
        return [say["need_address"].format(missing="house number/area, landmark, pincode")]
    if kind == "prepaid":
        return ask_to_confirm(conv, "payment-mode", {"mode": "prepaid"}, say["confirm_prepaid"])
    if kind == "rto":
        return ask_to_confirm(conv, "rto", {"reason": "Customer declined the order"},
                              say["confirm_rto"])
    if kind == "offtopic":
        return [say["offtopic"]]
    if "address" in conv and address_bits.get("landmark"):
        return collect_address(conv, address_bits, tms, say)

    day = next((d for d, words in DAYS if has(t, words)), None)
    slot = next((s for s, words in SLOTS.items() if has(t, words)), None)
    if day is None:
        weekday = next((i for i, words in enumerate(
            WEEKDAYS) if has(t, words)), None)
        if weekday is not None:
            offset = (weekday - datetime.now(IST).weekday()) % 7
            if offset > 3:
                return later(conv, say)
            day = offset
    if day is None and too_late(text):
        return later(conv, say)
    if (day is None or slot is None) and len(t.split()) > 1:
        found = understand(text)
        day = found.get("day") if day is None else day
        slot = slot or found.get("slot")
        # still needs a "yes"
        if day is None and found.get("intent") == "cancel":
            return ask_to_confirm(conv, "rto", {"reason": "Customer declined the order"},
                                  say["confirm_rto"])
        if day is None and found.get("intent") == "away":
            return later(conv, say)

    if day is None and not slot and pending and not has(t, NO):
        # any other wording: the LLM judges it; one stray letter is never enough
        answer = understand(text).get(
            "confirm") if len(t.strip()) > 1 else None
        if answer == "yes":
            return commit(conv, pending, tms, say)
        if answer == "no":
            conv["pending"] = None
            return [say["ask"]]
        conv["misses"] = conv.get("misses", 0) + 1
        if conv["misses"] >= 3:
            conv["closed"] = True             # ops takes over
            return [say["human"]]
        return [say["yesno"]]                 # keep the pending action
    conv["pending"] = None
    if day is None and not slot:
        conv["misses"] = conv.get("misses", 0) + 1
        if conv["misses"] >= 3:
            conv["closed"] = True             # ops takes over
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
    body = {"date": date.isoformat(), "slot": slot,
            "note": "Confirmed by customer"}
    return ask_to_confirm(conv, "reattempt", body,
                          say["confirm"].format(date=f"{date:%d/%m}", slot=say["slots"][slot]))
