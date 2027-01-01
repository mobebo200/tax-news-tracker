# -*- coding: utf-8 -*-
"""يولّد صفحة تليفون (app/index.html) من ملفي المرجع والأخبار.

التشغيل: python build_app.py
الناتج: app/index.html — افتحه من متصفح التليفون على نفس شبكة الواي فاي:
    http://<IP-الجهاز>:8000/app/
بعد تشغيل خادم بسيط في مجلد المشروع:
    python -m http.server 8000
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
    s = URL_RE.sub(lambda m: '<a href="{0}" target="_blank" rel="noopener">{0}</a>'.format(m.group(0)), s)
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
main{max-width:760px;margin:0 auto;padding:14px}
section{background:#fff;border-radius:14px;padding:16px;margin:0 0 14px;box-shadow:0 1px 4px rgba(0,0,0,.08)}
h2{font-size:18px;color:#0b3d5c;margin:16px 0 8px}
h3{font-size:16px;color:#0b5fa5;margin:14px 0 6px}
h4{font-size:14px;margin:12px 0 4px}
ul{margin:6px 0;padding-right:20px}
li{margin:6px 0;line-height:1.7;font-size:15px}
p{line-height:1.8;font-size:15px}
a{color:#0b5fa5;word-break:break-all}
code{background:#eef2f6;border-radius:4px;padding:1px 5px;font-size:13px}
hr{border:none;border-top:1px solid #d7e0e8;margin:14px 0}
footer{text-align:center;color:#6b7a89;font-size:12px;padding:6px 0 18px}
"""


def main():
    updated = datetime.now().strftime("%Y-%m-%d %H:%M")
    digest_html = md_to_html(DIGEST.read_text(encoding="utf-8"))
    reference_html = md_to_html(REFERENCE.read_text(encoding="utf-8"))
    page = """<!DOCTYPE html>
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
<p>آخر تحديث للصفحة: {updated} — المصادر: مصلحة الضرائب ووزارة المالية</p>
</header>
<main>
<section>
<h2>آخر الأخبار</h2>
{digest}
</section>
<section>
<h2>المرجع والقوانين السارية</h2>
{reference}
</section>
<footer>النص الملزم لأي قانون هو المنشور في الجريدة الرسمية — هذه الصفحة للمتابعة والتنبيه.</footer>
</main>
</body>
</html>
""".format(css=CSS, updated=updated, digest=digest_html, reference=reference_html)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print("generated:", OUT, len(page.encode("utf-8")), "bytes")


if __name__ == "__main__":
    main()
