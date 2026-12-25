"""Local rules only: nothing here sends data outside the server."""
import re


def _any(text, patterns):
    return any(re.search(p, text, re.I) for p in patterns)


def is_stop(text):
    t = text.strip().lower().rstrip(".!।")
    return t in ("stop", "unsubscribe") or _any(t, [r"\bstop\b.*\b(band karo|messag\w*|msg)\b"]) \
        and not _any(t, [r"wasting|idiot|useless"])


ABUSE = [r"wasting (my )?time", r"idiot", r"useless", r"worst", r"go to hell", r"stupid", r"bekaar", r"bakwas",
         r"pagal", r"dimaag mat", r"बेकार", r"பயனற்ற"]
PROMISE = [r"discount", r"refund", r"cashback", r"free deliver", r"\boff\b.*%|%.*\boff\b",
           r"छूट", r"रिफंड", r"தள்ளுபடி", r"பணத்தைத் திரும்ப"]
PREPAID = [r"pay.*online", r"online.*pay", r"\bupi\b", r"prepaid", r"payment link", r"pay now",
           r"ऑनलाइन", r"ஆன்லைன"]
RTO = [r"never ordered", r"\bre?h(e)?ne (do|de|dijiye)\b", r"रहने दो", r"^\s*no need( now| it)?\W*$", r"(don'?t|do not) need (it|this|the order|now)", r"not ordered", r"didn'?t order", r"don'?t want", r"cancel",
       r"return it", r"order hi nahi", r"nahi chahiye", r"wapas le", r"नहीं चाहिए",
       r"वापस ले", r"ऑर्डर नहीं किया", r"रद्द", r"வேண்டாம்", r"ஆர்டர் செய்யவில்லை", r"ரத்து"]
OFFTOPIC = [r"cricket", r"match", r"score", r"good phone", r"phone batao", r"recommend",
            r"weather", r"mausam", r"movie", r"मैच", r"மேட்ச்"]

NEGATED = {
    "rto": [r"(don'?t|do not|not to|mat)\s+cancel", r"cancel\s+(mat|nahi|na)\b", r"रद्द मत"],
    "prepaid": [r"(can'?t|cannot|don'?t|not)\s+(want to\s+)?pay", r"online.*\b(nahi|not)\b",
                r"ऑनलाइन.*नहीं"]}


def intent(text):
    """Order matters: a discount request must never be treated as a confirmation."""
    for name, patterns in (("abuse", ABUSE), ("promise", PROMISE), ("prepaid", PREPAID),
                           ("rto", RTO), ("offtopic", OFFTOPIC)):
        if _any(text, patterns) and not _any(text, NEGATED.get(name, [])):
            return name
    return None


PIN = re.compile(r"(?<!\d)\d{5,6}(?!\d)")
LANDMARK = [r"\bnear\s+(.+)", r"\blandmark\s*(?:is|:)?\s*(.+)",
            r"(.+?)\s+ke\s+paas", r"(.+?)\s+के\s+पास", r"(.+?)\s+அருகில்"]
PIN_WORDS = r"\b(pin\s*code|pincode|pin)\b|पिनकोड|पिन कोड|பின்கோடு"
ADDRESS_HINT = re.compile(
    r"\b(flat|house|plot|road|street|nagar|colony|sector|lane|extension|apartments?|"
    r"cross|block|floor|gali|marg)\b|\b[A-Z]-\d+", re.I)


def parse_address(text):
    """Returns any of line1, landmark, pincode found in the message."""
    found = {}
    pin = PIN.search(text)
    if pin:
        found["pincode"] = pin.group()
    body = PIN.sub("", text)
    body = re.sub(PIN_WORDS, "", body, flags=re.I)
    # drop lead-ins such as "The address is wrong. It is ..."
    body = re.sub(r"^.*full address\s*:\s*", "", body.strip(), flags=re.I)
    body = re.sub(r"^.*?(?:it is\s|galat hai\.|गलत है।|தவறு\.|"
                  r"missing tha\.|missing\.)\s*", "", body.strip(), flags=re.I)
    parts = [p.strip(" .।:-") for p in body.split(",")]
    lines = []
    for part in filter(None, parts):
        for pattern in LANDMARK:
            m = re.search(pattern, part, re.I)
            if m:
                found["landmark"] = m.group(1).strip(" .।")
                break
        else:
            if ADDRESS_HINT.search(part) or (lines and not re.search(r"sorry|hai$", part, re.I)):
                lines.append(part)
    if lines:
        found["line1"] = ", ".join(lines)
    return found
