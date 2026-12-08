// Real-provider test of the "Run a model" evaluator (webstudy/api/evaluate.js), called directly — the same code
// Vercel runs. Keys come from .env (git-ignored) and are never printed.
//   node scripts/byok_live.js <provider> <model> [items=5] [--coach] [--key=bad]
// provider: anthropic | openai | gemini.  Items are one per family from the certified v4 sample.
const fs = require("fs");
const path = require("path");
const evaluate = require(path.join(__dirname, "..", "webstudy", "api", "evaluate.js"));
const ITEMS = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "webstudy", "byok_data", "items.json"), "utf8"));

const [provider, model, nArg] = process.argv.slice(2).filter(a => !a.startsWith("--"));
const coach = process.argv.includes("--coach");
const badKey = process.argv.includes("--key=bad");
const env = fs.existsSync(".env") ? Object.fromEntries(fs.readFileSync(".env", "utf8").split(/\r?\n/)
  .filter(l => l.includes("=")).map(l => [l.slice(0, l.indexOf("=")).trim(), l.slice(l.indexOf("=") + 1).trim()])) : {};
const KEYVAR = { anthropic: "ANTHROPIC_API_KEY", openai: "OPENAI_API_KEY", gemini: "GEMINI_API_KEY" }[provider];
const apiKey = badKey ? "invalid-key-for-testing-123" : (env[KEYVAR] || process.env[KEYVAR]);
if (!provider || !model || !apiKey) { console.error(`usage: node scripts/byok_live.js <provider> <model> [n]   (needs ${KEYVAR || "a key"} in .env)`); process.exit(2); }

function call(body) {
  return new Promise(resolve => {
    const res = { statusCode: 200, status(c) { this.statusCode = c; return this; }, json(o) { resolve({ status: this.statusCode, body: o }); } };
    evaluate({ method: "POST", body: JSON.stringify(body) }, res);
  });
}

(async () => {
  const fams = [...new Set(ITEMS.map(i => i.family))].sort();
  const n = +(nArg || 5);
  const pick = coach ? ITEMS.filter(i => i.family === "boltcircle").slice(0, n)
                     : fams.flatMap(f => ITEMS.filter(i => i.family === f).slice(0, Math.ceil(n / fams.length))).slice(0, n);
  let ok = 0, right = 0, errs = 0;
  for (const it of pick) {
    const t0 = Date.now();
    const { status, body } = await call({ provider, apiKey, model, itemId: it.id, coach });
    const secs = ((Date.now() - t0) / 1000).toFixed(1);
    if (body.error) {
      errs++;
      console.log(`${it.id.padEnd(20)} HTTP ${status}  ERROR ${body.error}: ${body.message}` +
        (body.provider_status ? `  [provider ${body.provider_status}: ${String(body.provider_detail || "").replace(/\s+/g, " ").slice(0, 160)}]` : ""));
      if (["invalid_api_key", "model_not_found", "unsupported_model"].includes(body.error)) break;
      continue;
    }
    ok++; if (body.correct) right++;
    const tail = String(body.raw || "").trim().split("\n").pop().slice(0, 70);
    console.log(`${it.id.padEnd(20)} gold=${String(body.gold).padEnd(10)} pred=${String(body.pred).padEnd(10)} conf=${String(body.confidence).padEnd(4)} ` +
      `${body.correct ? "✓" : "✗"} ${secs}s${body.truncated ? " TRUNCATED" : ""}${body.coached ? " coached" : ""}  last line: ${tail}`);
  }
  console.log(`--> ${provider}/${model}: ${ok} answered (${right} correct), ${errs} errors`);
})();
