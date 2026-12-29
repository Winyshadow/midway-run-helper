"""Smoke tests for the helper page. Needs:  pip install playwright  then  playwright install chromium

Run:  python tests/test_app.py

Checks:
  1. The page loads with no script errors, on desktop and phone widths, with no sideways scroll.
  2. Every item in every hero's buy order is an antique or has a recipe in REC.
  3. In-game view: Cog tracker maths, hero -> souvenir -> items, and "Bought" works.
  4. Live mode (through tests/mock_gsi.py): Hoodwink is picked automatically and owned parts tick.
  5. The "Data checked" card and the top-souvenir badge (filled in by tools/daily_update.py).
"""
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "app" / "index.html").as_uri()
OK = True


def check(cond, msg):
    global OK
    print(("PASS " if cond else "FAIL ") + msg)
    OK = OK and cond


def offline_only(route):
    # Block fonts and icons so the test doesn't depend on the internet.
    route.continue_() if route.request.url.startswith("file:") else route.abort()


with sync_playwright() as p:
    browser = p.chromium.launch()

    # 1 + 2: static page
    for w, h in [(1300, 900), (390, 844)]:
        pg = browser.new_page(viewport={"width": w, "height": h})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("**/*", offline_only)
        pg.goto(PAGE)
        pg.wait_for_timeout(500)
        if w == 1300:
            pg.fill('.cog [data-cog=bank]', '1240'); pg.fill('.cog [data-cog=pts]', '15')
            pg.click('[data-cown=largo]'); pg.click('[data-cown=sniper]'); pg.click('[data-cclear="1"]'); pg.click('[data-cdiff="2"]'); pg.click('[data-cwin]')
            out = pg.inner_text('#cogout')
            check(pg.input_value('[data-cog=bank]') == '1294' and '2,004' in out and 'of 10,120' in out and '142' in out and '710' in out,
                  "Cog tracker math (bank 1294, 15 pts, 2 heroes, Joker: 2,004 of 10,120 earned, 142 runs, 710 spent)")
            check(pg.locator('[data-cown]').count() == 22, "tracker lists all 22 paid heroes")
            pg.click('.rdata summary')
            check('Data checked' in pg.inner_text('.rdata') and pg.locator('.rdata li').count() >= 1,
                  "home screen shows when the data was last checked and what changed")
        pg.click('[data-rhero="sniper"]')
        check(pg.locator('.rbadge.top').count() == 1 and "Wins most to start with" in pg.inner_text('.rbest'),
              f"top starting souvenirs are shown at {w}px")
        check(pg.locator('.rsouv').first.get_attribute('data-rsouv') == 'training-scope' and pg.locator('.rstars').count() == 4,
              f"souvenirs are sorted by rating, with stars, at {w}px")
        check('Win rate by medal' in pg.inner_text('.rhcard') and 'Shrapnel' in pg.inner_text('.rhcard'),
              f"hero card shows medal win rates and skill order at {w}px")
        check('Overworld tickets' in pg.inner_text('.rhcard'), f"hero card lists the hero's overworld tickets at {w}px")
        pg.click('[data-rnew="1"]')
        check(pg.locator('.rhero').count() >= 25 and pg.locator('.rsouv').count() == 0, f"New run goes back to hero selection at {w}px")
        pg.click('[data-rhero="sniper"]', force=True)   # the selected tile sways on its strings
        pg.click('[data-rstep="tickets"]')
        n_cards = pg.locator('.tcard').count()
        check(n_cards >= 8 and pg.locator('.thero').count() >= 25, f"Tickets screen lists tickets and every hero at {w}px")
        first = pg.locator('.tcard').first.get_attribute('data-ttok')
        pg.click(f'[data-ttok="{first}"]')
        shown = pg.locator('.thero')
        check(shown.count() >= 1 and all(shown.nth(i).locator('.tchip.on').count() >= 1 for i in range(shown.count())),
              f"picking a ticket shows only heroes that give it at {w}px")
        pg.click('[data-tclear="1"]')
        if pg.locator('[data-tact="1"]').count():
            pg.click('[data-tact="1"]')
            check(pg.locator('.tcard').count() >= 8, f"Act 1 tickets at {w}px")
            pg.click('[data-tact="2"]')
        # Squads screen
        pg.click('[data-rstep="squads"]')
        cards = pg.locator('.sqcard')
        check(cards.count() >= 2 and pg.locator('.sqm').count() == 4 * cards.count()
              and pg.locator('.sqm .sqi li').count() >= 3 * pg.locator('.sqm').count(),
              f"Squads screen shows the Insanity record and a suggested squad, each hero with build items, at {w}px")
        check(pg.locator('.sqtl').count() >= 3 and pg.locator('.sqrole').count() == 4 and pg.locator('.sqrole li').count() >= 12
              and pg.locator('.sqt.good').count() >= 3,
              f"Squads screen shows the hard-difficulty tier list, best heroes per role and most-won teams at {w}px")
        pg.click('[data-sqd="6"]')
        check('Suggested squad for Insanity' in pg.inner_text('.sqcard.sugg h3') and 'on Insanity' in pg.inner_text('.sqroles'),
              f"difficulty filter switches the squad and roles to Insanity at {w}px")
        pg.click('[data-sqd="5"]')
        k = pg.locator('.sqcard.sugg .sqopen').first.get_attribute('data-rhero')
        nm = pg.evaluate(f"document.querySelector('.sqcard.sugg .sqh[data-rhero=\\'{k}\\'] b').textContent")
        pg.click('.sqcard.sugg .sqopen >> nth=0')
        check(nm in pg.inner_text('.rtop') and pg.locator('.rsouv').count() >= 1,
              f"a squad member opens that hero's build at {w}px")
        pg.click('[data-rstep="tickets"]')
        pg.click('[data-rhero="sniper"]')
        pg.click('[data-rsouv="training-scope"]')
        check('No boots in this build' in pg.inner_text('.ralso') and pg.locator('.ri.alt .lv.wip').count() >= 1 and pg.locator('.ri.alt').count() >= 5,
              f"'Also good' list with a boots suggestion at {w}px")
        pg.click('.ri.alt .rhd >> nth=0')
        check(pg.locator('.ri.alt.open .rtree').count() == 1, f"an 'Also good' item opens its recipe at {w}px")
        pg.click('[data-rstep="hero"]'); pg.click('[data-rhero="mars"]'); pg.click('.rsouv >> nth=0')
        check(pg.locator('.ri.alt').count() >= 1, f"heroes without late-game data still get 'Also good' items at {w}px")
        pg.click('[data-rstep="hero"]')
        pg.click('[data-rhero="sniper"]')
        pg.click('[data-rstep="hero"]')
        pg.click('[data-rhero="wr"]')
        pg.fill('.rperk [data-cog=pts]', '40')
        check('Carry setup' in pg.inner_text('#perkout') and '8/8' in pg.inner_text('#perkout'),
              f"souvenir screen shows the upgrade-point plan at {w}px (Windranger, 40 pts = Carry setup)")
        pg.fill('.rperk [data-cog=pts]', '15')
        pg.click('[data-rstep="hero"]')
        for hero in ["invoker", "mars", "wr"]:
            pg.click('[data-rhero="%s"]' % hero); pg.click(".rsouv >> nth=0")
            check(pg.locator(".rnext").count() == 1, f"new hero {hero} has a build at {w}px")
            pg.click('[data-rstep="hero"]')
        pg.click('[data-rhero="sniper"]')
        pg.click(".rsouv >> nth=0")
        check(pg.locator(".rnext").count() == 1, f"in-game view shows a next buy at {w}px")
        pg.click(".rbuy")
        check(pg.locator(".ri.done").count() == 1, f"Bought moves the item down the list at {w}px")
        pg.click('[data-view="full"]')
        for hero in ["hoodwink", "lc", "cm"]:
            pg.evaluate(f"document.querySelector('[data-hero=\"{hero}\"]').click()")
            pg.evaluate("document.querySelector('[data-tab=\"items\"]').click()")
            pg.wait_for_timeout(150)
        check(not errs, f"no script errors at {w}px {errs}")
        check(not pg.evaluate("document.documentElement.scrollWidth>innerWidth"), f"no sideways scroll at {w}px")
        if w == 1300:
            missing = pg.evaluate("""()=>{const M=window.__mwm,m=new Set();
              for(const k in M.H)for(const p of M.H[k].paths)for(const b of p.buy)if(!M.ant(b)&&!M.recId(b))m.add(b);return [...m]}""")
            check(not missing, f"every buy-order item has a recipe {missing}")
        pg.close()

    # 3: live mode
    srv = subprocess.Popen([sys.executable, str(ROOT / "tests" / "mock_gsi.py")])
    time.sleep(1.2)
    try:
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("http://localhost:3011/")
        pg.wait_for_timeout(2500)
        check("Hoodwink" in pg.inner_text(".rtop"), "live mode switched the in-game view to Hoodwink")
        check("Live" in pg.inner_text(".rlive"), "live pill shows Live")
        pg.click('[data-rsouv="conifer-caltrops"]')  # a build that starts with Force Boots
        pg.wait_for_timeout(300)
        ticked = pg.eval_on_selector_all(".rnext .rc.seen, .rparts .rc.seen", "e=>e.length")
        check(ticked > 0, f"owned parts ticked automatically ({ticked})")
        check("gold" in pg.inner_text(".rnext .goldnow"), "next buy shows your gold")
        check(not errs, f"no script errors in live mode {errs}")
    finally:
        srv.terminate()
    browser.close()

print("\nAll good." if OK else "\nSomething failed, see above.")
sys.exit(0 if OK else 1)
