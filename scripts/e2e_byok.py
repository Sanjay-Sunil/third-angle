"""Playwright end-to-end test of the "Run a model" tab, with the evaluator's replies simulated.

Needs: pip install playwright; a Chromium (system /usr/bin/chromium is used if present); the dev server:
    node scripts/dev_server.js 8790 &
    python scripts/e2e_byok.py [http://localhost:8790]
No API key is used: /api/evaluate is intercepted, so this tests the page, not the providers
(scripts/byok_live.js tests the real providers with your own key).
"""
from __future__ import annotations

import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8790").rstrip("/")
CHROME = next((p for p in ("/usr/bin/chromium", "/usr/bin/google-chrome-stable") if os.path.exists(p)), None)
FAKE_KEY = "sk-test-not-a-real-key"
results: list[tuple[str, bool, str]] = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))


def ok_reply(body, correct=True, delay=0.0):
    time.sleep(delay)
    gold = "42"
    return {"itemId": body["itemId"], "family": body["itemId"].split("-")[0], "level": 1, "gold": gold,
            "pred": gold if correct else "41", "confidence": 90, "correct": correct, "seconds": 1.2,
            "coached": bool(body.get("coach")) and body["itemId"].startswith("boltcircle"), "certificate": {}}


def open_tab(page):
    page.goto(BASE + "/#byok")
    page.wait_for_selector("#view-byok.sel", timeout=10000)


def fill(page, model="claude-test", key=FAKE_KEY, count="5", provider="anthropic", coach=False):
    page.select_option("#provider", provider)
    page.fill("#model", model)
    page.fill("#apikey", key)
    page.select_option("#count", count)
    if coach != page.is_checked("#coach"):
        page.click("#coach")


