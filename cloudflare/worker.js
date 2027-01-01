// مساعد سحابي للضرائب والمحاسبة — Cloudflare Worker
// الموقع (app/) والـ API شغالين من نفس الـ Worker:
//   /       ← صفحة التطبيق (من مجلد app)
//   POST /ask ← سؤال للمساعد الذكي
// النشر:
//   npx -y wrangler deploy --config cloudflare/wrangler.toml
//   npx -y wrangler secret put GEMINI_API_KEY --config cloudflare/wrangler.toml
// متغير MODEL يُضبط في wrangler.toml باسم موديل متاح لحسابك في Google AI Studio.
// محتوى المرجع والأخبار مضمّن في context.js (يتولد تلقائيًا من build_app.py).

import { REFERENCE, DIGEST } from "./context.js";

const MAX_Q = 2000;
const CORS = {
  // الصفحة على نفس الـ Worker، ومسموح كذلك للتشغيل المحلي؛ الحماية عبر حد الطلبات لكل IP
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};

const rate = new Map();

function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: { "Content-Type": "application/json; charset=utf-8", ...CORS },
  });
}

function rateOk(ip) {
  const now = Date.now();
  let b = rate.get(ip);
  if (!b || now > b.reset) {
    b = { count: 0, reset: now + 3600000 };
    rate.set(ip, b);
  }
  b.count++;
  return b.count <= 60; // 60 سؤالًا/ساعة لكل IP كحماية أساسية من إساءة الاستخدام
}

function contextText() {
  return (REFERENCE + "\n\n---\n\n" + DIGEST).slice(-28000);
}

async function ask(req, env) {
  if (!env.GEMINI_API_KEY) return json({ error: "GEMINI_API_KEY secret not set" }, 500);
  if (!env.MODEL) return json({ error: "MODEL var not set" }, 500);

  let body;
  try { body = await req.json(); } catch (e) { return json({ error: "invalid json" }, 400); }
  const q = (body.question || "").toString().trim().slice(0, MAX_Q);
  if (!q) return json({ error: "question is required" }, 400);

  const today = new Date().toISOString().slice(0, 10);
  const system =
    "أنت المساعد الشخصي للمستخدم في الضرائب المصرية وكسب العمل (المرتبات والأجور) والمحاسبة عامة. " +
    "التاريخ اليوم: " + today + ". رد بالعربية المبسطة (مصري مفهوم) وباختصار مفيد، وبأسلوب منظم بنقط لو الإجابة طويلة. " +
    "اعتمد أولًا على السياق المرفق (مرجع القوانين والمحاسبة وسجل الأخبار): ابحث فيه عن الإجابة واستخدمه قبل أي معلومة عامة. " +
    "لو السؤال عن المحاسبة أو شغل المحاسب أو معايير المحاسبة أو التأمينات أو القيمة المضافة أو كسب العمل أو مواعيد أو كتب دورية، فاستخرج الإجابة من السياق وحدد المصدر الرسمي برابطه لو موجود. " +
    "لا تخترع نسبًا أو شرائح أو مواعيد أو أرقام مواد قانونية؛ لو المعلومة غير موجودة في السياق فصرّح بذلك واقترح الرابط الرسمي المناسب من السياق. " +
    "فرّق دائمًا بين الخبر/التصريح والنص القانوني المنشور في الجريدة الرسمية، ووسم «يحتاج مراجعة محاسبية» لأي معلومة تمس نسبًا أو شرائح أو مواعيد.\n\nالسياق:\n" +
    contextText();

  const url =
    "https://generativelanguage.googleapis.com/v1beta/models/" +
    encodeURIComponent(env.MODEL) + ":generateContent";
  const resp = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
    body: JSON.stringify({
      systemInstruction: { parts: [{ text: system }] },
      contents: [{ role: "user", parts: [{ text: q }] }],
      generationConfig: { temperature: 0.2, maxOutputTokens: 1200 },
    }),
  });
  if (!resp.ok) {
    const t = await resp.text();
    return json({ error: "provider " + resp.status, detail: t.slice(0, 300) }, 502);
  }
  const data = await resp.json();
  const parts = (((data.candidates || [])[0] || {}).content || {}).parts || [];
  const answer = parts.map((p) => p.text || "").join("").trim();
  if (!answer) return json({ error: "empty answer from provider" }, 502);
  return json({ answer });
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    if (url.pathname === "/ask") {
      if (req.method !== "POST") return json({ error: "POST only" }, 405);
      if (!rateOk(req.headers.get("cf-connecting-ip") || "unknown")) {
        return json({ error: "rate limit: حاول بعد ساعة" }, 429);
      }
      return ask(req, env);
    }
    if (url.pathname === "/health") return json({ ok: true });
    // أي طلب تاني (GET للصفحة والملفات) بيتقدم من assets في Cloudflare
    return env.ASSETS ? env.ASSETS.fetch(req) : json({ error: "not found" }, 404);
  },
};
