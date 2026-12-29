"""Read today's Midway of Madness stats from dotacounterpick.com with a headless browser.

Needs:  pip install playwright  then  playwright install chromium
Run:    python tools/scrape.py scrape.json

Writes {runs, updated, heroes:{Name:{tier,str,wr,pick}}, souvenirs:{Name:[best first]}}.
Exits with code 1 (and writes nothing) if the page could not be read, so the daily job
can carry on with the game-file data alone.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://dotacounterpick.com/midway-of-madness"
JS = Path(__file__).with_name("scrape_dotacounterpick.js")


def main(out):
    code = "\n".join(l for l in JS.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("//"))
    full = lambda d: (sum(1 for h in d.get("heroes", {}).values() if h.get("mates")) >= 20
                      and len(d.get("souvenirs", {})) >= 20 and len(d.get("hard", {})) >= 3)
    data = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 1000},
                                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                           "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        try:
            # The page is readable before its buttons work, so wait for the network to settle, and try again once
            # (fresh load, longer wait) if the hero cards or souvenirs came back empty.
            for attempt, settle in ((1, 4000), (2, 12000)):
                page.goto(URL, wait_until="networkidle", timeout=90000)
                page.wait_for_function("document.querySelector('main') && document.querySelector('main').innerText.includes('TIER LIST')",
                                       timeout=60000)
                page.wait_for_timeout(settle)
                data = page.evaluate(code)
                if full(data):
                    break
                print(f"Attempt {attempt}: page not fully read yet, trying again")
        finally:
            browser.close()
    n = len(data.get("heroes", {}))
    if n < 20:
        print(f"Only {n} heroes read from {URL}; not writing {out}")
        return 1
    Path(out).write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{n} heroes, {len(data.get('souvenirs', {}))} souvenir lists, {data.get('runs')} runs -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "scrape.json"))
