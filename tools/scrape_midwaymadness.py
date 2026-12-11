"""Read midwaymadness.org's hard-difficulty squads and hero roles (one plain page request a day).

Run:  python tools/scrape_midwaymadness.py mm.json

The page https://midwaymadness.org/best-heroes carries its data as JSON in
<script id="mm-bootstrap-data">. We keep only facts: each squad's members, their role labels,
the difficulty and record (badge), and each hero's tier, roles and verified-clear evidence line.
Writes {updated, squads:[{name, badge, members:[[slug, role]]}], heroes:[{name, tier, roles, ev}]}.
Exits with code 1 (and writes nothing) if the page could not be read.
"""
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

URL = "https://midwaymadness.org/best-heroes"
UA = "MidwayRunHelper/1.0 (daily data check; https://github.com/Winyshadow/midway-run-helper)"


def parse(page):
    m = re.search(r'<script[^>]*id="mm-bootstrap-data"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        return None
    raw = m.group(1).strip()
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        d = json.loads(html.unescape(raw))
    squads = [{"name": s.get("name", ""), "badge": s.get("badge", ""),
               "members": [[x.get("slug", ""), x.get("role", "")] for x in s.get("members", [])]}
              for s in d.get("squads", []) if len(s.get("members", [])) == 4]
    heroes = [{"name": h.get("name", ""), "tier": h.get("tier", ""), "roles": h.get("roles", []),
               "ev": h.get("evidence", "")} for h in d.get("heroes", [])]
    up = re.search(r'"dateModified"\s*:\s*"([^"]+)"', page)
    return {"updated": up.group(1)[:10] if up else "", "squads": squads, "heroes": heroes}


def main(out):
    req = urllib.request.Request(URL, headers={"User-Agent": UA})
    try:
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        data = parse(page)
    except Exception as e:  # network or layout problem: skip today
        print(f"Could not read {URL}: {e}")
        return 1
    if not data or len(data["heroes"]) < 20:
        print(f"{URL} had no readable hero data; not writing {out}")
        return 1
    Path(out).write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(data['squads'])} squads, {len(data['heroes'])} heroes -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "mm.json"))
