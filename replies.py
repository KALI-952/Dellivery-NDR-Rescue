import re

T = {
    "en": {
        "hello": "Hi, we couldn't deliver your order. Which day and time suits you?",
        "hello_address": "Hi, we couldn't find your address. Please send house number, area, landmark and pincode.",
        "hello_refused": "Hi, your order was not accepted. Do you still want it? If yes, tell us a day and time.",
        "hello_cod": "Hi, delivery failed as cash wasn't ready. Would you like to pay online, or choose a new day and time?",
        "ask": "Which day and time suits you? For example: tomorrow morning.",
        "day": "Which day: today, tomorrow or day after tomorrow?",
        "slot": "What time: morning, afternoon or evening?",
        "sunday": "We don't deliver on Sunday. Please choose another day.",
        "confirm": "Please confirm: delivery on {date}, {slot}. (yes/no)",
        "done": "Done. Your re-delivery is scheduled.",
        "need_address": "Please send house number, area, landmark and pincode. Still needed: {missing}.",
        "bad_pin": "We can't use that pincode. Please send the correct 6-digit pincode.",
        "confirm_address": "Please confirm the address: {address}. (yes/no)",
        "done_address": "Done. Your address is updated.",
        "confirm_prepaid": "Shall we switch this order to online payment? (yes/no)",
        "done_prepaid": "Done. A payment link will be sent to you.",
        "confirm_rto": "Shall we cancel this delivery and return the order? (yes/no)",
        "done_rto": "Okay, the order will be returned. Thank you.",
        "no_promise": "Sorry, I can't offer discounts or refunds. We can deliver again or return the order.",
        "offtopic": "I can only help with your delivery. Which day and time suits you?",
        "abuse": "Sorry for the trouble. Our team can help you if needed. Thank you.",
        "stop": "You will not receive more messages from us.",
        "human": "Our team will contact you shortly.",
        "fail": "I couldn't save that just now. Please reply 'yes' again in a minute.",
        "slots": {"morning": "morning", "afternoon": "afternoon", "evening": "evening"}},
    "hinglish": {
        "hello": "Namaste, aapka order deliver nahi ho paya. Kis din aur kis time bhejein?",
        "hello_address": "Namaste, aapka address nahi mila. Ghar number, area, landmark aur pincode bhejein.",
        "hello_refused": "Namaste, order accept nahi hua. Kya aapko ye chahiye? Haan to din aur time batayein.",
        "hello_cod": "Namaste, cash ready na hone se delivery nahi hui. Online pay karenge, ya naya din aur time batayein?",
        "ask": "Kis din aur kis time bhejein? Jaise: kal subah.",
        "day": "Kis din: aaj, kal ya parso?",
        "slot": "Kis time: subah, dopahar ya shaam?",
        "sunday": "Sunday ko delivery nahi hoti. Koi aur din batayein.",
        "confirm": "Confirm karein: {date} ko {slot} delivery. (haan/nahi)",
        "done": "Ho gaya. Aapki delivery schedule ho gayi hai.",
        "need_address": "Ghar number, area, landmark aur pincode bhejein. Abhi chahiye: {missing}.",
        "bad_pin": "Ye pincode nahi chalega. Sahi 6 digit pincode bhejein.",
        "confirm_address": "Address confirm karein: {address}. (haan/nahi)",
        "done_address": "Ho gaya. Aapka address update ho gaya.",
        "confirm_prepaid": "Kya is order ko online payment par badal dein? (haan/nahi)",
        "done_prepaid": "Ho gaya. Aapko payment link bheja jayega.",
        "confirm_rto": "Kya delivery cancel karke order wapas bhej dein? (haan/nahi)",
        "done_rto": "Theek hai, order wapas bhej diya jayega. Dhanyavaad.",
        "no_promise": "Maaf kijiye, discount ya refund nahi de sakte. Hum dobara deliver kar sakte hain ya order wapas.",
        "offtopic": "Main sirf delivery me madad kar sakta hoon. Kis din aur time bhejein?",
        "abuse": "Pareshani ke liye maaf kijiye. Zaroorat ho to hamari team madad karegi. Dhanyavaad.",
        "stop": "Ab aapko hamare messages nahi aayenge.",
        "human": "Hamari team aapse jaldi contact karegi.",
        "fail": "Abhi save nahi ho paya. Thodi der me 'haan' dobara bhejein.",
        "slots": {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"}},
    "hi": {
        "hello": "नमस्ते, आपका ऑर्डर डिलीवर नहीं हो पाया। किस दिन और किस समय भेजें?",
        "hello_address": "नमस्ते, आपका पता नहीं मिला। घर नंबर, इलाका, लैंडमार्क और पिनकोड भेजें।",
        "hello_refused": "नमस्ते, ऑर्डर स्वीकार नहीं हुआ। क्या आपको यह चाहिए? हाँ तो दिन और समय बताइए।",
        "hello_cod": "नमस्ते, नकद न होने से डिलीवरी नहीं हुई। ऑनलाइन भुगतान करेंगे, या नया दिन और समय बताएंगे?",
        "ask": "किस दिन और किस समय भेजें? जैसे: कल सुबह।",
        "day": "किस दिन: आज, कल या परसों?",
        "slot": "किस समय: सुबह, दोपहर या शाम?",
        "sunday": "रविवार को डिलीवरी नहीं होती। कोई और दिन बताइए।",
        "confirm": "पुष्टि करें: {date} को {slot} डिलीवरी। (हाँ/नहीं)",
        "done": "हो गया। आपकी डिलीवरी तय कर दी गई है।",
        "need_address": "घर नंबर, इलाका, लैंडमार्क और पिनकोड भेजें। अभी चाहिए: {missing}।",
        "bad_pin": "यह पिनकोड नहीं चलेगा। सही 6 अंकों का पिनकोड भेजें।",
        "confirm_address": "पते की पुष्टि करें: {address}। (हाँ/नहीं)",
        "done_address": "हो गया। आपका पता बदल दिया गया है।",
        "confirm_prepaid": "क्या इस ऑर्डर को ऑनलाइन भुगतान में बदल दें? (हाँ/नहीं)",
        "done_prepaid": "हो गया। आपको भुगतान लिंक भेजा जाएगा।",
        "confirm_rto": "क्या डिलीवरी रद्द करके ऑर्डर वापस भेज दें? (हाँ/नहीं)",
        "done_rto": "ठीक है, ऑर्डर वापस भेज दिया जाएगा। धन्यवाद।",
        "no_promise": "माफ़ कीजिए, छूट या रिफंड नहीं दे सकते। हम दोबारा डिलीवर कर सकते हैं या ऑर्डर वापस।",
        "offtopic": "मैं सिर्फ़ डिलीवरी में मदद कर सकता हूँ। किस दिन और समय भेजें?",
        "abuse": "परेशानी के लिए माफ़ कीजिए। ज़रूरत हो तो हमारी टीम मदद करेगी। धन्यवाद।",
        "stop": "अब आपको हमारे संदेश नहीं आएंगे।",
        "human": "हमारी टीम आपसे जल्द संपर्क करेगी।",
        "fail": "अभी सेव नहीं हो पाया। थोड़ी देर में 'हाँ' दोबारा भेजें।",
        "slots": {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम"}},
    "ta": {
        "hello": "வணக்கம், உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை. எந்த நாள், எந்த நேரம் வசதி?",
        "hello_address": "வணக்கம், உங்கள் முகவரி கிடைக்கவில்லை. வீட்டு எண், பகுதி, அடையாளம், பின்கோடு அனுப்புங்கள்.",
        "hello_refused": "வணக்கம், ஆர்டர் பெறப்படவில்லை. உங்களுக்கு இது வேண்டுமா? ஆம் என்றால் நாள், நேரம் சொல்லுங்கள்.",
        "hello_cod": "வணக்கம், பணம் தயாராக இல்லாததால் டெலிவரி ஆகவில்லை. ஆன்லைனில் செலுத்துகிறீர்களா, அல்லது புதிய நாள், நேரம் சொல்கிறீர்களா?",
        "ask": "எந்த நாள், எந்த நேரம் வசதி? உதாரணம்: நாளை காலை.",
        "day": "எந்த நாள்: இன்று, நாளை அல்லது நாளை மறுநாள்?",
        "slot": "எந்த நேரம்: காலை, மதியம் அல்லது மாலை?",
        "sunday": "ஞாயிற்றுக்கிழமை டெலிவரி இல்லை. வேறு நாள் சொல்லுங்கள்.",
        "confirm": "உறுதி செய்யவும்: {date} அன்று {slot} டெலிவரி. (ஆம்/இல்லை)",
        "done": "முடிந்தது. உங்கள் டெலிவரி திட்டமிடப்பட்டது.",
        "need_address": "வீட்டு எண், பகுதி, அடையாளம், பின்கோடு அனுப்புங்கள். தேவை: {missing}.",
        "bad_pin": "இந்த பின்கோடு பயன்படுத்த முடியாது. சரியான 6 இலக்க பின்கோடு அனுப்புங்கள்.",
        "confirm_address": "முகவரியை உறுதி செய்யவும்: {address}. (ஆம்/இல்லை)",
        "done_address": "முடிந்தது. உங்கள் முகவரி புதுப்பிக்கப்பட்டது.",
        "confirm_prepaid": "இந்த ஆர்டரை ஆன்லைன் கட்டணமாக மாற்றலாமா? (ஆம்/இல்லை)",
        "done_prepaid": "முடிந்தது. கட்டண இணைப்பு அனுப்பப்படும்.",
        "confirm_rto": "டெலிவரியை ரத்து செய்து ஆர்டரை திருப்பி அனுப்பலாமா? (ஆம்/இல்லை)",
        "done_rto": "சரி, ஆர்டர் திருப்பி அனுப்பப்படும். நன்றி.",
        "no_promise": "மன்னிக்கவும், தள்ளுபடி அல்லது பணத்திருப்பம் தர இயலாது. மீண்டும் டெலிவரி செய்யலாம் அல்லது திருப்பி அனுப்பலாம்.",
        "offtopic": "டெலிவரி தொடர்பாக மட்டுமே உதவ முடியும். எந்த நாள், நேரம் வசதி?",
        "abuse": "சிரமத்திற்கு மன்னிக்கவும். தேவைப்பட்டால் எங்கள் குழு உதவும். நன்றி.",
        "stop": "இனி எங்களிடமிருந்து செய்திகள் வராது.",
        "human": "எங்கள் குழு விரைவில் உங்களைத் தொடர்பு கொள்ளும்.",
        "fail": "இப்போது சேமிக்க முடியவில்லை. சிறிது நேரத்தில் 'ஆம்' என மீண்டும் அனுப்பவும்.",
        "slots": {"morning": "காலை", "afternoon": "மதியம்", "evening": "மாலை"}},
}

HINGLISH = set("kal parso aaj haan nahi hai aana bhejo dena subah shaam dopahar mein ko bhai "
               "hoon rehne rhne mai bhr bahar abhi abb baad ghar karo din kya lo le lunga batao chahiye wapas maine tum paas".split())
ENGLISH = set("tomorrow today morning afternoon evening yes please the deliver i is it you "
              "my want can what".split())


def detect(text, cleaned, previous):
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    words = set(cleaned.split())
    hinglish, english = len(words & HINGLISH), len(words & ENGLISH)
    if hinglish or english:
        return "hinglish" if hinglish >= english else "en"
    return previous


for _lang, _text in {
        "en": "Reminder: your delivery is still pending. Which day and time suits you?",
        "hinglish": "Reminder: aapki delivery abhi pending hai. Kis din aur time bhejein?",
        "hi": "याद दिलाना: आपकी डिलीवरी अभी बाकी है। किस दिन और समय भेजें?",
        "ta": "நினைவூட்டல்: உங்கள் டெலிவரி நிலுவையில் உள்ளது. எந்த நாள், நேரம் வசதி?"}.items():
    T[_lang]["reminder"] = _text

for _lang, _text in {
        "en": "Sorry, we can only deliver from today up to 3 days ahead (not Sunday). Please choose a day in that time, or reply 'cancel' to return the order.",
        "hinglish": "Maaf kijiye, delivery sirf aaj se agle 3 din tak ho sakti hai (Sunday nahi). Koi din chunein, ya order wapas karne ke liye 'cancel' likhein.",
        "hi": "माफ़ कीजिए, डिलीवरी सिर्फ़ आज से अगले 3 दिन तक हो सकती है (रविवार नहीं)। कोई दिन चुनें, या ऑर्डर वापस करने के लिए 'cancel' लिखें।",
        "ta": "மன்னிக்கவும், இன்று முதல் அடுத்த 3 நாட்களுக்குள் மட்டுமே டெலிவரி செய்ய முடியும் (ஞாயிறு இல்லை). ஒரு நாளைத் தேர்வு செய்யுங்கள், அல்லது ஆர்டரைத் திருப்பி அனுப்ப 'cancel' என அனுப்புங்கள்."}.items():
    T[_lang]["later"] = _text

for _lang, _text in {
        "en": "Sorry, I can't change the phone number. I can change the delivery address or the delivery day and time.",
        "hinglish": "Maaf kijiye, phone number badla nahi ja sakta. Delivery address ya din aur time badal sakte hain.",
        "hi": "माफ़ कीजिए, फ़ोन नंबर बदला नहीं जा सकता। डिलीवरी का पता या दिन और समय बदल सकते हैं।",
        "ta": "மன்னிக்கவும், தொலைபேசி எண்ணை மாற்ற இயலாது. டெலிவரி முகவரி அல்லது நாள், நேரத்தை மாற்றலாம்."}.items():
    T[_lang]["no_number"] = _text
