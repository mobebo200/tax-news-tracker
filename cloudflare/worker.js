// مساعد سحابي للضرائب والمحاسبة — Cloudflare Worker
// النشر (بعد تسجيل دخول Cloudflare مرة واحدة):
//   npx wrangler secret put GEMINI_API_KEY
//   npx wrangler deploy --config cloudflare/wrangler.toml
// متغير MODEL يُضبط في wrangler.toml باسم موديل متاح لحسابك في Google AI Studio.

const MAX_Q = 2000;
const CTX_URLS = [
  "https://raw.githubusercontent.com/mobebo200/tax-news-tracker/main/TAX_REFERENCE.md",
  "https://raw.githubusercontent.com/mobebo200/tax-news-tracker/main/data/tax_news_digest.md",
];
const CORS = {
  "Access-Control-Allow-Origin": "https://mobebo200.github.io",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};

let cache = { at: 0, text: "" };
const rate = new Map();

function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: { "Content-Type": "application/json", ...CORS },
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
  return b.count <= 30; // 30 سؤالًا/ساعة لكل IP كحماية أساسية من إساءة الاستخدام
}

async function loadContext() {
  if (cache.text && Date.now() - cache.at < 3600000) return cache.text;
  const parts = [];
  for (const u of CTX_URLS) {
    try {
      const r = await fetch(u);
      if (r.ok) parts.push(await r.text());
    } catch (e) { /* نتجاهل ونكمل بالمتاح */ }
  }
  const ctx = parts.join("\n\n---\n\n").slice(-14000);
  if (ctx) cache = { at: Date.now(), text: ctx };
  return ctx;
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    if (req.method !== "POST") return json({ error: "POST only" }, 405);
    if (!rateOk(req.headers.get("cf-connecting-ip") || "unknown")) {
      return json({ error: "rate limit: حاول بعد ساعة" }, 429);
    }
    if (!env.GEMINI_API_KEY) return json({ error: "GEMINI_API_KEY secret not set" }, 500);
    if (!env.MODEL) return json({ error: "MODEL var not set" }, 500);

    let body;
    try { body = await req.json(); } catch (e) { return json({ error: "invalid json" }, 400); }
    const q = (body.question || "").toString().trim().slice(0, MAX_Q);
    if (!q) return json({ error: "question is required" }, 400);

    const system =
      "أنت مساعد شخصي متخصص في الضرائب المصرية وكسب العمل (المرتبات والأجور) والمحاسبة. " +
      "رد بالعربية المبسطة وباختصار مفيد. استخدم السياق المرفق (مرجع القوانين وسجل الأخبار) أولًا. " +
      "لا تخترع نسبًا أو شرائح أو مواعيد أو أرقام مواد؛ لو المعلومة غير موجودة في السياق فصرّح بذلك. " +
      "فرّق بين الخبر والتصريح والنص القانوني المنشور في الجريدة الرسمية، ووسم ما يحتاج مراجعة محاسبية.\n\nالسياق:\n" +
      (await loadContext());

    const url =
      "https://generativelanguage.googleapis.com/v1beta/models/" +
      encodeURIComponent(env.MODEL) + ":generateContent";
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: system }] },
        contents: [{ role: "user", parts: [{ text: q }] }],
        generationConfig: { temperature: 0.2, maxOutputTokens: 800 },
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
  },
};
