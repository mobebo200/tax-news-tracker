// مساعد سحابي للضرائب والمحاسبة — Cloudflare Worker
// الموقع (app/) والـ API شغالين من نفس الـ Worker:
//   /       ← صفحة التطبيق (من مجلد app)
//   POST /ask ← سؤال للمساعد الذكي
// النشر:
//   npx -y wrangler deploy --config cloudflare/wrangler.toml
//   npx -y wrangler secret put GEMINI_API_KEY --config cloudflare/wrangler.toml
//   npx -y wrangler secret put GROQ_API_KEY --config cloudflare/wrangler.toml   (اختياري: بديل سريع لما Gemini يزحم)
// متغير MODEL يُضبط في wrangler.toml باسم موديل متاح لحسابك في Google AI Studio.
// محتوى المرجع والأخبار مضمّن في context.js (يتولد تلقائيًا من build_app.py).

import { REFERENCE, DIGEST } from "./context.js";

const MAX_Q = 2000;
const DEADLINE_MS = 38000; // لازم نرد قبل ما الصفحة تستسلم (45 ثانية)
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

function normAr(s) {
  return String(s).toLowerCase()
    .replace(/[\u0640-\u0652]/g, "")
    .replace(/[إأآ]/g, "ا")
    .replace(/ة/g, "ه")
    .replace(/ى/g, "ي")
    .replace(/[^ء-ي0-9a-z ]/g, " ");
}

