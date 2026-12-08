"""Playwright end-to-end test of the whole live demo (default: https://thirdangle-study.vercel.app).

    python scripts/e2e_live.py [site-url]

Covers every tab and every button an evaluator can press, all ten puzzle types generated on the live
factory server, the batch zip, every image and link on the page, the server-asleep banner, and a phone-width
layout. No API key is typed anywhere (the Run-a-model provider path is tested by scripts/byok_live.js).
"""
from __future__ import annotations

import os
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

SITE = (sys.argv[1] if len(sys.argv) > 1 else "https://thirdangle-study.vercel.app").rstrip("/")
CHROME = next((p for p in ("/usr/bin/chromium", "/usr/bin/google-chrome-stable") if os.path.exists(p)), None)
FAMILIES = ["boltcircle", "routing", "spot", "scale", "impossible", "mirror", "match", "count", "section", "assembly"]
results: list[tuple[str, bool, str]] = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)


def status(url):
    try:
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0 e2e-check"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.headers.get("content-type", "")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # noqa: BLE001
        return str(e)[:60], ""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True) if CHROME else p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
        page = ctx.new_page()
        errors, failed_requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and errors.append("console: " + m.text))
        page.on("requestfailed", lambda r: failed_requests.append(r.url))
        page.on("response", lambda r: r.status >= 400 and failed_requests.append(f"{r.status} {r.url}"))

        t0 = time.time()
        page.goto(SITE + "/")
        page.wait_for_function("document.getElementById('svcpill').className.match(/online|down/)", timeout=150000)
        check("server status reaches a final state", "online" in page.get_attribute("#svcpill", "class"),
              f"{page.inner_text('#svcpill')} after {time.time() - t0:.0f}s")

        # hero + headline charts
        check("hero headline", "prove" in page.inner_text("h1.display"))
        for cid in ("hl-acc", "hl-bolt", "hl-cw"):
            check(f"chart {cid} drawn", page.locator(f"#{cid} rect").count() == 3)
        page.click(".judges summary")
        check("evaluator table opens", page.locator(".judges tbody tr").count() == 5)

        # factory: first task auto-generated
        page.wait_for_function("document.getElementById('f-out').style.display==='block' && !document.getElementById('f-gen').disabled", timeout=90000)
        check("first task auto-generated", page.locator("#f-gates .tick.ok").count() == 3)
        check("tiles: 10, one selected", page.locator("#f-tiles .tile").count() == 10
              and page.locator(".tile[aria-checked=true]").count() == 1)

        # every puzzle type, generated live
        for fam in FAMILIES:
            page.click(f".tile[data-f={fam}]")
            t = time.time()
            page.click("#f-gen")
            try:
                page.wait_for_function(f"!document.getElementById('f-gen').disabled && document.getElementById('f-meta').innerText.startsWith('{fam}')", timeout=90000)
                ok = page.locator("#f-gates .tick.ok").count() == 3 and page.inner_text("#f-caption").startswith("What am I looking at")
                img = page.evaluate("document.getElementById('f-img').naturalWidth")
                check(f"generate {fam}", ok and img > 0, f"{time.time() - t:.1f}s, img {img}px")
            except Exception as e:  # noqa: BLE001
                check(f"generate {fam}", False, str(e)[:100])

        # reveal + verdict + glossary
        if page.locator("#f-intwrap").is_visible():
            page.fill("#f-int", "1")
        else:
            page.locator("#f-opts button").first.click()
        page.click("#f-reveal")
        check("reveal shows verdict + proof", "Proof:" in page.inner_text("#f-ans") and "Certified answer" in page.inner_text("#f-ans"))
        check("certificate unblurred after reveal", "hidden" not in (page.get_attribute("#f-cert", "class") or ""))
        page.locator("a.qm[data-term=gates]").first.click()
        check("glossary pop-up", page.is_visible("#glossary") and "gates" in page.inner_text("#gtext").lower())
        page.click("#gclose")
        check("glossary closes", not page.is_visible("#glossary"))

        # download JSON
        with page.expect_download(timeout=15000) as dl:
            page.click("#f-json")
        check("download item JSON", dl.value.suggested_filename.endswith(".json"), dl.value.suggested_filename)

        # faults
        page.click("#f-fault")
        page.wait_for_selector("#f-faults .banner", timeout=90000)
        check("inject faults: 3/3 rejected", page.inner_text("#f-faults .banner").startswith("3 / 3"))
        check("guide completes", page.is_visible("#gdone"))

        # slow-task warning
        page.click(".tile[data-f=spot]")
        page.click("#f-more summary")
        page.click("#f-level button[data-l='4']")
        check("slow-task warning", "takes about" in page.inner_text("#f-expect"))

        # batch + zip
        page.click("#b-run")
        page.wait_for_selector("#b-out", state="visible", timeout=240000)
        stats = page.inner_text("#b-stats")
        check("batch: 10/10 passed", "10/10" in stats, stats.replace("\n", " ")[:80])
        check("batch: 10 thumbnails", page.locator("#b-thumbs .thumb").count() == 10)
        zurl = page.get_attribute("#b-zip", "href")
        code, ctype = status(zurl)
        check("batch zip downloads", code == 200 and "zip" in ctype, f"{code} {ctype}")

        # gallery
        page.click(".tab[data-view=gallery]")
        page.wait_for_selector(".gcard", timeout=20000)
        n = page.locator(".gcard").count()
        broken = page.evaluate("[...document.querySelectorAll('.gcard img')].filter(i=>i.complete && i.naturalWidth===0).length")
        check("gallery: 15 items", n == 15, str(n))
        check("gallery: proof lines", page.locator(".gcard .meta").first.inner_text().startswith("Proof:"))
        page.locator("a.regen").nth(1).click()
        page.wait_for_function("!document.getElementById('f-gen').disabled && document.querySelector('.tab.sel').dataset.view==='factory'", timeout=90000)
        check("gallery → generate a fresh one", page.inner_text("#f-meta").startswith(page.eval_on_selector("#f-family", "e=>e.value")))

        # leaderboard
        page.click(".tab[data-view=board]")
        page.wait_for_function("document.querySelectorAll('#chart-overall g').length>0", timeout=20000)
        check("leaderboard charts", page.locator("#familygrid .famcard").count() == 5 and page.locator("#chart-level path").count() >= 3)
        check("leaderboard table", page.locator("#table-overall tbody tr").count() == 3)

        # run-a-model tab (no key typed)
        page.click(".tab[data-view=byok]")
        page.click("#run")
        check("run-a-model validation", page.inner_text("#setupmsg") == "Enter a model name.")
        page.select_option("#provider", "gemini")
        check("run-a-model hint switches", "Gemini" in page.inner_text("#modelhint"))

        # tab indicator lines up with the selected tab
        page.click(".tab[data-view=gallery]")
        page.wait_for_timeout(500)
        d = page.evaluate("Math.abs(document.querySelector('.tabind').getBoundingClientRect().left - document.querySelector('.tab.sel').getBoundingClientRect().left)")
        check("tab highlight follows selection", d < 2, f"{d:.1f}px")

        # every image + link on the page
        bad_imgs = page.evaluate("[...document.images].filter(i=>i.complete && i.naturalWidth===0 && i.src && !i.src.startsWith('data:')).map(i=>i.src)")
        check("no broken images", not bad_imgs, ", ".join(bad_imgs)[:200])
        links = page.evaluate("[...new Set([...document.querySelectorAll('a[href]')].map(a=>a.href).filter(h=>h.startsWith('http') && !h.includes('#')))]")
        for url in links:
            code, _ = status(url)
            check(f"link {url[:70]}", code in (200, 301, 302), str(code))
        code, _ = status(SITE + "/quiz")
        check("human quiz page", code == 200, str(code))

        check("no JS errors on the page", not errors, "; ".join(errors)[:300])
        real_fail = [u for u in failed_requests if "favicon" not in u]
        check("no failed requests", not real_fail, "; ".join(real_fail)[:300])
        ctx.close()

        # phone width
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        page = ctx.new_page()
        page.goto(SITE + "/")
        page.wait_for_function("document.getElementById('f-out').style.display==='block'", timeout=120000)
        sw = page.evaluate("document.documentElement.scrollWidth")
        check("phone: no sideways scroll", sw <= 390, f"scrollWidth {sw}")
        check("phone: tiles 3 per row", page.evaluate("getComputedStyle(document.getElementById('f-tiles')).gridTemplateColumns.split(' ').length") == 3)
        ctx.close()

        # server asleep (API pointed at a dead port): banner on every tab
        ctx = browser.new_context(viewport={"width": 1400, "height": 900})
        page = ctx.new_page()
        page.goto(SITE + "/?api=http://127.0.0.1:9#gallery")
        page.wait_for_selector("#svcbar.waking", timeout=20000)
        check("asleep: 'waking, nothing is broken' banner", "Nothing is broken" in page.inner_text("#svcbar"))
        page.click(".tab[data-view=factory]")
        page.wait_for_selector("#f-premade", state="visible", timeout=20000)
        check("asleep: ready-made task shown", page.is_visible("#f-out"))
        ctx.close()
        browser.close()

    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    for name, _, detail in failed:
        print(f"  FAILED: {name} {detail}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
