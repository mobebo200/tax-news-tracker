# -*- coding: utf-8 -*-
"""يولّد صفحة تليفون (app/index.html) من ملفي المرجع والأخبار.

التشغيل: python build_app.py
الناتج: app/index.html — افتحه من متصفح التليفون على نفس شبكة الواي فاي:
    http://<IP-الجهاز>:8000/app/
بعد تشغيل خادم بسيط في مجلد المشروع:
    python -m http.server 8000
أو من الرابط المنشور على GitHub Pages.
"""
import html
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


CSS = """
body{margin:0;font-family:'Segoe UI',Tahoma,Arial,sans-serif;background:#eef2f6;color:#17212b}
header{position:sticky;top:0;background:#0b3d5c;color:#fff;padding:14px 16px;z-index:10}
header h1{font-size:20px;margin:0 0 4px}
header p{margin:0;font-size:13px;opacity:.85}
main{max-width:760px;margin:14px auto 0;padding:14px}
section{background:#fff;border-radius:14px;padding:16px;margin:0 0 14px;box-shadow:0 1px 4px rgba(0,0,0,.08)}
h2{font-size:18px;color:#0b3d5c;margin:16px 0 8px}
h3{font-size:16px;color:#0b5fa5;margin:14px 0 6px}
h4{font-size:14px;margin:12px 0 4px}
ul{margin:6px 0;padding-right:20px}
li{margin:8px 0;line-height:1.8;font-size:16px}
p{line-height:1.8;font-size:15px}
a{color:#0b5fa5}
code{background:#eef2f6;border-radius:4px;padding:1px 5px;font-size:13px}
hr{border:none;border-top:1px solid #d7e0e8;margin:14px 0}
details summary{cursor:pointer;font-size:16px;font-weight:bold;color:#0b3d5c}
.assistant{border:2px solid #0b5fa5}
.assistant input[type=text]{width:100%;box-sizing:border-box;padding:11px;border:1px solid #b9c9d6;border-radius:10px;font-size:16px;margin:8px 0}
.assistant button{border:none;border-radius:10px;padding:11px 14px;font-size:16px;margin:4px 0 4px 6px;cursor:pointer}
#micBtn{background:#0b5fa5;color:#fff}
#askBtn{background:#12805c;color:#fff}
#speakBtn{background:#eef2f6;color:#0b3d5c;border:1px solid #b9c9d6}
#status{color:#6b7a89;font-size:13px;min-height:18px}
#answer{background:#f7fafc;border-radius:10px;padding:10px 12px;margin-top:10px}
#answer:empty{display:none}
footer{text-align:center;color:#6b7a89;font-size:12px;padding:6px 0 18px}
"""

ASSISTANT_JS = """
(function(){
  var input=document.getElementById('q');
  var askBtn=document.getElementById('askBtn');
  var micBtn=document.getElementById('micBtn');
  var speakBtn=document.getElementById('speakBtn');
  var autoBox=document.getElementById('autoSpeak');
  var answerBox=document.getElementById('answer');
  var statusBox=document.getElementById('status');
  var lastAnswer='';
  var ASK_ENDPOINT="https://tax-news-ask.hetastyle8.workers.dev/"; // رابط الـ Worker السحابي
  function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
  function norm(s){
    return s.toLowerCase()
      .replace(/[\\u0640-\\u0652]/g,'')
      .replace(/[إأآ]/g,'ا')
      .replace(/ة/g,'ه')
      .replace(/ى/g,'ي')
      .replace(/[^ء-ي0-9a-z ]/g,' ');
  }
  var stopwords={'في':1,'من':1,'علي':1,'الي':1,'عن':1,'ما':1,'هو':1,'هي':1,'هل':1,'كيف':1,'كم':1,'متي':1,'اي':1,'بعد':1,'قبل':1,'لو':1,'عايز':1};
  function collect(sel){
    var out=[];
    var nodes=document.querySelectorAll(sel);
    for(var i=0;i<nodes.length;i++){
      var a=nodes[i].querySelector('a');
      var t=nodes[i].innerText.replace(/المصدر الرسمي/g,'').trim();
      if(t.length>10){ out.push({text:t, url:a?a.href:''}); }
    }
    return out;
  }
  var items=collect('#news li').concat(collect('#reference li'));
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
    var parts=norm(q).split(/\\s+/);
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
      plain='ما لقيتش إجابة مباشرة في الأخبار والقوانين المسجلة دلوقتي. جرّب كلمات تانية زي: كسب العمل، قيمة مضافة، إقرارات، جمارك، مرتبات. أو اسألني في محادثة الكمبيوتر للتحقق من المصدر الرسمي.';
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
        var timer=setTimeout(function(){ ctrl.abort(); },25000);
        var resp=await fetch(ASK_ENDPOINT,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q}),signal:ctrl.signal});
        clearTimeout(timer);
        if(!resp.ok) throw new Error('cloud '+resp.status);
        var data=await resp.json();
        var ans=(data.answer||'').trim();
        if(!ans) throw new Error('empty');
        lastAnswer=ans;
        answerBox.innerHTML='<strong>مساعدك السحابي:</strong><p>'+esc(ans).replace(/\\n/g,'<br>')+'</p>';
        statusBox.textContent='';
        if(autoBox.checked){ speak(ans); }
        return;
      }catch(e){
        statusBox.textContent='السحابة ما ردتش، بجاوب من الأخبار المسجلة...';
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
  var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){
    micBtn.disabled=true;
    micBtn.textContent='🎤 الصوت مش متاح في المتصفح ده';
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

PANEL = """
<section class="assistant">
<h2>🎧 مساعدك الشخصي — اسأل واسمع</h2>
<button id="micBtn" type="button">🎤 اسأل بصوتك</button>
<button id="speakBtn" type="button">🔊 اسمع الإجابة</button>
<input id="q" type="text" placeholder="اسأل عن أي حاجة في الضرائب أو المحاسبة... مثال: كسب العمل">
<button id="askBtn" type="button">اسأل</button>
<label><input id="autoSpeak" type="checkbox" checked> نطق الإجابة بصوت</label>
<div id="status"></div>
<div id="answer"></div>
</section>
"""


def main():
    updated = datetime.now().strftime("%Y-%m-%d %H:%M")
    digest_html = md_to_html(re.sub(r"^\s*# [^\n]*\n", "", DIGEST.read_text(encoding="utf-8"), count=1))
    reference_html = md_to_html(re.sub(r"^\s*# [^\n]*\n", "", REFERENCE.read_text(encoding="utf-8"), count=1))
    head = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b3d5c">
<title>أخبار الضرائب والمحاسبة</title>
<style>{css}</style>
</head>
<body>
<header>
<h1>أخبار الضرائب والمحاسبة 🇪🇬</h1>
<p>آخر تحديث: {updated} — دوس «المصدر الرسمي» تحت أي خبر للتأكيد بس</p>
</header>
<main>
{panel}
<section id="news">
<h2>آخر الأخبار</h2>
{digest}
</section>
<section id="reference">
<details>
<summary>المرجع والقوانين السارية — للتوسع عند الحاجة</summary>
{reference}
</details>
</section>
<footer>الخبر من المصادر الرسمية — والنص الملزم لأي قانون هو المنشور في الجريدة الرسمية.</footer>
</main>
""".format(css=CSS, updated=updated, panel=PANEL, digest=digest_html, reference=reference_html)
    page = head + "<script>\n" + ASSISTANT_JS + "\n</script>\n</body>\n</html>\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print("generated:", OUT, len(page.encode("utf-8")), "bytes")


if __name__ == "__main__":
    main()
