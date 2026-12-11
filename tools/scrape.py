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
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 1000},
                                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                           "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        try:
            page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_function("document.querySelector('main') && document.querySelector('main').innerText.includes('TIER LIST')",
                                   timeout=60000)
            page.wait_for_timeout(1500)
            data = page.evaluate(code)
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
