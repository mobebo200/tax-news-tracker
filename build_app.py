# -*- coding: utf-8 -*-
"""يولّد صفحة/تطبيق التليفون (app/index.html) من ملفي المرجع والأخبار.

التشغيل: python build_app.py
الناتج: app/index.html — افتحه من متصفح التليفون على نفس شبكة الواي فاي:
    http://<IP-الجهاز>:8000/app/
بعد تشغيل خادم بسيط في مجلد المشروع:
    python -m http.server 8000
أو من الرابط المنشور على GitHub Pages.
"""
import html
import json
import re
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
REFERENCE = BASE / "TAX_REFERENCE.md"
DIGEST = BASE / "data" / "tax_news_digest.md"
OUT = BASE / "app" / "index.html"

LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
URL_RE = re.compile(r'(?<!href=")https?://[^\s<"]+')
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
CODE_RE = re.compile(r"`([^`]+)`")
TITLE_RE = re.compile(r"^\s*# [^\n]*\n")


def inline(text):
    s = html.escape(text, quote=False)
    s = LINK_RE.sub(r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = URL_RE.sub(
        lambda m: '<a href="{0}" target="_blank" rel="noopener">المصدر الرسمي</a>'.format(m.group(0)),
        s,
    )
    s = BOLD_RE.sub(r"<strong>\1</strong>", s)
    s = CODE_RE.sub(r"<code>\1</code>", s)
    return s


def md_to_html(text):
    out, in_list = [], False

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            close_list()
            continue
        if set(stripped) == {"-"} and len(stripped) >= 3:
            close_list()
            out.append("<hr>")
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            close_list()
            level = min(len(m.group(1)) + 1, 6)
            out.append("<h{0}>{1}</h{0}>".format(level, inline(m.group(2).strip())))
            continue
        m = re.match(r"^(?:[-*]|\d+\.)\s+(.*)$", stripped)
        if m:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>{}</li>".format(inline(m.group(1).strip())))
            continue
        close_list()
        out.append("<p>{}</p>".format(inline(stripped)))
    close_list()
    return "\n".join(out)


def news_to_html(text):
    """يقسم سجل الأخبار لكروت حسب التاريخ (## ...)."""
    text = TITLE_RE.sub("", text, count=1)
    parts = re.split(r"(?m)^## ", text)
    out = []
    if parts[0].strip():
        out.append('<div class="intro">{}</div>'.format(md_to_html(parts[0].strip())))
    for part in parts[1:]:
        lines = part.splitlines()
        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        out.append(
            '<article class="card news-card"><h3 class="date">{0}</h3>{1}</article>'.format(
                inline(title), md_to_html(body)
            )
        )
    return "\n".join(out)


def ref_to_html(text):
    """يقسم المرجع لأقسام قابلة للفتح والقفل (## ...)."""
    text = TITLE_RE.sub("", text, count=1)
    parts = re.split(r"(?m)^## ", text)
    out = []
    if parts[0].strip():
        out.append('<div class="card">{}</div>'.format(md_to_html(parts[0].strip())))
    for i, part in enumerate(parts[1:]):
        lines = part.splitlines()
        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        opened = " open" if i == 0 else ""
        out.append(
            '<details class="card ref-card"{0}><summary>{1}</summary>{2}</details>'.format(
                opened, inline(title), md_to_html(body)
            )
        )
    return "\n".join(out)


CSS = """
*{box-sizing:border-box}
body{margin:0;font-family:'Segoe UI',Tahoma,Arial,sans-serif;background:#f1f5f9;color:#16212c;-webkit-tap-highlight-color:transparent}
a{color:#0b5fa5;word-break:break-word}
header{position:sticky;top:0;z-index:20;background:linear-gradient(180deg,#0b3d5c,#0f4c73);color:#fff;padding:12px 14px 12px}
header h1{font-size:19px;margin:0 0 2px}
header p{margin:0 0 10px;font-size:12px;opacity:.85}
.searchbox{position:relative}
.searchbox input{width:100%;padding:12px 38px 12px 12px;border:none;border-radius:12px;font-size:16px;background:#fff;color:#16212c}
.searchbox .ico{position:absolute;right:12px;top:50%;transform:translateY(-50%);color:#6b7a89;font-size:17px}
#searchInfo{font-size:12px;opacity:.9;min-height:15px;margin-top:5px}
main{max-width:760px;margin:0 auto;padding:12px 12px 24px}
.card{background:#fff;border-radius:16px;padding:14px 16px;margin:0 0 12px;box-shadow:0 1px 4px rgba(15,40,60,.08)}
h2{font-size:17px;color:#0b3d5c;margin:4px 0 8px}
h3{font-size:16px;color:#0b5fa5;margin:12px 0 6px}
h4{font-size:14px;color:#0b3d5c;margin:12px 0 4px;border-right:3px solid #0b5fa5;padding-right:8px}
ul{margin:6px 0;padding-right:18px}
li{margin:8px 0;line-height:1.8;font-size:15px}
p{line-height:1.8;font-size:14px;margin:8px 0}
code{background:#eef2f6;border-radius:4px;padding:1px 5px;font-size:13px}
hr{border:none;border-top:1px solid #dbe4ec;margin:14px 0}
.intro p{font-size:13px;color:#5b6b7a}

/* المساعد */
.assistant{border:2px solid #0b5fa5}
.assistant h2{margin-top:0}
.askrow{display:flex;gap:8px;margin:8px 0}
.askrow input{flex:1;min-width:0;padding:12px;border:1px solid #b9c9d6;border-radius:12px;font-size:16px}
.btn{border:none;border-radius:12px;padding:12px 16px;font-size:15px;cursor:pointer;font-weight:bold}
.btn-mic{background:#0b5fa5;color:#fff;white-space:nowrap}
.btn-ask{background:#12805c;color:#fff}
.btn-speak{background:#eef2f6;color:#0b3d5c;border:1px solid #b9c9d6}
.btnrow{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0 4px}
.chip{border:1px solid #b9c9d6;background:#f7fafc;color:#0b3d5c;border-radius:999px;padding:7px 12px;font-size:13px;cursor:pointer}
.chip:active{background:#e3ecf3}
#status{color:#6b7a89;font-size:13px;min-height:18px;margin-top:6px}
#answer{background:#f7fafc;border-radius:12px;padding:10px 12px;margin-top:8px;font-size:14px;line-height:1.8}
#answer:empty{display:none}
#answer ul{padding-right:18px}

/* التبويبات */
.tabs{display:flex;gap:6px;background:#e3ebf2;border-radius:14px;padding:4px;margin:0 0 12px}
.tab{flex:1;border:none;background:transparent;border-radius:11px;padding:11px 8px;font-size:15px;font-weight:bold;color:#3d5062;cursor:pointer}
.tab.active{background:#fff;color:#0b3d5c;box-shadow:0 1px 3px rgba(15,40,60,.12)}
.pane{display:none}
.pane.active{display:block}
body.searching .tabs{display:none}
body.searching .pane{display:block}
body.searching .pane .card{display:none}

details.ref-card summary{cursor:pointer;font-size:16px;font-weight:bold;color:#0b3d5c;list-style-position:outside;line-height:1.6}
details.ref-card[open] summary{margin-bottom:6px}
.news-card .date{font-size:15px;color:#0b3d5c;background:#eaf2f8;border-radius:10px;padding:8px 10px;margin:0 0 8px}
footer{text-align:center;color:#6b7a89;font-size:12px;padding:6px 12px 22px;line-height:1.7}
.hidden{display:none!important}
"""

ASSISTANT_JS = r"""
(function(){
  var input=document.getElementById('q');
  var askBtn=document.getElementById('askBtn');
  var micBtn=document.getElementById('micBtn');
  var speakBtn=document.getElementById('speakBtn');
  var autoBox=document.getElementById('autoSpeak');
  var answerBox=document.getElementById('answer');
  var statusBox=document.getElementById('status');
  var lastAnswer='';
  // نفس الموقع لو شغال على Cloudflare، وإلا رابط الـ Worker السحابي
  var ASK_ENDPOINT=(location.hostname.indexOf('workers.dev')>=0 || location.hostname.indexOf('hetastyle')>=0) ? '/ask' : 'https://tax-news-ask.hetastyle8.workers.dev/ask';
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
  function norm(s){
    return String(s).toLowerCase()
      .replace(/[\u0640-\u0652]/g,'')
      .replace(/[إأآ]/g,'ا')
      .replace(/ة/g,'ه')
      .replace(/ى/g,'ي')
      .replace(/[^ء-ي0-9a-z ]/g,' ');
  }
  var stopwords={'في':1,'من':1,'علي':1,'الي':1,'عن':1,'ما':1,'هو':1,'هي':1,'هل':1,'كيف':1,'كم':1,'متي':1,'اي':1,'بعد':1,'قبل':1,'لو':1,'عايز':1,'عاوز':1,'يا':1,'باشا':1,'يعني':1};
  var items=[];
  function collect(){
    items=[];
    var nodes=document.querySelectorAll('#news li, #reference li');
    for(var i=0;i<nodes.length;i++){
      var a=nodes[i].querySelector('a');
      var t=nodes[i].innerText.replace(/المصدر الرسمي/g,'').replace(/\s+/g,' ').trim();
      if(t.length>10){ items.push({text:t, url:a?a.href:''}); }
    }
  }
  collect();
  function speak(text){
    if(!text || !('speechSynthesis' in window)){ return; }
    window.speechSynthesis.cancel();
    var u=new SpeechSynthesisUtterance(text);
    u.lang='ar-EG'; u.rate=0.95;
    var voices=window.speechSynthesis.getVoices();
    for(var i=0;i<voices.length;i++){
      if(voices[i].lang && voices[i].lang.indexOf('ar')===0){ u.voice=voices[i]; break; }
    }
    window.speechSynthesis.speak(u);
  }
  if('speechSynthesis' in window){ window.speechSynthesis.getVoices(); }
  function localAsk(){
    var q=input.value.trim();
    if(!q){ statusBox.textContent='اكتب سؤالك الأول أو دوس الميكروفون واسأل بصوتك.'; return; }
    var seen={}; var toks=[];
    var parts=norm(q).split(/\s+/);
    for(var i=0;i<parts.length;i++){
      var w=parts[i];
      if(w.length>1 && !stopwords[w] && !seen[w]){ seen[w]=1; toks.push(w); }
    }
    var scored=[];
    for(var j=0;j<items.length;j++){
      var hay=norm(items[j].text); var score=0;
      for(var k=0;k<toks.length;k++){ if(hay.indexOf(toks[k])>=0){ score++; } }
      if(score>0){ scored.push({item:items[j], score:score}); }
    }
    scored.sort(function(a,b){ return b.score-a.score; });
    var top=scored.slice(0,3);
    var htmlOut=''; var plain='';
    if(top.length){
      plain='لقيت لك كده: ';
      htmlOut='<strong>لقيت لك:</strong><ul>';
      for(var n=0;n<top.length;n++){
        var it=top[n].item;
        htmlOut+='<li>'+esc(it.text)+(it.url?' <a href="'+it.url+'" target="_blank" rel="noopener">المصدر الرسمي</a>':'')+'</li>';
        plain+=it.text.slice(0,300)+' ';
      }
      htmlOut+='</ul>';
    } else {
      plain='ما لقيتش إجابة مباشرة في الأخبار والمرجع المسجلين دلوقتي. جرّب كلمات تانية زي: كسب العمل، قيمة مضافة، تأمينات، معايير المحاسبة، كتب دورية، مواعيد الإقرارات. أو افتح المرجع من التبويب فوق.';
      htmlOut='<strong>'+esc(plain)+'</strong>';
    }
    lastAnswer=plain;
    answerBox.innerHTML=htmlOut;
    statusBox.textContent='';
    if(autoBox.checked){ speak(plain); }
  }
  async function ask(){
    var q=input.value.trim();
    if(!q){ statusBox.textContent='اكتب سؤالك الأول أو دوس الميكروفون واسأل بصوتك.'; return; }
    if(ASK_ENDPOINT){
      try{
        statusBox.textContent='بفكر من السحابة...';
        var ctrl=new AbortController();
        var timer=setTimeout(function(){ ctrl.abort(); },30000);
        var resp=await fetch(ASK_ENDPOINT,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q}),signal:ctrl.signal});
        clearTimeout(timer);
        if(!resp.ok) throw new Error('cloud '+resp.status);
        var data=await resp.json();
        var ans=(data.answer||'').trim();
        if(!ans) throw new Error('empty');
        lastAnswer=ans;
        answerBox.innerHTML='<strong>مساعدك السحابي:</strong><p>'+esc(ans).replace(/\n/g,'<br>')+'</p>';
        statusBox.textContent='';
        if(autoBox.checked){ speak(ans); }
        return;
      }catch(e){
        statusBox.textContent='السحابة ما ردتش، بجاوب من الأخبار والمرجع المسجلين...';
      }
    }
    localAsk();
  }
  askBtn.addEventListener('click', ask);
  input.addEventListener('keydown', function(e){ if(e.key==='Enter'){ ask(); } });
  speakBtn.addEventListener('click', function(){
    if(lastAnswer){ speak(lastAnswer); }
    else if(items.length){ speak(items[0].text.slice(0,400)); }
  });
  var chips=document.querySelectorAll('.chip');
  for(var c=0;c<chips.length;c++){
    chips[c].addEventListener('click', function(){
      input.value=this.getAttribute('data-q')||this.innerText;
      ask();
    });
  }
  var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){
    micBtn.disabled=true;
    micBtn.textContent='🎤 الصوت غير متاح';
    statusBox.textContent='الإدخال الصوتي بيشتغل في Chrome على أندرويد. هنا اكتب سؤالك.';
    return;
  }
  var rec=new SR();
  rec.lang='ar-EG'; rec.interimResults=false; rec.maxAlternatives=1;
  micBtn.addEventListener('click', function(){
    statusBox.textContent='بسمعك... اتكلم دلوقتي';
    try{ rec.start(); }catch(e){ statusBox.textContent='المايك شغال بالفعل، استنى ثواني وجرّب تاني.'; }
  });
  rec.onresult=function(ev){
    var txt=ev.results[0][0].transcript;
    input.value=txt;
    statusBox.textContent='سمعتك: '+txt;
    ask();
  };
  rec.onerror=function(ev){
    statusBox.textContent='الصوت ما اتسمعش كويس (أو الإذن مرفوض). جرّب تاني في مكان هادي، أو اكتب سؤالك.';
  };
  rec.onend=function(){
    if(statusBox.textContent==='بسمعك... اتكلم دلوقتي'){ statusBox.textContent=''; }
  };
})();
"""

SEARCH_JS = r"""
(function(){
  var search=document.getElementById('search');
  var info=document.getElementById('searchInfo');
  var tabs=document.querySelectorAll('.tab');
  var panes=document.querySelectorAll('.pane');
  var nodes=document.querySelectorAll('#news li, #news p, #reference li, #reference p');
  function norm(s){
    return String(s).toLowerCase()
      .replace(/[\u0640-\u0652]/g,'')
      .replace(/[إأآ]/g,'ا')
      .replace(/ة/g,'ه')
      .replace(/ى/g,'ي')
      .replace(/[^ء-ي0-9a-z ]/g,' ');
  }
  var cache=[];
  for(var i=0;i<nodes.length;i++){ cache.push(norm(nodes[i].innerText||nodes[i].textContent)); }
  for(var t=0;t<tabs.length;t++){
    tabs[t].addEventListener('click', function(){
      for(var a=0;a<tabs.length;a++){ tabs[a].classList.remove('active'); }
      this.classList.add('active');
      var name=this.getAttribute('data-tab');
      for(var b=0;b<panes.length;b++){
        panes[b].classList.toggle('active', panes[b].id===name);
      }
      window.scrollTo({top:0,behavior:'smooth'});
    });
  }
  function apply(){
    var q=norm(search.value).trim();
    var cards=document.querySelectorAll('.news-card, .ref-card');
    if(!q){
      document.body.classList.remove('searching');
      for(var i=0;i<nodes.length;i++){ nodes[i].classList.remove('hidden'); }
      for(var c=0;c<cards.length;c++){ cards[c].classList.remove('hidden'); }
      info.textContent='';
      var details=document.querySelectorAll('.ref-card');
      for(var d=0;d<details.length;d++){ details[d].open=(d===0); }
      return;
    }
    var toks=q.split(/\s+/).filter(function(w){return w.length>0;});
    document.body.classList.add('searching');
    var count=0;
    for(var i=0;i<nodes.length;i++){
      var hay=cache[i]; var ok=true;
      for(var k=0;k<toks.length;k++){ if(hay.indexOf(toks[k])<0){ ok=false; break; } }
      nodes[i].classList.toggle('hidden', !ok);
      if(ok){ count++; }
    }
    for(var c=0;c<cards.length;c++){
      var visible=cards[c].querySelector('li:not(.hidden), p:not(.hidden)');
      cards[c].classList.toggle('hidden', !visible);
      if(visible && cards[c].tagName==='DETAILS'){ cards[c].open=true; }
    }
    for(var d=0;d<cards.length;d++){
      if(cards[d].tagName==='DETAILS'){ cards[d].classList.toggle('hidden', cards[d].classList.contains('hidden')); }
    }
    info.textContent = count ? ('لقيت ' + count + ' نتيجة') : 'مافيش نتايج مطابقة. جرّب كلمة أقصر.';
  }
  search.addEventListener('input', apply);
  apply();
})();
"""

PANEL = """
<section class="assistant card">
<h2>🎧 مساعدك الشخصي — اسأل واسمع</h2>
<div class="askrow">
<input id="q" type="text" placeholder="اسأل عن أي حاجة في الضرائب أو المحاسبة...">
<button id="micBtn" class="btn btn-mic" type="button">🎤 اتكلم</button>
</div>
<div class="btnrow">
<button id="askBtn" class="btn btn-ask" type="button">اسأل</button>
<button id="speakBtn" class="btn btn-speak" type="button">🔊 اسمع الإجابة</button>
<label><input id="autoSpeak" type="checkbox" checked> نطق الإجابة</label>
</div>
<div class="chips">
<button class="chip" type="button" data-q="مواعيد الإقرارات">مواعيد الإقرارات</button>
<button class="chip" type="button" data-q="كسب العمل">كسب العمل</button>
<button class="chip" type="button" data-q="القيمة المضافة">القيمة المضافة</button>
<button class="chip" type="button" data-q="التأمينات">التأمينات</button>
<button class="chip" type="button" data-q="معايير المحاسبة">معايير المحاسبة</button>
<button class="chip" type="button" data-q="كتب دورية">كتب دورية</button>
</div>
<div id="status"></div>
<div id="answer"></div>
</section>
"""

SW_REG = """
if ('serviceWorker' in navigator && location.protocol === 'https:') {
  window.addEventListener('load', function(){
    navigator.serviceWorker.register('sw.js').catch(function(){});
  });
}
"""


def main():
    updated = datetime.now().strftime("%Y-%m-%d %H:%M")
    digest_html = news_to_html(DIGEST.read_text(encoding="utf-8"))
    reference_html = ref_to_html(REFERENCE.read_text(encoding="utf-8"))
    page = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b3d5c">
<meta name="description" content="مرجعك في الضرائب المصرية والمحاسبة وكسب العمل مع آخر الأخبار والقوانين">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="icon.svg">
<title>دليلي المحاسبي والضريبي</title>
<style>{css}</style>
</head>
<body>
<header>
<h1>دليلي المحاسبي والضريبي 🇪🇬</h1>
<p>آخر تحديث: {updated} — الأخبار والقوانين من المصادر الرسمية</p>
<div class="searchbox">
<input id="search" type="text" placeholder="ابحث في الأخبار والمرجع...">
<span class="ico">🔍</span>
</div>
<div id="searchInfo"></div>
</header>
<main>
{panel}
<nav class="tabs">
<button class="tab active" type="button" data-tab="news">📰 الأخبار</button>
<button class="tab" type="button" data-tab="reference">📚 المرجع والقوانين</button>
</nav>
<section id="news" class="pane active">
{digest}
</section>
<section id="reference" class="pane">
{reference}
</section>
</main>
<footer>الخبر من المصادر الرسمية — والنص الملزم لأي قانون هو المنشور في الجريدة الرسمية.</footer>
<script>
{assistant}
</script>
<script>
{search}
{swreg}
</script>
</body>
</html>
""".format(
        css=CSS,
        updated=updated,
        panel=PANEL,
        digest=digest_html,
        reference=reference_html,
        assistant=ASSISTANT_JS,
        search=SEARCH_JS,
        swreg=SW_REG,
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print("generated:", OUT, len(page.encode("utf-8")), "bytes")

    # محتوى المرجع والأخبار للـ Worker السحابي (بدون اعتماد على GitHub)
    ctx_out = BASE / "cloudflare" / "context.js"
    if ctx_out.parent.exists():
        ctx_out.write_text(
            "// ملف مولّد تلقائيًا من build_app.py — لا تعدّله بإيدك\n"
            "export const REFERENCE = " + json.dumps(REFERENCE.read_text(encoding="utf-8"), ensure_ascii=False) + ";\n"
            "export const DIGEST = " + json.dumps(DIGEST.read_text(encoding="utf-8"), ensure_ascii=False) + ";\n",
            encoding="utf-8",
        )
        print("generated:", ctx_out, len(ctx_out.read_bytes()), "bytes")


if __name__ == "__main__":
    main()
