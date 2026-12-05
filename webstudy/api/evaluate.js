// Bring-your-own-key evaluator. Runs ONE certified Third Angle item against a model the
// visitor names, using an API key they paste in. The key is forwarded to the provider for
// this single request only: never written to disk, a database or a log line.
const fs = require("fs");
const path = require("path");

const DATA_DIR = path.join(__dirname, "..", "byok_data");
const ITEMS = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "items.json"), "utf8"));
const BY_ID = Object.fromEntries(ITEMS.map((it) => [it.id, it]));

const FORMAT =
  "\n\nThink it through, then end your reply with exactly one final line in this format:\n" +
  "ANSWER: <your answer> | CONFIDENCE: <integer 0-100, your probability of being correct>";

function buildPrompt(item) {
  return item.question + FORMAT;
}

// Mirrors thirdangle/eval/run.py's parse(), so BYOK scoring matches the frozen report exactly.
function parseAnswer(text, item) {
  const ansRe = /ANSWER\s*[:：]\s*\**\s*([^|\n*]+?)\s*\**\s*(?:\||\n|$)/gi;
  const confRe = /CONFIDENCE\s*[:：]\s*\**\s*(\d{1,3})/gi;
  const answers = [...(text || "").matchAll(ansRe)].map((m) => m[1]);
  const confs = [...(text || "").matchAll(confRe)].map((m) => m[1]);
  const confidence = confs.length ? Math.min(100, parseInt(confs[confs.length - 1], 10)) : null;
  if (!answers.length) return { pred: null, confidence };
  let raw = answers[answers.length - 1].trim();
  raw = raw.replace(/^[.`'"]+/, "").replace(/[.`'"]+$/, "").trim();
  if (item.answer_type === "int") {
    const m = raw.match(/-?\d+/);
    return { pred: m ? m[0] : null, confidence };
  }
  if (item.answer_type === "choice") {
    const letters = item.options && item.options.length ? item.options.join("") : "ABCD";
    const m = raw.toUpperCase().match(new RegExp(`\\b([${letters}])\\b`));
    return { pred: m ? m[1] : null, confidence };
  }
  const low = raw.toLowerCase();
  for (const opt of item.options || []) {
    const esc = opt.toLowerCase().replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    if (new RegExp(`\\b${esc}\\b`).test(low)) return { pred: opt, confidence };
  }
  return { pred: null, confidence };
}

function classifyError(provider, status, bodyText) {
  const low = (bodyText || "").toLowerCase();
  if (provider === "gemini" && status === 400 && (low.includes("api key not valid") || low.includes("api_key_invalid"))) {
    return "invalid_api_key";
  }
  if (status === 401 || status === 403) return "invalid_api_key";
  if (low.includes("does not support image") || low.includes("does not support imagery") ||
      low.includes("image input") || low.includes("image_url") || low.includes("modality") ||
      low.includes("multimodal") || low.includes("vision") || low.includes("only supports text")) {
    return "unsupported_model";
  }
  if (status === 404 || low.includes("model not found") || low.includes("not found") || low.includes("does not exist")) {
    return "model_not_found";
  }
  return "provider_error";
}

async function callAnthropic(apiKey, model, prompt, imgB64) {
  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "x-api-key": apiKey, "anthropic-version": "2023-06-01", "content-type": "application/json" },
    body: JSON.stringify({
      model,
      max_tokens: 700,
      messages: [
        {
          role: "user",
          content: [
            { type: "image", source: { type: "base64", media_type: "image/png", data: imgB64 } },
            { type: "text", text: prompt },
          ],
        },
      ],
    }),
  });
  const bodyText = await r.text();
  if (!r.ok) return { ok: false, status: r.status, bodyText };
  const d = JSON.parse(bodyText);
  const text = (d.content || []).filter((c) => c.type === "text").map((c) => c.text).join("\n");
  return { ok: true, text };
}

