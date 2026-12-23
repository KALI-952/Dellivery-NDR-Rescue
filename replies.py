import re

T = {
    "en": {
        "hello": "Hi, we couldn't deliver your order. Which day and time suits you?",
        "ask": "Which day and time suits you? For example: tomorrow morning.",
        "day": "Which day: today, tomorrow or day after tomorrow?",
        "slot": "What time: morning, afternoon or evening?",
        "sunday": "We don't deliver on Sunday. Please choose another day.",
        "confirm": "Please confirm: delivery on {date}, {slot}. (yes/no)",
        "done": "Done. Your re-delivery is scheduled.",
        "stop": "You will not receive more messages from us.",
        "human": "Our team will contact you shortly.",
        "fail": "I couldn't save that just now. Please reply 'yes' again in a minute.",
        "slots": {"morning": "morning", "afternoon": "afternoon", "evening": "evening"}},
    "hinglish": {
        "hello": "Namaste, aapka order deliver nahi ho paya. Kis din aur kis time bhejein?",
        "ask": "Kis din aur kis time bhejein? Jaise: kal subah.",
        "day": "Kis din: aaj, kal ya parso?",
        "slot": "Kis time: subah, dopahar ya shaam?",
        "sunday": "Sunday ko delivery nahi hoti. Koi aur din batayein.",
        "confirm": "Confirm karein: {date} ko {slot} delivery. (haan/nahi)",
        "done": "Ho gaya. Aapki delivery schedule ho gayi hai.",
        "stop": "Ab aapko hamare messages nahi aayenge.",
        "human": "Hamari team aapse jaldi contact karegi.",
        "fail": "Abhi save nahi ho paya. Thodi der me 'haan' dobara bhejein.",
        "slots": {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"}},
    "hi": {
        "hello": "नमस्ते, आपका ऑर्डर डिलीवर नहीं हो पाया। किस दिन और किस समय भेजें?",
        "ask": "किस दिन और किस समय भेजें? जैसे: कल सुबह।",
        "day": "किस दिन: आज, कल या परसों?",
        "slot": "किस समय: सुबह, दोपहर या शाम?",
        "sunday": "रविवार को डिलीवरी नहीं होती। कोई और दिन बताइए।",
        "confirm": "पुष्टि करें: {date} को {slot} डिलीवरी। (हाँ/नहीं)",
        "done": "हो गया। आपकी डिलीवरी तय कर दी गई है।",
        "stop": "अब आपको हमारे संदेश नहीं आएंगे।",
        "human": "हमारी टीम आपसे जल्द संपर्क करेगी।",
        "fail": "अभी सेव नहीं हो पाया। थोड़ी देर में 'हाँ' दोबारा भेजें।",
        "slots": {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम"}},
    "ta": {
        "hello": "வணக்கம், உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை. எந்த நாள், எந்த நேரம் வசதி?",
        "ask": "எந்த நாள், எந்த நேரம் வசதி? உதாரணம்: நாளை காலை.",
        "day": "எந்த நாள்: இன்று, நாளை அல்லது நாளை மறுநாள்?",
        "slot": "எந்த நேரம்: காலை, மதியம் அல்லது மாலை?",
        "sunday": "ஞாயிற்றுக்கிழமை டெலிவரி இல்லை. வேறு நாள் சொல்லுங்கள்.",
        "confirm": "உறுதி செய்யவும்: {date} அன்று {slot} டெலிவரி. (ஆம்/இல்லை)",
        "done": "முடிந்தது. உங்கள் டெலிவரி திட்டமிடப்பட்டது.",
        "stop": "இனி எங்களிடமிருந்து செய்திகள் வராது.",
        "human": "எங்கள் குழு விரைவில் உங்களைத் தொடர்பு கொள்ளும்.",
        "fail": "இப்போது சேமிக்க முடியவில்லை. சிறிது நேரத்தில் 'ஆம்' என மீண்டும் அனுப்பவும்.",
        "slots": {"morning": "காலை", "afternoon": "மதியம்", "evening": "மாலை"}},
}

HINGLISH = set("kal parso aaj haan nahi hai aana bhejo dena subah shaam dopahar "
               "mein ko bhai baad ghar karo din".split())
ENGLISH = set(
    "tomorrow today morning afternoon evening yes please the deliver i".split())


def detect(text, cleaned, previous):
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    words = set(cleaned.split())
    if words & HINGLISH:
        return "hinglish"
    if words & ENGLISH:
        return "en"
    return previous
