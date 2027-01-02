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
    "التاريخ اليوم: " + today + ". رد بالعربية المبسطة (مصري مفهوم) وباختصار مفيد ومن غير حشو، وبأسلوب منظم بنقط لو الإجابة طويلة. " +
    "جاوب على أي سؤال يخص الضرائب المصرية وكسب العمل والمحاسبة، زي أي مساعد ذكاء اصطناعي. " +
    "اعتمد أولًا على السياق المرفق (مرجع القوانين والمحاسبة وسجل الأخبار) واذكر المصدر الرسمي برابطه لو موجود فيه. " +
    "لو السؤال مش في السياق، جاوب من معرفتك العامة بالمحاسبة والقانون المصري، ووضّح إن الإجابة مش من المرجع المسجل. " +
    "لا تخترع نسبًا أو شرائح أو مواعيد أو أرقام مواد قانونية؛ لو مش متأكد فصرّح بذلك ووجّه المستخدم للمصدر الرسمي (مصلحة الضرائب eta.gov.eg، وزارة المالية mof.gov.eg، الجريدة الرسمية). " +
    "فرّق بين الخبر/التصريح والنص القانوني المنشور في الجريدة الرسمية، ووسم «يحتاج مراجعة محاسبية» لأي معلومة تمس نسبًا أو شرائح أو مواعيد.\n\nالسياق:\n" +
    contextText();

  // لو الموديل الأساسي مزحوم أو مش متاح، نجرب موديلات flash بديلة (pro مش متاح في الفري تير)
  const models = [env.MODEL, "gemini-flash-latest", "gemini-3.5-flash", "gemini-flash-lite-latest", "gemini-2.0-flash"]
    .filter((m, i, a) => m && a.indexOf(m) === i);
  const payload = JSON.stringify({
    systemInstruction: { parts: [{ text: system }] },
    contents: [{ role: "user", parts: [{ text: q }] }],
    generationConfig: { temperature: 0.2, maxOutputTokens: 4096 },
  });
  const errs = [];
  const deadline = Date.now() + 38000; // لازم نرد قبل ما الصفحة تستسلم (45 ثانية)
  for (const model of models) {
    if (Date.now() > deadline) break;
    const url =
      "https://generativelanguage.googleapis.com/v1beta/models/" +
      encodeURIComponent(model) + ":generateContent";
    for (let attempt = 0; attempt < 2; attempt++) {
      if (Date.now() > deadline) break;
      let resp;
      try {
        resp = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
          body: payload,
          signal: AbortSignal.timeout(Math.min(20000, Math.max(3000, deadline - Date.now()))),
        });
      } catch (e) {
        errs.push(model + " network");
        await future(300);
        continue;
      }
      if (resp.ok) {
        const data = await resp.json();
        const parts = (((data.candidates || [])[0] || {}).content || {}).parts || [];
        const answer = parts.map((p) => p.text || "").join("").trim();
        if (answer) return json({ answer, model });
        errs.push(model + " empty answer");
        break; // جرّب الموديل اللي بعده
      }
      const t = await resp.text();
      const flat = t.replace(/\s+/g, " ");
      const qi = flat.indexOf("Quota exceeded");
      errs.push(model + " " + resp.status + ": " + (qi >= 0 ? flat.slice(qi, qi + 180) : flat.slice(0, 160)));
      if (resp.status === 429) break; // خلصت حصة الموديل: جرّب اللي بعده على طول
      if (resp.status >= 500) {
        if (attempt === 0) { await future(400); continue; } // مزحوم: استنى وجرّب تاني
        break; // جرّب الموديل اللي بعده
      }
      break; // موديل غير متاح: جرّب اللي بعده
    }
  }
  return json(
    { error: "assistant_busy", message: "المساعد السحابي مشغول دلوقتي، جرّب تاني بعد شوية.", detail: errs.join(" | ").slice(0, 600) },
    503
  );
}

function future(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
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
