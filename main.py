"""
LumiDental - نسخه ۳.۰ (تقویم هوشمند + برندینگ با URL)
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn, json, os, re
from datetime import datetime, timedelta

try:
    import jdatetime
    HAS_JD = True
except Exception:
    HAS_JD = False

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
def fa_num(s):
    return str(s).translate(FA_DIGITS)

JMONTHS = ["فروردین","اردیبهشت","خرداد","تیر","مرداد","شهریور",
            "مهر","آبان","آذر","دی","بهمن","اسفند"]
WEEKDAY_FA = {0:"دوشنبه",1:"سه‌شنبه",2:"چهارشنبه",3:"پنجشنبه",
              4:"جمعه",5:"شنبه",6:"یکشنبه"}
# شنبه-چهارشنبه 9-21 | پنجشنبه 9-14 | جمعه تعطیل
HOURS_MAP = {5:(9,21),6:(9,21),0:(9,21),1:(9,21),2:(9,21),3:(9,14),4:None}

CLINIC = {
    "name": "کلینیک دندانپزشکی دکتر احمدی",
    "phone": "021-88776655",
    "emergency": "115",
    "services": [
        {"id":"checkup","name":"معاینه و مشاوره","icon":"🔍","price":"200-500 هزار"},
        {"id":"cleaning","name":"جرم‌گیری","icon":"✨","price":"800-1500 هزار"},
        {"id":"filling","name":"ترمیم (پر کردن)","icon":"🦷","price":"500-1200 هزار"},
        {"id":"root_canal","name":"عصب‌کشی","icon":"🔧","price":"2.5-5 میلیون"},
        {"id":"extraction","name":"کشیدن دندان","icon":"🪥","price":"500-2000 هزار"},
        {"id":"implant","name":"ایمپلنت","icon":"🦴","price":"15-35 میلیون"},
        {"id":"whitening","name":"بلیچینگ","icon":"💎","price":"3-6 میلیون"},
        {"id":"orthodontics","name":"ارتودنسی","icon":"😁","price":"25-60 میلیون"}
    ]
}

SERVICE_ALIASES = {
    "checkup":["معاینه","مشاوره","چکاپ"],
    "cleaning":["جرم‌گیری","جرم گیری","جرم","بروساژ"],
    "filling":["ترمیم","پر کردن","پوسیدگی","پر"],
    "root_canal":["عصب‌کشی","عصب کشی","عصب","اندو"],
    "extraction":["کشیدن دندان","کشیدن","عقل","استخراج"],
    "implant":["ایمپلنت","کاشت دندان","کاشت"],
    "whitening":["بلیچینگ","سفید کردن","بلیچ"],
    "orthodontics":["ارتودنسی","براکت","سیم"]
}
STOPWORDS = ["سلام","درود","لطفا","لطفاً","نوبت","وقت","می‌خواهم","میخواهم",
             "رزرو","برای","با","من","به","یک","خواهم","دارم","هستم","است"]
PHONE_RE = re.compile(r"(09\d{9})")
BOOKINGS_FILE = "bookings.json"

EMERGENCY_SIGNS = ["خونریزی شدید","دندان کنده","فک شکسته","تورم شدید","تب بالا","مشکل تنفسی"]

app = FastAPI(title="LumiDental AI", version="3.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class MessageRequest(BaseModel):
    message: str
    session_id: str = "default"
class BookingRequest(BaseModel):
    name: str
    phone: str
    service: str
    datetime: str = ""

def detect_emergency(t):
    tl = t.lower()
    return any(s in tl for s in EMERGENCY_SIGNS)

def detect_intent(t):
    tl = t.lower()
    if any(w in tl for w in ["نوبت","وقت","رزرو"]): return "booking"
    if any(w in tl for w in ["بیمه","insurance"]): return "insurance"
    if any(w in tl for w in ["قیمت","هزینه","چقدر"]): return "pricing"
    if any(w in tl for w in ["ساعت","ساعات","کی باز"]): return "hours"
    if any(w in tl for w in ["آدرس","کجا"]): return "address"
    return "general"

def svc_name(sid):
    for s in CLINIC["services"]:
        if s["id"] == sid: return s["name"]
    return sid

def load_bookings():
    if os.path.exists(BOOKINGS_FILE):
        with open(BOOKINGS_FILE,"r",encoding="utf-8") as f:
            return json.load(f)
    return []

def save_booking(name, phone, service_id, dt=""):
    booking = {
        "id":"BK-"+datetime.now().strftime("%Y%m%d%H%M%S"),
        "name":name,"phone":phone,
        "service_id":service_id,"service_name":svc_name(service_id),
        "datetime":dt,
        "created_at":datetime.now().isoformat(),"status":"confirmed"
    }
    bs = load_bookings(); bs.append(booking)
    with open(BOOKINGS_FILE,"w",encoding="utf-8") as f:
        json.dump(bs,f,ensure_ascii=False,indent=2)
    return booking

def extract_booking_info(text):
    work = text
    m = PHONE_RE.search(work); phone = m.group(1) if m else None
    if phone: work = work.replace(phone," ")
    service_id = None
    pairs = [(a,sid) for sid,al in SERVICE_ALIASES.items() for a in al]
    pairs.sort(key=lambda x:len(x[0]),reverse=True)
    for a,sid in pairs:
        if a in work:
            service_id = sid; work = work.replace(a," "); break
    for sw in STOPWORDS: work = work.replace(sw," ")
    name = " ".join(work.split()).strip(" .،,:!?-()")
    name_valid = name if (name and any(c.isalpha() for c in name)) else None
    return {"phone":phone,"service_id":service_id,"name":name_valid}

@app.get("/health")
async def health():
    return {"message":"LumiDental AI v3","clinic":CLINIC["name"],"status":"running"}

@app.get("/services")
async def services():
    return {"services":CLINIC["services"]}

@app.get("/bookings")
async def bookings():
    bs = load_bookings()
    return {"count":len(bs),"bookings":bs}

@app.get("/slots")
async def slots(service: str = "checkup"):
    taken = set()
    for b in load_bookings():
        if b.get("status")=="confirmed" and b.get("datetime"):
            taken.add(b["datetime"])
    days = []
    today = datetime.now().date()
    for i in range(7):
        d = today + timedelta(days=i)
        hrs = HOURS_MAP[d.weekday()]
        if hrs is None:
            continue
        start,end = hrs
        slots_list = []
        for h in range(start,end):
            for mm in [0,30]:
                dt_str = f"{d.strftime('%Y-%m-%d')} {h:02d}:{mm:02d}"
                if dt_str in taken:
                    continue
                slots_list.append({"time":f"{h:02d}:{mm:02d}","label":fa_num(f"{h:02d}:{mm:02d}")})
        if not slots_list:
            continue
        date_sh = ""
        if HAS_JD:
            jd = jdatetime.datetime.fromgregorian(date=d)
            date_sh = f"{fa_num(jd.day)} {JMONTHS[jd.month-1]}"
        days.append({
            "date":d.strftime('%Y-%m-%d'),
            "weekday_fa":WEEKDAY_FA[d.weekday()],
            "date_sh":date_sh,
            "available":len(slots_list),
            "slots":slots_list
        })
    return {"service":svc_name(service),"days":days}

@app.post("/book")
async def book(request: BookingRequest):
    bk = save_booking(request.name,request.phone,request.service,request.datetime)
    when = bk["datetime"] if bk["datetime"] else "به‌زودی"
    return {"success":True,
            "message":"✅ نوبت ثبت شد: "+bk["id"]+" — "+bk["service_name"]+" | "+when,
            "booking":bk}

@app.post("/chat")
async def chat(request: MessageRequest):
    msg = request.message
    if detect_emergency(msg):
        text = ("🚨 **وضعیت اورژانسی!**\n\nفوراً با اورژانس تماس بگیرید: 📞 **"
                + CLINIC["emergency"] + "**\n\n"
                "1. خونسردی خود را حفظ کنید\n"
                "2. اگر خونریزی دارید، با گاز استریل فشار دهید\n"
                "3. اگر دندان کنده شده، آن را در شیر نگه دارید\n"
                "4. فوراً به نزدیک‌ترین اورژانس مراجعه کنید\n\n"
                "⚠️ منتظر نوبت نمانید!")
        return {"response":text}
    info = extract_booking_info(msg)
    if info["phone"] and info["service_id"] and info["name"]:
        bk = save_booking(info["name"],info["phone"],info["service_id"])
        text = ("✅ **نوبت شما ثبت شد!**\n\n"
                "📋 شماره: `"+bk["id"]+"`\n"
                "👤 نام: "+bk["name"]+"\n"
                "🦷 خدمت: "+bk["service_name"]+"\n"
                "📞 تلفن: "+bk["phone"]+"\n\n"
                "🕐 کارشناس کلینیک برای ساعت دقیق تماس می‌گیرد.\n"
                "📞 "+CLINIC["phone"])
        return {"response":text}
    if info["phone"] and (not info["name"] or not info["service_id"]):
        miss = []
        if not info["name"]: miss.append("نام")
        if not info["service_id"]: miss.append("خدمت")
        return {"response":"📞 تلفن ثبت شد. لطفاً "+" و ".join(miss)+" را هم بنویسید."}
    intent = detect_intent(msg)
    if intent == "booking":
        svcs = "\n".join(["• "+s["name"]+": "+s["price"] for s in CLINIC["services"]])
        text = ("📅 **رزرو نوبت**\n\nنام + موبایل + خدمت را در یک پیام بنویسید.\n"
                "مثال: `علی رضایی 09121234567 عصب کشی`\n\n"+svcs+
                "\n\nیا از تب «نوبت هوشمند» تقویم را انتخاب کنید.")
        return {"response":text}
    if intent == "pricing":
        svcs = "\n".join(["• "+s["name"]+": "+s["price"] for s in CLINIC["services"]])
        return {"response":"💰 **تعرفه‌ها:**\n\n"+svcs+"\n\n⚠️ قیمت نهایی بعد از معاینه."}
    if intent == "hours":
        return {"response":"🕐 شنبه-چهارشنبه 9-21 | پنجشنبه 9-14 | جمعه تعطیل\n📞 "+CLINIC["phone"]}
    if intent == "address":
        return {"response":"📍 تهران، خیابان ولیعصر\n📞 "+CLINIC["phone"]}
    if intent == "insurance":
        return {"response":"💳 بیمه‌ها: تأمین اجتماعی، سلامت، دانا، ایران، آسیا، پاسارگاد.\nکارت بیمه را همراه بیاورید."}
    text = ("سلام! 👋 من **لومی**، دستیار هوشمند کلینیک هستم.\n\n"
            "می‌توانم کمکتان کنم در:\n"
            "📅 رزرو نوبت (تب نوبت هوشمند)\n"
            "💰 تعرفه | 💳 بیمه | 🕐 ساعات | 🚨 اورژانس\n\n"
            "سؤال خود را بپرسید!")
    return {"response":text}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/", StaticFiles(directory=BASE_DIR, html=True), name="static")

if __name__ == "__main__":
    print("LumiDental AI v3 starting...")
    print("تقویم هوشمند + برندینگ URL فعال شد")
    print("Server: http://localhost:8000")
    print("="*50)
    uvicorn.run(app, host="0.0.0.0", port=8000)