"""Work out recipes for each hero's regular shop items.

Reads:   tools/shop_pools.json  (hero -> Dota item keys, from the game files' m_Items lists)
         app/index.html          (to see which recipes the REC table already has)
Fetches: OpenDota's item constants (current Dota recipes and costs) from GitHub
Writes:  tools/shop_items_out.json with
           new     - REC entries still missing:  id: [name, cost, [component ids], recipe scroll]
           imap    - app id -> Steam icon file name, where they differ
           gsimap  - Dota (GSI) item name -> app id, where they differ
           heroes  - hero -> list of app item ids (the SHOP table)

tools/daily_update.py does the same work and writes the results straight into app/index.html.
Entries already in REC are kept as they are, because those carry Midway prices.

Run:  python tools/build_shop_items.py
"""
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ITEMS_URL = "https://raw.githubusercontent.com/odota/dotaconstants/master/build/items.json"
APP_KEYS = {"legion_commander": "lc", "shredder": "timber", "venomancer": "veno", "troll_warlord": "troll",
            "crystal_maiden": "cm", "dark_seer": "ds", "void_spirit": "void", "arc_warden": "arc",
            "keeper_of_the_light": "kotl", "spirit_breaker": "sb", "windrunner": "wr", "bex": "bex", "dawnbreaker": "dawnbreaker"}


def slug(s):
    s = re.sub(r"['’!]", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def plan(items, rec, pools):
    """items: OpenDota items.json; rec: the app's REC table; pools: npc hero -> Dota item keys.
    Returns (new REC entries, imap, gsimap, hero -> app item ids)."""
    def dota_key(k):
        return k[3:] if k.startswith("dc_") else k

    new, imap, gsimap = {}, {}, {}

    def add(k):
        k = dota_key(k)
        v = items[k]
        i = slug(v["dname"])
        if k.replace("_", "-") != i:
            imap[i] = k
            gsimap[k] = i
        if i in rec or i in new:
            return i
        comps = [c for c in (v.get("components") or []) if c]
        if comps:
            ids = [add(c) for c in comps]
            scroll = v["cost"] - sum(items[dota_key(c)]["cost"] for c in comps)
            new[i] = [v["dname"], v["cost"], ids, max(0, scroll)]
        else:
            new[i] = [v["dname"], v["cost"]]
        return i

    heroes = {APP_KEYS.get(h, h): [add(k) for k in ks if dota_key(k) in items] for h, ks in pools.items()}
    return new, imap, gsimap, heroes


def read_rec(html):
    start = html.find("const REC={") + 10
    rec_src = re.sub(r"/\*.*?\*/", "", html[start:html.find("};", start) + 1], flags=re.S)
    return json.loads(rec_src)


def main():
    items = json.loads(urllib.request.urlopen(ITEMS_URL).read())
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    pools = json.loads((ROOT / "tools" / "shop_pools.json").read_text(encoding="utf-8"))
    new, imap, gsimap, heroes = plan(items, read_rec(html), pools)
    out = {"new": new, "imap": imap, "gsimap": gsimap, "heroes": heroes}
    (ROOT / "tools" / "shop_items_out.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(new)} recipes missing from REC; wrote tools/shop_items_out.json")


if __name__ == "__main__":
    main()
