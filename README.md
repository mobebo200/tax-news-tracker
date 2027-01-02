# دليلي المحاسبي والضريبي

مساعد شخصي ومصدرك في الضرائب المصرية وكسب العمل والمحاسبة.

- **الموقع/التطبيق:** https://tax-news-ask.hetastyle8.workers.dev (مستضاف على Cloudflare)
- **المصادر:** `TAX_REFERENCE.md` (المرجع والقوانين والمصادر الرسمية) و`data/tax_news_digest.md` (سجل الأخبار والكتب الدورية)

## الملفات

| الملف | الوظيفة |
|---|---|
| `TAX_REFERENCE.md` | المرجع الأساسي: المصادر الرسمية، القوانين، خطوات شغل المحاسب، المعايير |
| `data/tax_news_digest.md` | سجل الأخبار والكتب الدورية والتعليمات التنفيذية |
| `build_app.py` | يبني صفحة التطبيق `app/index.html` ويولّد `cloudflare/context.js` |
| `app/` | صفحة التطبيق (PWA): `index.html`, `manifest.webmanifest`, `sw.js`, `icon.svg` |
| `cloudflare/` | Worker: `/` الموقع، `POST /ask` المساعد الذكي (Gemini) |
| `desktop/` | برنامج سطح المكتب EXE (نافذة تطبيق مستقلة) |
| `android/` | مشروع وأدوات بناء APK |
| `dist/Daleeli.exe` | برنامج الكمبيوتر الجاهز |
| `apk/Daleeli.apk` | تطبيق الأندرويد الجاهز |

## التحديث والنشر (Cloudflare)

```bash
python build_app.py
npx -y wrangler@4 deploy --config cloudflare/wrangler.toml
```

- مفتاح `GEMINI_API_KEY` متسجل كـ secret على Cloudflare.
- اختياري: `GROQ_API_KEY` (مجاني من https://console.groq.com/keys) بديل سريع لما Gemini يزحم: `npx -y wrangler@4 secret put GROQ_API_KEY --config cloudflare/wrangler.toml`.
- الموديل في `cloudflare/wrangler.toml` (`MODEL`).
- لو كل المزوّدين مشغولين، الصفحة بتعرض أقرب 3 نقط من المرجع مع رابط المصدر.
- الموقع و `/ask` على نفس الـ Worker، فالـ Worker بيبني السياق من `context.js` المولّد محليًا (مفيش اعتماد على GitHub).

## تطبيق الأندرويد

- **أسهل طريقة:** افتح الرابط من Chrome على الأندرويد واختار «إضافة للشاشة الرئيسية» (PWA، ويدعم الميكروفون والكتابة).
- **ملف APK:** `apk/Daleeli.apk` — WebView يفتح نفس الموقع. ثبّته من الملفات على التليفون (اسمح بالتثبيت من مصدر غير معروف). الميكروفون قد لا يعمل داخل WebView حسب النسخة؛ الكتابة شغالة.
- إعادة البناء (يحتاج JDK 17 + Android SDK):
  `bash android/setup_tools.sh` مرة واحدة، ثم `bash android/build_apk.sh`
- مفتاح التوقيع `android/daleeli.keystore` — احتفظ به، التحديثات لازم تتوقع بنفس المفتاح.

## برنامج الكمبيوتر

- شغّل `dist/Daleeli.exe` — يفتح نافذة تطبيق مستقلة (Edge/Chrome) والصفحة محفوظة جوه البرنامج فبتشتغل حتى من غير إنترنت.
- إعادة البناء: `bash desktop/build_exe.sh` (يحتاج PyInstaller).