// أقرب الأقسام للسؤال، بحد أقصى للحروف (سياق أصغر = رد أسرع)
function contextText(q, limit) {
  const secs = [];
  for (const t of REFERENCE.split(/\n(?=#{2,3} )/)) secs.push({ t, w: 1 });
  for (const t of DIGEST.split(/\n(?=#{2,3} )/)) secs.push({ t, w: 1.4 });
  const qt = normAr(q).split(/\s+/).filter((w) => w.length > 2);
  if (!qt.length) return (REFERENCE + "\n\n---\n\n" + DIGEST).slice(0, limit);
  const scored = secs.map((s) => {
    const words = normAr(s.t).split(/\s+/);
    let hits = 0;
    for (const w of words) if (qt.indexOf(w) >= 0) hits++;
    return { t: s.t, score: hits * s.w };
  }).sort((a, b) => b.score - a.score);
  let out = [], len = 0;
  for (const s of scored) {
    if (len + s.t.length > limit && out.length) continue;
    out.push(s.t);
    len += s.t.length + 8;
    if (len >= limit) break;
  }
  return out.join("\n\n---\n\n");
}

function systemPrompt(today, ctx) {
  return (
    "أنت المساعد الشخصي للمستخدم في الضرائب المصرية وكسب العمل (المرتبات والأجور) والمحاسبة عامة. " +
    "التاريخ اليوم: " + today + ". رد بالعربية المبسطة (مصري مفهوم) وباختصار مفيد ومن غير حشو، وبأسلوب منظم بنقط لو الإجابة طويلة. " +
    "جاوب على أي سؤال يخص الضرائب المصرية وكسب العمل والمحاسبة، زي أي مساعد ذكاء اصطناعي. " +
    "اعتمد أولًا على السياق المرفق (مرجع القوانين والمحاسبة وسجل الأخبار) واذكر المصدر الرسمي برابطه لو موجود فيه. " +
    "لو السؤال مش في السياق، جاوب من معرفتك العامة بالمحاسبة والقانون المصري، ووضّح إن الإجابة مش من المرجع المسجل. " +
    "لا تخترع نسبًا أو شرائح أو مواعيد أو أرقام مواد قانونية؛ لو مش متأكد فصرّح بذلك ووجّه المستخدم للمصدر الرسمي (مصلحة الضرائب eta.gov.eg، وزارة المالية mof.gov.eg، الجريدة الرسمية). " +
    "فرّق بين الخبر/التصريح والنص القانوني المنشور في الجريدة الرسمية، ووسم «يحتاج مراجعة محاسبية» لأي معلومة تمس نسبًا أو شرائح أو مواعيد.\n\nالسياق:\n" + ctx
  );
}

function timeoutMs(deadline, cap) {
  return Math.min(cap, Math.max(3000, deadline - Date.now()));
}

async function tryGemini(env, system, q, deadline, errs) {
  const models = [env.MODEL, "gemini-flash-latest", "gemini-3.5-flash", "gemini-flash-lite-latest", "gemini-2.0-flash"]
    .filter((m, i, a) => m && a.indexOf(m) === i);
  const payload = JSON.stringify({
    systemInstruction: { parts: [{ text: system }] },
    contents: [{ role: "user", parts: [{ text: q }] }],
    generationConfig: { temperature: 0.2, maxOutputTokens: 4096 },
  });
  for (const model of models) {
    if (Date.now() > deadline - 4000) break;
    const url = "https://generativelanguage.googleapis.com/v1beta/models/" + encodeURIComponent(model) + ":generateContent";
    for (let attempt = 0; attempt < 2; attempt++) {
      if (Date.now() > deadline - 4000) break;
      let resp;
      try {
        resp = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
          body: payload,
          signal: AbortSignal.timeout(timeoutMs(deadline, 16000)),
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
        if (answer) return { answer, model };
        errs.push(model + " empty answer");
        break;
      }
      const t = await resp.text();
      const flat = t.replace(/\s+/g, " ");
      const qi = flat.indexOf("Quota exceeded");
      errs.push(model + " " + resp.status + ": " + (qi >= 0 ? flat.slice(qi, qi + 120) : flat.slice(0, 120)));
      if (resp.status === 429) break; // خلصت حصة الموديل: جرّب اللي بعده
      if (resp.status >= 500) {
        if (attempt === 0) { await future(300); continue; } // مزحوم: جرّب تاني مرة واحدة
        break; // جرّب الموديل اللي بعده
      }
      break; // موديل غير متاح
    }
  }
  return null;
}

async function tryGroq(env, system, q, deadline, errs) {
  if (!env.GROQ_API_KEY) return null;
  const models = [env.GROQ_MODEL, "openai/gpt-oss-120b", "openai/gpt-oss-20b"]
    .filter((m, i, a) => m && a.indexOf(m) === i);
  for (const model of models) {
    if (Date.now() > deadline - 2000) break;
    try {
      const resp = await fetch("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Authorization": "Bearer " + env.GROQ_API_KEY },
        body: JSON.stringify({
          model,
          messages: [{ role: "system", content: system }, { role: "user", content: q }],
          temperature: 0.2,
          max_tokens: 3000,
          reasoning_effort: "low",
        }),
        signal: AbortSignal.timeout(timeoutMs(deadline, 15000)),
      });
      if (resp.ok) {
        const data = await resp.json();
        const answer = ((((data.choices || [])[0] || {}).message || {}).content || "").trim();
        if (answer) return { answer, model: "groq:" + model };
        errs.push("groq " + model + " empty answer");
      } else {
        const t = await resp.text();
        errs.push("groq " + model + " " + resp.status + ": " + t.replace(/\s+/g, " ").slice(0, 120));
        if (resp.status === 429) break; // حد الطلبات اليومي على الفري تير
      }
    } catch (e) {
      errs.push("groq " + model + " network");
    }
  }
  return null;
}

async function ask(req, env) {
  if (!env.GEMINI_API_KEY && !env.GROQ_API_KEY) return json({ error: "no AI provider configured" }, 500);

  let body;
  try { body = await req.json(); } catch (e) { return json({ error: "invalid json" }, 400); }
  const q = (body.question || "").toString().trim().slice(0, MAX_Q);
  if (!q) return json({ error: "question is required" }, 400);

  const deadline = Date.now() + DEADLINE_MS;
  const today = new Date().toISOString().slice(0, 10);
  const errs = [];

  // Groq أولًا: سريع وثابت (فري تير Gemini حصته اليومية 20 سؤال)
  if (env.GROQ_API_KEY) {
    const system = systemPrompt(today, contextText(q, 6000));
    const res = await tryGroq(env, system, q, deadline - 14000, errs);
    if (res) return json(res);
  }
  // Gemini احتياطي
  if (env.GEMINI_API_KEY) {
    const system = systemPrompt(today, contextText(q, 18000));
    const res = await tryGemini(env, system, q, deadline, errs);
    if (res) return json(res);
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
    if (url.pathname === "/health") return json({ ok: true, providers: { gemini: !!env.GEMINI_API_KEY, groq: !!env.GROQ_API_KEY } });
    // أي طلب تاني (GET للصفحة والملفات) بيتقدم من assets في Cloudflare
    return env.ASSETS ? env.ASSETS.fetch(req) : json({ error: "not found" }, 404);
  },
};
