// Bring-your-own-key evaluator. Runs ONE certified Third Angle item against a model the
// visitor names, using an API key they paste in. The key is forwarded to the provider for
// this single request only: never written to disk, a database or a log line.
const fs = require("fs");
const path = require("path");

const DATA_DIR = path.join(__dirname, "..", "byok_data");
const ITEMS = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "items.json"), "utf8"));
const BY_ID = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
// Bolt circle is our worst family (v4: Gemini 1/24, GPT-6 Luna 2/24). These four worked
// examples (thirdangle.teach, disjoint seeds from every certified item) demonstrate a counting
// *method*, not an answer -- "coach it first" sends them before the real question, to let a
// visitor see live whether that closes the gap.
const TEACH_EXAMPLES = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "teach_examples.json"), "utf8"));

const FORMAT =
  "\n\nThink it through, then end your reply with exactly one final line in this format:\n" +
  "ANSWER: <your answer> | CONFIDENCE: <integer 0-100, your probability of being correct>";

function buildPrompt(item) {
  return item.question + FORMAT;
}

// Builds the ordered (text, imgB64|null) parts for one call: worked examples (if coached) then
// the real item. Each caller below turns this into its provider's multi-part message shape.
function buildParts(item, coach) {
  const parts = [];
  if (coach && item.family === "boltcircle") {
    for (const ex of TEACH_EXAMPLES) {
      const imgB64 = fs.readFileSync(path.join(DATA_DIR, ex.image)).toString("base64");
      parts.push({ text: `Worked example (level ${ex.level}):\n${ex.solution}`, imgB64 });
    }
  }
  const imgB64 = fs.readFileSync(path.join(DATA_DIR, item.image)).toString("base64");
  const label = coach ? "Now the one to answer, using the same method:\n" : "";
  parts.push({ text: label + buildPrompt(item), imgB64 });
  return parts;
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
  if (status === 429) return "rate_limited";
  if (status === 529 || status === 503 || low.includes("overloaded")) return "provider_overloaded";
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

// Each caller takes `parts`: [{text, imgB64}, ...] in the order they should appear, built by
// buildParts() above (worked examples first when coached, the real question last).

const MAX_OUT = 2000;          // room to "think it through" and still reach the ANSWER line
const PROVIDER_TIMEOUT = 50000; // stay under Vercel's 60 s limit so we can still answer with JSON

function timed(url, opts) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), PROVIDER_TIMEOUT);
  return fetch(url, { ...opts, signal: ctl.signal }).finally(() => clearTimeout(t));
}

async function callAnthropic(apiKey, model, parts) {
  const content = [];
  for (const p of parts) {
    content.push({ type: "image", source: { type: "base64", media_type: "image/png", data: p.imgB64 } });
    content.push({ type: "text", text: p.text });
  }
  const r = await timed("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "x-api-key": apiKey, "anthropic-version": "2023-06-01", "content-type": "application/json" },
    body: JSON.stringify({ model, max_tokens: MAX_OUT, messages: [{ role: "user", content }] }),
  });
  const bodyText = await r.text();
  if (!r.ok) return { ok: false, status: r.status, bodyText };
  const d = JSON.parse(bodyText);
  const text = (d.content || []).filter((c) => c.type === "text").map((c) => c.text).join("\n");
  return { ok: true, text, truncated: d.stop_reason === "max_tokens" };
}

async function callOpenAI(apiKey, model, parts) {
  const content = [];
  for (const p of parts) {
    content.push({ type: "text", text: p.text });
    content.push({ type: "image_url", image_url: { url: `data:image/png;base64,${p.imgB64}` } });
  }
  // max_completion_tokens: current OpenAI models reject the older max_tokens parameter
  const r = await timed("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { Authorization: `Bearer ${apiKey}`, "content-type": "application/json" },
    body: JSON.stringify({ model, max_completion_tokens: MAX_OUT, messages: [{ role: "user", content }] }),
  });
  const bodyText = await r.text();
  if (!r.ok) return { ok: false, status: r.status, bodyText };
  const d = JSON.parse(bodyText);
  const text = d.choices?.[0]?.message?.content || "";
  return { ok: true, text, truncated: d.choices?.[0]?.finish_reason === "length" };
}

async function callGemini(apiKey, model, parts) {
  const geminiParts = [];
  for (const p of parts) {
    geminiParts.push({ text: p.text });
    geminiParts.push({ inline_data: { mime_type: "image/png", data: p.imgB64 } });
  }
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`;
  const r = await timed(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ contents: [{ parts: geminiParts }] }),
  });
  const bodyText = await r.text();
  if (!r.ok) return { ok: false, status: r.status, bodyText };
  const d = JSON.parse(bodyText);
  const text = d.candidates?.[0]?.content?.parts?.map((p) => p.text || "").join("\n") || "";
  return { ok: true, text, truncated: d.candidates?.[0]?.finishReason === "MAX_TOKENS" };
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
  const { provider, apiKey, model, itemId, coach } = body || {};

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

  let parts;
  try {
    parts = buildParts(item, !!coach);
  } catch {
    res.status(500).json({ error: "server_error", message: "could not load certified image" });
    return;
  }

  const t0 = Date.now();
  let result;
  try {
    result = await CALLERS[provider](apiKey, model, parts);
    // one automatic retry when the provider says it's overloaded (Gemini 503 "high demand", Anthropic 529),
    // only if there's still time left inside Vercel's 60 s limit
    if (!result.ok && [503, 529].includes(result.status) && Date.now() - t0 < 15000) {
      await new Promise(r => setTimeout(r, 2500));
      result = await CALLERS[provider](apiKey, model, parts);
    }
  } catch (e) {
    const timedOut = e && e.name === "AbortError";
    res.status(200).json({
      itemId: item.id, family: item.family, level: item.level,
      error: timedOut ? "timeout" : "provider_unreachable",
      message: timedOut ? `The model took longer than ${PROVIDER_TIMEOUT / 1000} s on this item.` : `Couldn't reach ${provider}: ${String(e && e.message || e)}`,
    });
    return;
  }
  const seconds = (Date.now() - t0) / 1000;

  if (!result.ok) {
    const kind = classifyError(provider, result.status, result.bodyText);
    const messages = {
      invalid_api_key: "That API key was rejected by the provider. Check it's correct and active, then try again.",
      unsupported_model: `"${model}" does not accept image input. Pick a vision-capable model (e.g. a current Claude, GPT or Gemini model) and try again.`,
      model_not_found: `"${model}" was not recognised by ${provider}. Check the model name.`,
      rate_limited: "The provider is rate-limiting this key (too many requests). Wait a moment and retry.",
      provider_overloaded: "The provider is overloaded right now. Retry in a moment.",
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
    gold: item.answer, certificate: item.certificate, coached: !!coach && item.family === "boltcircle",
    pred, confidence, correct, seconds: Math.round(seconds * 10) / 10, truncated: !!result.truncated,
    raw: (result.text || "").slice(0, 4000),
  });
};