def run_case(browser, name, handler, setup, expect):
    ctx = browser.new_context(viewport={"width": 1200, "height": 900})
    page = ctx.new_page()
    errors, bodies = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def route(r):
        body = json.loads(r.request.post_data or "{}")
        bodies.append(body)
        handler(r, body, len(bodies))
    page.route("**/api/evaluate", route)
    open_tab(page)
    setup(page)
    try:
        expect(page, bodies)
    except Exception as e:  # noqa: BLE001
        check(name, False, f"exception: {e}")
    check(f"{name}: no page errors", not errors, "; ".join(errors)[:200])
    ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True) if CHROME else p.chromium.launch()

        # 1. validation messages, no request sent
        def validation(page, bodies):
            page.fill("#model", ""); page.click("#run")
            check("validation: empty model", page.inner_text("#setupmsg") == "Enter a model name.", page.inner_text("#setupmsg"))
            page.fill("#model", "x"); page.fill("#apikey", ""); page.click("#run")
            check("validation: empty key", page.inner_text("#setupmsg") == "Enter an API key.", page.inner_text("#setupmsg"))
            check("validation: nothing sent", not bodies)
        run_case(browser, "validation", lambda r, b, n: r.abort(), lambda page: None, validation)

        # 2. a full 5-item run, mixed results
        def full(page, bodies):
            page.click("#run")
            page.wait_for_selector("#banner .banner.good", timeout=20000)
            rows = page.locator("#rows tr").count()
            check("run: 5 rows", rows == 5, str(rows))
            fams = {b["itemId"].split("-")[0] for b in bodies}
            check("run: one item per family", len(fams) == 5, ",".join(sorted(fams)))
            check("run: request fields", all({"provider", "apiKey", "model", "itemId", "coach"} <= b.keys() for b in bodies))
            check("run: score shown", page.inner_text("#frac").startswith("3 / 5"), page.inner_text("#frac"))
            check("run: buttons reset", page.is_enabled("#run") and not page.is_visible("#stop"))
        run_case(browser, "run", lambda r, b, n: r.fulfill(json=ok_reply(b, correct=n % 2 == 1)),
                 lambda page: fill(page), full)

        # 3. coach toggle reaches the server and marks bolt-circle rows
        def coach(page, bodies):
            page.click("#run"); page.wait_for_selector("#banner .banner.good", timeout=20000)
            check("coach: flag sent", all(b["coach"] is True for b in bodies))
            check("coach: bolt-circle row marked", "🎓" in page.inner_text("#rows"))
        run_case(browser, "coach", lambda r, b, n: r.fulfill(json=ok_reply(b)), lambda page: fill(page, coach=True), coach)

        # 4. provider error stops the run with a readable banner
        def bad_key(page, bodies):
            page.click("#run"); page.wait_for_selector("#banner .banner.bad", timeout=20000)
            check("invalid key: banner", "API key was rejected" in page.inner_text("#banner"), page.inner_text("#banner")[:120])
            check("invalid key: stops after first item", len(bodies) == 1, str(len(bodies)))
        run_case(browser, "invalid key",
                 lambda r, b, n: r.fulfill(json={"itemId": b["itemId"], "error": "invalid_api_key",
                                                 "message": "That API key was rejected by the provider. Check it's correct and active, then try again."}),
                 lambda page: fill(page), bad_key)

        # 5. a transient error on one item (rate limit) should not end the whole run
        def transient(page, bodies):
            page.click("#run")
            page.wait_for_function("document.querySelector('#banner .banner')", timeout=20000)
            check("transient error: run continues past it", len(bodies) == 5, f"{len(bodies)} requests sent")
        run_case(browser, "transient",
                 lambda r, b, n: r.fulfill(json={"itemId": b["itemId"], "error": "rate_limited",
                                                 "message": "The provider is rate-limiting this key."} if n == 2 else ok_reply(b)),
                 lambda page: fill(page), transient)

        # 6. network failure
        def net(page, bodies):
            page.click("#run"); page.wait_for_selector("#banner .banner.bad", timeout=20000)
            check("network failure: message", "reach" in page.inner_text("#banner").lower(), page.inner_text("#banner")[:120])
        run_case(browser, "network", lambda r, b, n: r.abort(), lambda page: fill(page), net)

        # 7. Vercel timeout (504 HTML page instead of JSON)
        def gateway(page, bodies):
            page.click("#run"); page.wait_for_selector("#banner .banner", timeout=20000)
            rows = page.inner_text("#rows")
            check("gateway timeout: row says it timed out", "60-second" in rows, rows[:140])
            check("gateway timeout: run continues, skips counted", len(bodies) == 5 and "skipped" in page.inner_text("#banner"), str(len(bodies)))
        run_case(browser, "gateway",
                 lambda r, b, n: r.fulfill(status=504, body="<html>FUNCTION_INVOCATION_TIMEOUT</html>", content_type="text/html"),
                 lambda page: fill(page), gateway)

        # 8. Stop mid-run
        def stop(page, bodies):
            page.click("#run"); page.wait_for_selector("#rows tr", timeout=10000)
            page.click("#stop")
            page.wait_for_function("!document.getElementById('run').disabled", timeout=20000)
            check("stop: halts early", len(bodies) < 5, f"{len(bodies)} requests sent")
        run_case(browser, "stop", lambda r, b, n: r.fulfill(json=ok_reply(b, delay=1.0)), lambda page: fill(page), stop)

        # 9. server asleep: a banner on every tab says it's waking, not broken (API pointed at a dead port)
        ctx = browser.new_context(viewport={"width": 1200, "height": 900})
        page = ctx.new_page()
        page.goto(BASE + "/?api=http://127.0.0.1:9#gallery")
        page.wait_for_selector("#svcbar.waking", timeout=15000)
        txt = page.inner_text("#svcbar")
        check("asleep: waking banner on gallery tab", "waking up" in txt and "Nothing is broken" in txt, txt[:90])
        check("asleep: top-bar pill says waking", "waking" in page.get_attribute("#svcpill", "class"))
        page.click(".tab[data-view=board]")
        check("asleep: banner still shown on leaderboard", page.is_visible("#svcbar"))
        ctx.close()
        # 10. server awake: no banner, pill says live (needs the factory API on :7860)
        ctx = browser.new_context(viewport={"width": 1200, "height": 900})
        page = ctx.new_page()
        page.goto(BASE + "/?api=http://localhost:7860")
        page.wait_for_function("document.getElementById('svcpill').className.includes('online')", timeout=15000)
        check("awake: pill says live, no banner", page.is_hidden("#svcbar"))
        ctx.close()

        # 11. provider switch updates the hint
        def hint(page, bodies):
            page.select_option("#provider", "gemini")
            check("hint: gemini", "Gemini" in page.inner_text("#modelhint"))
            page.select_option("#provider", "openai")
            check("hint: openai", "image input" in page.inner_text("#modelhint"))
        run_case(browser, "hint", lambda r, b, n: r.abort(), lambda page: None, hint)

        browser.close()
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
