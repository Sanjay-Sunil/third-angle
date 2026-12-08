// Local stand-in for Vercel: serves webstudy/ statically and runs webstudy/api/evaluate.js at /api/evaluate,
// with the same req/res shape Vercel gives it. For testing the "Run a model" tab without deploying.
//   node scripts/dev_server.js [port]      then open http://localhost:<port>/
const http = require("http");
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..", "webstudy");
const evaluate = require(path.join(ROOT, "api", "evaluate.js"));
const PORT = +(process.argv[2] || 8790);
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".png": "image/png",
  ".css": "text/css", ".svg": "image/svg+xml" };

http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://x");
  if (url.pathname === "/api/evaluate") {
    let raw = "";
    for await (const chunk of req) raw += chunk;
    req.body = raw;
    res.status = (code) => { res.statusCode = code; return res; };
    res.json = (obj) => { res.setHeader("content-type", "application/json"); res.end(JSON.stringify(obj)); };
    try { await evaluate(req, res); }
    catch (e) { res.statusCode = 500; res.end(JSON.stringify({ error: "server_error", message: String(e) })); }
    return;
  }
  let p = path.normalize(path.join(ROOT, decodeURIComponent(url.pathname)));
  if (!p.startsWith(ROOT)) { res.statusCode = 403; return res.end(); }
  if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, "index.html");
  if (!fs.existsSync(p) && fs.existsSync(p + ".html")) p += ".html";   // cleanUrls, like vercel.json
  if (!fs.existsSync(p)) { res.statusCode = 404; return res.end("not found"); }
  res.setHeader("content-type", TYPES[path.extname(p)] || "application/octet-stream");
  fs.createReadStream(p).pipe(res);
}).listen(PORT, () => console.log(`dev server on http://localhost:${PORT}`));