async function callOpenAI(apiKey, model, prompt, imgB64) {
  const r = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { Authorization: `Bearer ${apiKey}`, "content-type": "application/json" },
    body: JSON.stringify({
      model,
      max_tokens: 700,
      messages: [
        {
          role: "user",
          content: [
            { type: "text", text: prompt },
            { type: "image_url", image_url: { url: `data:image/png;base64,${imgB64}` } },
          ],
        },
      ],
    }),
  });
  const bodyText = await r.text();
  if (!r.ok) return { ok: false, status: r.status, bodyText };
  const d = JSON.parse(bodyText);
  const text = d.choices?.[0]?.message?.content || "";
  return { ok: true, text };
}

async function callGemini(apiKey, model, prompt, imgB64) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`;
  const r = await fetch(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      contents: [
        {
          parts: [{ text: prompt }, { inline_data: { mime_type: "image/png", data: imgB64 } }],
        },
      ],
    }),
  });
  const bodyText = await r.text();
  if (!r.ok) return { ok: false, status: r.status, bodyText };
  const d = JSON.parse(bodyText);
  const text = d.candidates?.[0]?.content?.parts?.map((p) => p.text || "").join("\n") || "";
  return { ok: true, text };
}

const CALLERS = { anthropic: callAnthropic, openai: callOpenAI, gemini: callGemini };

module.exports = async (req, res) => {
  if (req.method !== "POST") {
    res.status(405).json({ error: "method_not_allowed" });
    return;
  }
  let body = req.body;
  if (typeof body === "string") {
    try { body = JSON.parse(body); } catch { body = {}; }
  }
  const { provider, apiKey, model, itemId } = body || {};

  if (!provider || !CALLERS[provider]) {
    res.status(400).json({ error: "bad_request", message: "provider must be one of: anthropic, openai, gemini" });
    return;
  }
  if (!apiKey || typeof apiKey !== "string" || apiKey.length < 8) {
    res.status(400).json({ error: "bad_request", message: "missing or malformed API key" });
    return;
  }
  if (!model || typeof model !== "string") {
    res.status(400).json({ error: "bad_request", message: "missing model name" });
    return;
  }
  const item = BY_ID[itemId];
  if (!item) {
    res.status(400).json({ error: "bad_request", message: "unknown item id" });
    return;
  }

  const imgPath = path.join(DATA_DIR, item.image);
  let imgB64;
  try {
    imgB64 = fs.readFileSync(imgPath).toString("base64");
  } catch {
    res.status(500).json({ error: "server_error", message: "could not load certified image" });
    return;
  }

  const prompt = buildPrompt(item);
  const t0 = Date.now();
  let result;
  try {
    result = await CALLERS[provider](apiKey, model, prompt, imgB64);
  } catch (e) {
    res.status(502).json({ error: "provider_unreachable", message: String(e && e.message || e) });
    return;
  }
  const seconds = (Date.now() - t0) / 1000;

  if (!result.ok) {
    const kind = classifyError(provider, result.status, result.bodyText);
    const messages = {
      invalid_api_key: "That API key was rejected by the provider. Check it's correct and active, then try again.",
      unsupported_model: `"${model}" does not accept image input. Pick a vision-capable model (e.g. a current Claude, GPT or Gemini model) and try again.`,
      model_not_found: `"${model}" was not recognised by ${provider}. Check the model name.`,
      provider_error: "The provider rejected the request.",
    };
    res.status(200).json({
      itemId: item.id, family: item.family, level: item.level,
      error: kind, message: messages[kind] || messages.provider_error,
      provider_status: result.status, provider_detail: (result.bodyText || "").slice(0, 400),
    });
    return;
  }

  const { pred, confidence } = parseAnswer(result.text, item);
  const correct = pred !== null && String(pred) === String(item.answer);
  res.status(200).json({
    itemId: item.id, family: item.family, level: item.level, question: item.question,
    gold: item.answer, certificate: item.certificate,
    pred, confidence, correct, seconds: Math.round(seconds * 10) / 10,
    raw: (result.text || "").slice(0, 4000),
  });
};
