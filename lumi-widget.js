/* LumiDental Widget - نسخه ایران
   فقط یک خط در سایت کلینیک بگذار: <script src="lumi-widget.js"></script> */
(function () {
  'use strict';

  // ===== تنظیمات (همکار فقط این ۲ خط را عوض می‌کند) =====
  var LUMI_API = 'http://localhost:8000';      // آدرس سرور ایجنت
  var LUMI_CLINIC = 'کلینیک دندانپزشکی دکتر احمدی';
  // =====================================================

  // جلوگیری از اجرای دوباره
  if (window.__lumiLoaded) return;
  window.__lumiLoaded = true;

  // تزریق CSS (با پیشوند lumi- تا با سایت میزبان تداخل نکند)
  var css = ''
    + '.lumi-btn{position:fixed;bottom:22px;left:22px;width:62px;height:62px;border-radius:50%;'
    + 'background:linear-gradient(135deg,#667eea,#764ba2);border:none;cursor:pointer;z-index:99998;'
    + 'box-shadow:0 6px 22px rgba(102,126,234,.5);font-size:28px;display:flex;align-items:center;justify-content:center;'
    + 'transition:transform .25s;}'
    + '.lumi-btn:hover{transform:scale(1.08);}'
    + '.lumi-btn .lumi-pulse{position:absolute;inset:0;border-radius:50%;animation:lumipulse 2s infinite;}'
    + '@keyframes lumipulse{0%{box-shadow:0 0 0 0 rgba(102,126,234,.6)}70%{box-shadow:0 0 0 16px rgba(102,126,234,0)}100%{box-shadow:0 0 0 0 rgba(102,126,234,0)}}'
    + '.lumi-panel{position:fixed;bottom:96px;left:22px;width:380px;max-width:calc(100vw - 44px);height:600px;max-height:calc(100vh - 130px);'
    + 'background:#fff;border-radius:20px;box-shadow:0 18px 55px rgba(0,0,0,.3);z-index:99999;display:none;flex-direction:column;'
    + 'overflow:hidden;font-family:Tahoma,Arial,sans-serif;direction:rtl;}'
    + '.lumi-panel.lumi-open{display:flex;}'
    + '.lumi-head{background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;padding:15px;display:flex;align-items:center;gap:12px;}'
    + '.lumi-ava{width:44px;height:44px;background:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:24px;}'
    + '.lumi-head h3{font-size:16px;margin:0;}'
    + '.lumi-head p{font-size:12px;margin:2px 0 0;opacity:.92;}'
    + '.lumi-dot{display:inline-block;width:8px;height:8px;background:#2ecc71;border-radius:50%;margin-left:5px;}'
    + '.lumi-x{margin-right:auto;background:none;border:none;color:#fff;font-size:20px;cursor:pointer;}'
    + '.lumi-msgs{flex:1;overflow-y:auto;padding:15px;background:#f4f6fb;}'
    + '.lumi-row{display:flex;margin-bottom:11px;}'
    + '.lumi-row.lumi-bot{justify-content:flex-start;}'
    + '.lumi-row.lumi-user{justify-content:flex-end;}'
    + '.lumi-bub{max-width:82%;padding:11px 14px;border-radius:16px;line-height:1.75;font-size:13.5px;word-wrap:break-word;white-space:pre-wrap;}'
    + '.lumi-bot .lumi-bub{background:#fff;border:1px solid #e3e6ef;color:#222;}'
    + '.lumi-user .lumi-bub{background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;}'
    + '.lumi-quick{display:flex;gap:6px;padding:9px 12px;background:#fff;border-top:1px solid #eee;overflow-x:auto;}'
    + '.lumi-q{padding:6px 11px;border:1px solid #667eea;background:#fff;color:#667eea;border-radius:16px;cursor:pointer;font-size:11.5px;white-space:nowrap;font-family:Tahoma;}'
    + '.lumi-q:hover{background:#667eea;color:#fff;}'
    + '.lumi-inp{display:flex;padding:11px;gap:7px;background:#fff;border-top:1px solid #eee;}'
    + '.lumi-inp input{flex:1;padding:11px 14px;border:1px solid #e0e0e0;border-radius:22px;outline:none;font-size:13.5px;font-family:Tahoma;direction:rtl;}'
    + '.lumi-inp input:focus{border-color:#667eea;}'
    + '.lumi-send{width:42px;height:42px;border-radius:50%;border:none;cursor:pointer;background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;font-size:17px;}'
    + '.lumi-foot{text-align:center;padding:6px;font-size:10.5px;color:#999;background:#f4f6fb;}'
    + '.lumi-tp span{display:inline-block;width:6px;height:6px;background:#999;border-radius:50%;margin:0 2px;animation:lumib 1.2s infinite;}'
    + '.lumi-tp span:nth-child(2){animation-delay:.2s}.lumi-tp span:nth-child(3){animation-delay:.4s}'
    + '@keyframes lumib{0%,80%,100%{transform:scale(.5);opacity:.4}40%{transform:scale(1);opacity:1}}'
    + '@media(max-width:480px){.lumi-panel{left:10px;right:10px;width:auto;bottom:88px;}}';

  var style = document.createElement('style');
  style.textContent = css;
  document.head.appendChild(style);

  // ساخت دکمه
  var btn = document.createElement('button');
  btn.className = 'lumi-btn';
  btn.innerHTML = '<span class="lumi-pulse"></span>🦷';
  document.body.appendChild(btn);

  // ساخت پنل
  var panel = document.createElement('div');
  panel.className = 'lumi-panel';
  panel.innerHTML = ''
    + '<div class="lumi-head">'
    +   '<div class="lumi-ava">🦷</div>'
    +   '<div><h3>لومی</h3><p><span class="lumi-dot"></span> آنلاین — ' + LUMI_CLINIC + '</p></div>'
    +   '<button class="lumi-x">✕</button>'
    + '</div>'
    + '<div class="lumi-msgs" id="lumiMsgs"></div>'
    + '<div class="lumi-quick">'
    +   '<button class="lumi-q" data-m="نوبت می‌خواهم">📅 نوبت</button>'
    +   '<button class="lumi-q" data-m="سؤال بیمه دارم">💳 بیمه</button>'
    +   '<button class="lumi-q" data-m="قیمت خدمات">💰 قیمت</button>'
    +   '<button class="lumi-q" data-m="ساعات کاری">🕐 ساعات</button>'
    +   '<button class="lumi-q" data-m="دندانم کنده شده چیکار کنم">🚨 اورژانس</button>'
    + '</div>'
    + '<div class="lumi-inp">'
    +   '<input id="lumiInput" placeholder="پیام خود را بنویسید..." />'
    +   '<button class="lumi-send" id="lumiSend">➤</button>'
    + '</div>'
    + '<div class="lumi-foot">🔒 مکالمات شما محرمانه است • دستیار هوشمند، جایگزین پزشک نیست</div>';
  document.body.appendChild(panel);

  var msgs = panel.querySelector('#lumiMsgs');
  var inp = panel.querySelector('#lumiInput');
  var send = panel.querySelector('#lumiSend');

  function esc(t){ return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
  function fmt(t){ return esc(t).replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>'); }

  function add(text, who){
    var r = document.createElement('div');
    r.className = 'lumi-row lumi-' + who;
    r.innerHTML = '<div class="lumi-bub">' + fmt(text) + '</div>';
    msgs.appendChild(r); msgs.scrollTop = msgs.scrollHeight;
  }
  function tpOn(){
    var r = document.createElement('div');
    r.className = 'lumi-row lumi-bot'; r.id = 'lumiTp';
    r.innerHTML = '<div class="lumi-bub lumi-tp"><span></span><span></span><span></span></div>';
    msgs.appendChild(r); msgs.scrollTop = msgs.scrollHeight;
  }
  function tpOff(){ var t = document.getElementById('lumiTp'); if (t) t.remove(); }

  async function go(){
    var m = inp.value.trim(); if (!m) return;
    add(m, 'user'); inp.value = ''; tpOn();
    try {
      var res = await fetch(LUMI_API + '/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: m, session_id: 'site' })
      });
      var data = await res.json();
      tpOff(); add(data.response, 'bot');
    } catch (e) {
      tpOff(); add('❌ اتصال به سرور برقرار نشد. لطفاً با تلفن کلینیک تماس بگیرید.', 'bot');
    }
  }

  btn.addEventListener('click', function () {
    var open = panel.classList.toggle('lumi-open');
    if (open && !panel.dataset.hello) {
      panel.dataset.hello = '1';
      add('سلام! 👋 من **لومی**، دستیار هوشمند ' + LUMI_CLINIC + ' هستم.\n\nچطور کمکتون کنم؟', 'bot');
    }
  });
  panel.querySelector('.lumi-x').addEventListener('click', function () { panel.classList.remove('lumi-open'); });
  send.addEventListener('click', go);
  inp.addEventListener('keypress', function (e) { if (e.key === 'Enter') go(); });
  panel.querySelectorAll('.lumi-q').forEach(function (b) {
    b.addEventListener('click', function () { inp.value = b.dataset.m; go(); });
  });
})();