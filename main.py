"""
LumiDental - دستیار هوشمند دندانپزشکی (نسخه ۲.۰ ایران)
نوبت‌دهی هوشمند از متن فارسی + لیست نوبت‌ها
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import json
import os
import re
from datetime import datetime

# ============ تنظیمات کلینیک ============
CLINIC = {
    "name": "کلینیک دندانپزشکی دکتر احمدی",
    "phone": "021-88776655",
    "mobile": "09121234567",
    "address": "تهران، خیابان ولیعصر، پلاک ۱۲۳",
    "emergency": "115",
    "hours": {
        "شنبه تا چهارشنبه": "9:00 تا 21:00",
        "پنجشنبه": "9:00 تا 14:00",
        "جمعه": "تعطیل"
    },
    "services": [
        {"id": "checkup", "name": "معاینه و مشاوره", "price": "200,000 - 500,000 تومان"},
        {"id": "cleaning", "name": "جرم‌گیری", "price": "800,000 - 1,500,000 تومان"},
        {"id": "filling", "name": "ترمیم (پر کردن)", "price": "500,000 - 1,200,000 تومان"},
        {"id": "root_canal", "name": "عصب‌کشی", "price": "2,500,000 - 5,000,000 تومان"},
        {"id": "extraction", "name": "کشیدن دندان", "price": "500,000 - 2,000,000 تومان"},
        {"id": "implant", "name": "ایمپلنت", "price": "15,000,000 - 35,000,000 تومان"},
        {"id": "whitening", "name": "بلیچینگ (سفید کردن)", "price": "3,000,000 - 6,000,000 تومان"},
        {"id": "orthodontics", "name": "ارتودنسی", "price": "25,000,000 - 60,000,000 تومان"}
    ],
    "insurances": [
        "تأمین اجتماعی", "بیمه سلامت", "بیمه دانا",
        "بیمه ایران", "بیمه آسیا", "بیمه پاسارگاد"
    ]
}

# ============ دیکشنری خدمت‌ها برای استخراج خودکار ============
SERVICE_ALIASES = {
    "checkup": ["معاینه و مشاوره", "معاینه", "مشاوره", "چکاپ"],
    "cleaning": ["جرم‌گیری", "جرم گیری", "جرم", "بروساژ"],
    "filling": ["ترمیم (پر کردن)", "ترمیم", "پر کردن", "پوسیدگی", "پر"],
    "root_canal": ["عصب‌کشی", "عصب کشی", "عصب", "اندو"],
    "extraction": ["کشیدن دندان", "کشیدن", "عقل", "استخراج"],
    "implant": ["ایمپلنت", "کاشت دندان", "کاشت"],
    "whitening": ["بلیچینگ", "سفید کردن", "بلیچ"],
    "orthodontics": ["ارتودنسی", "براکت", "سیم"]
}

STOPWORDS = [
    "سلام", "درود", "لطفا", "لطفاً", "نوبت", "وقت", "می‌خواهم", "میخواهم",
    "رزرو", "برای", "با", "من", "به", "یک", "خواهم", "دارم", "هستم", "است"
]

PHONE_RE = re.compile(r"(09\d{9})")
BOOKINGS_FILE = "bookings.json"

KNOWLEDGE = {
    "emergency_signs": [
        "خونریزی شدید", "دندان کنده", "فک شکسته",
        "تورم شدید", "تب بالا", "مشکل تنفسی"
    ],
    "post_care": {
        "filling": [
            "تا ۲ ساعت غذا نخورید",
            "۲۴ ساعت از غذای خیلی داغ یا سرد پرهیز کنید",
            "اگر درد بیش از ۳ روز ادامه داشت، تماس بگیرید"
        ],
        "extraction": [
            "۳۰ دقیقه روی پنبه گاز بگیرید",
            "۲۴ ساعت دهان را نشویید",
            "۴۸ ساعت سیگار نکشید",
            "غذای نرم بخورید"
        ],
        "root_canal": [
            "آنتی‌بیوتیک را کامل مصرف کنید",
            "درد خفیف ۲-۳ روز طبیعی است",
            "حتماً روکش بگذارید"
        ]
    },
    "faq": {
        "pain": "ما از بهترین مواد بی‌حسی استفاده می‌کنیم. در طول درمان دردی احساس نمی‌کنید.",
        "children": "اولین ویزیت باید در سن ۱ سالگی یا با رویش اولین دندان باشد.",
        "pregnancy": "دندانپزشکی در بارداری امن است، بهترین زمان سه‌ماهه دوم است.",
        "implant_pain": "با بی‌حسی، درد بسیار کم است. بیشتر بیماران می‌گویند از کشیدن دندان راحت‌تر است."
    }
}

# ============ ساخت برنامه ============
app = FastAPI(title="LumiDental AI", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ مدل‌های درخواست ============
class MessageRequest(BaseModel):
    message: str
    session_id: str = "default"

class BookingRequest(BaseModel):
    name: str
    phone: str
    service: str

# ============ توابع کمکی ============
def detect_emergency(text):
    t = text.lower()
    return any(s in t for s in KNOWLEDGE["emergency_signs"])

def detect_intent(text):
    t = text.lower()
    if any(w in t for w in ["نوبت", "وقت", "رزرو", "appointment"]):
        return "booking"
    if any(w in t for w in ["بیمه", "insurance"]):
        return "insurance"
    if any(w in t for w in ["قیمت", "هزینه", "price", "چقدر"]):
        return "pricing"
    if any(w in t for w in ["مراقبت", "بعد از", "after"]):
        return "post_care"
    if any(w in t for w in ["ساعت", "ساعات", "hours", "کی باز"]):
        return "hours"
    if any(w in t for w in ["آدرس", "address", "کجا"]):
        return "address"
    return "general"

def get_services_list():
    lines = []
    for s in CLINIC["services"]:
        lines.append("• " + s["name"] + ": " + s["price"])
    return "\n".join(lines)

def get_insurances_list():
    return "، ".join(CLINIC["insurances"])

# ============ استخراج نوبت از متن آزاد ============
def extract_booking_info(text):
    work = text
    m = PHONE_RE.search(work)
    phone = m.group(1) if m else None
    if phone:
        work = work.replace(phone, " ")

    service_id = None
    pairs = []
    for sid, aliases in SERVICE_ALIASES.items():
        for a in aliases:
            pairs.append((a, sid))
    pairs.sort(key=lambda x: len(x[0]), reverse=True)

    for a, sid in pairs:
        if a in work:
            service_id = sid
            work = work.replace(a, " ")
            break

    for sw in STOPWORDS:
        work = work.replace(sw, " ")

    name = " ".join(work.split()).strip(" .،,:!?-()")
    name_valid = name if (name and any(c.isalpha() for c in name)) else None

    return {"phone": phone, "service_id": service_id, "name": name_valid}

def load_bookings():
    if os.path.exists(BOOKINGS_FILE):
        with open(BOOKINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_booking(name, phone, service_id):
    svc = None
    for s in CLINIC["services"]:
        if s["id"] == service_id:
            svc = s
            break
    booking = {
        "id": "BK-" + datetime.now().strftime("%Y%m%d%H%M%S"),
        "name": name,
        "phone": phone,
        "service_id": service_id,
        "service_name": svc["name"] if svc else service_id,
        "created_at": datetime.now().isoformat(),
        "status": "confirmed"
    }
    bs = load_bookings()
    bs.append(booking)
    with open(BOOKINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(bs, f, ensure_ascii=False, indent=2)
    return booking

# ============ Endpoints ============
@app.get("/")
async def root():
    return {"message": "LumiDental AI Agent v2", "clinic": CLINIC["name"], "status": "running"}

@app.get("/services")
async def services():
    return {"services": CLINIC["services"]}

@app.get("/insurances")
async def insurances():
    return {"insurances": CLINIC["insurances"]}

@app.get("/hours")
async def hours():
    return {"hours": CLINIC["hours"]}

@app.get("/bookings")
async def bookings():
    bs = load_bookings()
    return {"count": len(bs), "bookings": bs}

@app.post("/chat")
async def chat(request: MessageRequest):
    msg = request.message

    # ۱) اورژانس - اولویت مطلق
    if detect_emergency(msg):
        text = (
            "🚨 **وضعیت اورژانسی تشخیص داده شد!**\n\n"
            "فوراً با اورژانس تماس بگیرید: 📞 **" + CLINIC["emergency"] + "**\n\n"
            "اقدامات فوری:\n"
            "1. خونسردی خود را حفظ کنید\n"
            "2. اگر خونریزی دارید، با گاز استریل فشار دهید\n"
            "3. اگر دندان کنده شده، آن را در شیر نگه دارید\n"
            "4. فوراً به نزدیک‌ترین اورژانس مراجعه کنید\n\n"
            "⚠️ منتظر نوبت نمانید!"
        )
        return {"response": text}

    # ۲) آیا این پیام یک درخواست نوبت کامل است؟
    info = extract_booking_info(msg)

    if info["phone"] and info["service_id"] and info["name"]:
        bk = save_booking(info["name"], info["phone"], info["service_id"])
        text = (
            "✅ **نوبت شما با موفقیت ثبت شد!**\n\n"
            "📋 شماره نوبت: `" + bk["id"] + "`\n"
            "👤 نام: " + bk["name"] + "\n"
            "🦷 خدمت: " + bk["service_name"] + "\n"
            "📞 تلفن: " + bk["phone"] + "\n\n"
            "🕐 برای تعیین ساعت دقیق، کارشناس کلینیک با شما تماس می‌گیرد.\n"
            "📞 تلفن کلینیک: " + CLINIC["phone"] + "\n\n"
            "برای تغییر یا لغو، شماره نوبت بالا را نگه دارید."
        )
        return {"response": text}

    if info["phone"] and (not info["name"] or not info["service_id"]):
        missing = []
        if not info["name"]:
            missing.append("نام و نام خانوادگی")
        if not info["service_id"]:
            missing.append("خدمت مورد نظر (مثلاً عصب‌کشی)")
        text = "📞 شماره تلفن شما ثبت شد. لطفاً " + " و ".join(missing) + " را هم بنویسید تا نوبتتان کامل ثبت شود."
        return {"response": text}

    # ۳) ادامه منطق intent
    intent = detect_intent(msg)

    if intent == "booking":
        text = (
            "📅 **برای رزرو نوبت**\n\n"
            "کافیست در یک پیام بنویسید: **نام + شماره موبایل + خدمت**\n"
            "مثال: `علی رضایی 09121234567 عصب کشی`\n\n"
            "خدمات ما:\n" + get_services_list() + "\n\n"
            "یا با تلفن تماس بگیرید: 📞 " + CLINIC["phone"]
        )
        return {"response": text}

    if intent == "insurance":
        text = (
            "💳 **بیمه‌های تحت پوشش ما:**\n\n" + get_insurances_list() + "\n\n"
            "📋 برای استفاده از بیمه: کارت بیمه را همراه بیاورید. "
            "برای بیمه تکمیلی، معرفی‌نامه آنلاین لازم است.\n"
            "برای اطلاعات دقیق، نام بیمه و خدمت را بفرمایید."
        )
        return {"response": text}

    if intent == "pricing":
        text = (
            "💰 **تعرفه خدمات:**\n\n" + get_services_list() + "\n\n"
            "⚠️ قیمت‌ها حدودی است و پس از معاینه، قیمت نهایی مشخص می‌شود.\n"
            "📞 مشاوره رایگان: " + CLINIC["phone"]
        )
        return {"response": text}

    if intent == "post_care":
        txt = ""
        for tr, ins in KNOWLEDGE["post_care"].items():
            txt += "\n**" + tr + ":**\n"
            for i in ins:
                txt += "• " + i + "\n"
        text = "🏥 **مراقبت بعد از درمان:**" + txt + "\nاگر سؤال خاصی دارید، نوع درمان را بفرمایید."
        return {"response": text}

    if intent == "hours":
        h = "\n".join(["• " + k + ": " + v for k, v in CLINIC["hours"].items()])
        text = (
            "🕐 **ساعات کاری کلینیک:**\n" + h + "\n\n"
            "📍 " + CLINIC["address"] + "\n📞 " + CLINIC["phone"]
        )
        return {"response": text}

    if intent == "address":
        h = "\n".join(["• " + k + ": " + v for k, v in CLINIC["hours"].items()])
        text = (
            "📍 **آدرس:** " + CLINIC["address"] + "\n"
            "📞 " + CLINIC["phone"] + " | 📱 " + CLINIC["mobile"] + "\n\n"
            "🕐 ساعات کاری:\n" + h
        )
        return {"response": text}

    text = (
        "سلام! 👋 من لومی، دستیار هوشمند " + CLINIC["name"] + " هستم.\n\n"
        "می‌توانم کمکتان کنم در:\n"
        "📅 رزرو نوبت (نام + موبایل + خدمت را در یک پیام بفرستید)\n"
        "💳 اطلاعات بیمه | 💰 تعرفه | 🕐 ساعات | 📍 آدرس\n"
        "🏥 مراقبت بعد از درمان | 🚨 مشاوره اورژانسی\n\n"
        "سؤال خود را بپرسید!"
    )
    return {"response": text}

@app.post("/book")
async def book(request: BookingRequest):
    bk = save_booking(request.name, request.phone, request.service)
    return {
        "success": True,
        "message": "✅ نوبت ثبت شد: " + bk["id"] + " — " + bk["service_name"] + " برای " + bk["name"],
        "booking": bk
    }

# ============ اجرای برنامه ============
if __name__ == "__main__":
    print("LumiDental AI Agent v2 starting...")
    print("Clinic: " + CLINIC["name"])
    print("نوبت‌دهی هوشمند از متن فارسی فعال شد")
    print("Server: http://localhost:8000")
    print("API Docs: http://localhost:8000/docs")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000)