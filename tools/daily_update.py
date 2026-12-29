"""Daily data refresh for app/index.html.

Run:  python tools/daily_update.py [--scrape scrape.json] [--gamefiles gamefiles.json]
                                   [--items items.json] [--build 6123] [--date 2026-12-12]

Inputs (any can be missing; that part is just skipped and noted):
  --scrape     output of tools/scrape.py (dotacounterpick: tiers, win rates, pick rates, top souvenirs)
  --gamefiles  output of tools/build_from_game_files.py (souvenir pools, souvenir texts, antique prices, shop items)
  --items      OpenDota items.json (needed to add recipes for new shop items)

What it changes in app/index.html:
  STATS    tier / strength / win rate / pick rate per hero
  TICKETS  overworld tickets each hero gives, per act (--tickets, from tools/build_tickets.py)
  SVBEST   each hero's top starting souvenirs
  BEST/WORST  dotacounterpick's best teams and teams to avoid
  HARD     dotacounterpick's tier lists for Harlequin, Puppet King and Insanity, highest Insanity wins
  SVLATE/SVGOOD/SVSKIP  best souvenirs later in the run; good on anyone; usually not worth it
  GPOOL    each hero's souvenir pools
  SV/SVIC  new souvenirs (name, text, icon; category guessed from the text)
  SV text  updated when Valve rewords a souvenir
  REC/ANTS antique price and scroll changes
  SHOP     each hero's regular shop items (+ REC/IMAP/GSIMAP for items the app hasn't seen)
  DATA     date, runs counted, game build and the list of what changed (shown on the home screen)
Also prepends the changes to CHANGES.md.

Things it does NOT do by itself (they are listed as "Needs a look" instead):
new heroes, new antiques, antique recipes whose parts changed, augment changes.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_shop_items  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app" / "index.html"
CHANGES = ROOT / "CHANGES.md"

# dotacounterpick hero name -> app key
NAMES = {'Legion Commander': 'lc', 'Largo': 'largo', 'Timbersaw': 'timber', 'Sniper': 'sniper', 'Venomancer': 'veno',
         'Axe': 'axe', 'Kunkka': 'kunkka', 'Gyrocopter': 'gyrocopter', 'Hoodwink': 'hoodwink', 'Kez': 'kez',
         'Mirana': 'mirana', 'Troll Warlord': 'troll', 'Crystal Maiden': 'cm', 'Dark Seer': 'ds', 'Lina': 'lina',
         'Muerta': 'muerta', 'Marci': 'marci', 'Snapfire': 'snapfire', 'Techies': 'techies', 'Void Spirit': 'void',
         'Arc Warden': 'arc', 'Dazzle': 'dazzle', 'Invoker': 'invoker', 'Keeper of the Light': 'kotl', 'Mars': 'mars',
         'Oracle': 'oracle', 'Spirit Breaker': 'sb', 'Ursa': 'ursa', 'Windranger': 'wr', 'Bex & Bogg': 'bex',
         'Dawnbreaker': 'dawnbreaker'}
SHORT = {v: k for k, v in NAMES.items()}
WR_MOVE = 1.5  # win-rate change (points) worth a note


def slug(s):
    s = re.sub(r"['’!]", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def js_str(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


class App:
    def __init__(self, text):
        self.t = text

    def line(self, name):
        i = self.t.find("\nconst " + name + "=")
        if i < 0:
            raise KeyError(name)
        j = self.t.find("\n", i + 1)
        return i + 1, j

    def get_json(self, name):
        i, j = self.line(name)
        return json.loads(self.t[i:j][len("const " + name + "="):].rstrip().rstrip(";"))

    def set_line(self, name, body):
        i, j = self.line(name)
        self.t = self.t[:i] + "const " + name + "=" + body + ";" + self.t[j:]

    def set_json(self, name, obj):
        self.set_line(name, json.dumps(obj, ensure_ascii=False, separators=(",", ": ")).replace('": ', '":'))

    def block(self, name):
        """Multi-line table: returns (i, j) with t[i:j] == 'const NAME={...}' (the ';' is at t[j])."""
        i = self.t.find("\nconst " + name + "={\n") + 1
        if i <= 0:
            raise KeyError(name)
        return i, self.t.find("};\n", i) + 1

    def parse_block(self, name):
        i, j = self.block(name)
        src = self.t[i + len("const " + name + "="):j]
        return json.loads(re.sub(r"/\*.*?\*/", "", src, flags=re.S))

    def set_block(self, name, obj, sep="\n"):
        i, j = self.block(name)
        body = sep.join(json.dumps(k, ensure_ascii=False) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":"))
                        for k, v in obj.items())
        self.t = self.t[:i] + "const " + name + "={\n" + body + "\n}" + self.t[j:]


def apply_stats(app, scrape, notes, look):
    i, j = app.line("STATS")
    old = {k: [t, float(a), float(b), float(c)] for k, t, a, b, c in
           re.findall(r"(\w+):\['([SABCD])',(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)\]", app.t[i:j])}
    new = {k: list(v) for k, v in old.items()}
    for name, h in scrape["heroes"].items():
        k = NAMES.get(name)
        if not k:
            look.append(f"New hero on dotacounterpick: {name}. It needs adding to the app (builds, souvenirs, augments).")
            continue
        if h.get("tier") not in list("SABCD") or h.get("str") is None:
            continue
        o = old.get(k)
        wr = h["wr"] if h.get("wr") is not None else (o[2] if o else 0)
        pick = h["pick"] if h.get("pick") is not None else (o[3] if o else 0)
        new[k] = [h["tier"], round(h["str"], 1), round(wr, 1), round(pick, 1)]
        if o:
            if o[0] != h["tier"]:
                up = "ABCDS".find(h["tier"]) < "ABCDS".find(o[0]) if "S" not in (o[0], h["tier"]) else h["tier"] == "S"
                notes.append(f"{name} {'up' if up else 'down'} to {h['tier']} tier (was {o[0]}), win rate {wr:.1f}%")
            elif abs(wr - o[2]) >= WR_MOVE:
                notes.append(f"{name} win rate {'up' if wr > o[2] else 'down'} {abs(wr - o[2]):.1f} points to {wr:.1f}%")
    body = ",".join(f"{k}:['{v[0]}',{v[1]:.1f},{v[2]:.1f},{v[3]:.1f}]" for k, v in
                    sorted(new.items(), key=lambda kv: -kv[1][1]))
    app.t = app.t[:i] + "const STATS={" + body + "};" + app.t[j:]
    runs = scrape.get("runs")
    # the comment line above STATS
    app.t = re.sub(r"/\* dotacounterpick \(OpenDota\)[^\n]*\*/",
                   f"/* dotacounterpick (OpenDota), {scrape.get('updated') or ''} - {runs:,} runs: tier, strength vs average pick, win rate, pick rate */",
                   app.t, count=1)
    if runs:
        app.t = re.sub(r"Win rates from dotacounterpick \([^)]*\)",
                       f"Win rates from dotacounterpick (OpenDota, {runs / 1e6:.1f}M runs, updated daily)", app.t, count=1)
    return runs


def apply_svbest(app, scrape, sv, notes):
    try:
        old = {k: v for k, v in re.findall(r"(\w+):\[([^\]]*)\]", app.t[slice(*app.line("SVBEST"))])}
        old = {k: re.findall(r"'([^']+)'", v) for k, v in old.items()}
    except KeyError:
        old = {}
    new = {}
    for name, lst in scrape.get("souvenirs", {}).items():
        k = NAMES.get(name)
        if not k:
            continue
        ids = [slug(x) for x in lst if slug(x) in sv]
        if ids:
            new[k] = ids
            if old.get(k) and old[k][0] != ids[0]:
                notes.append(f"{name}: top starting souvenir is now {sv[ids[0]][0]} (was {sv[old[k][0]][0] if old[k][0] in sv else old[k][0]})")
            elif k not in old and old:
                notes.append(f"{name}: first souvenir data, top pick {sv[ids[0]][0]}")
    for k, v in old.items():  # keep heroes the site stopped listing
        new.setdefault(k, v)
    app.set_line("SVBEST", "{" + ",".join(f"{k}:[{','.join(js_str(x) for x in v)}]" for k, v in new.items()) + "}")
    # later in the run, and the souvenirs that are good on anyone / usually not worth it
    later = {NAMES[n]: [slug(x) for x in lst if slug(x) in sv] for n, lst in scrape.get("later", {}).items() if n in NAMES}
    later = {k: v for k, v in later.items() if v}
    good = [slug(x) for x in scrape.get("good", []) if slug(x) in sv]
    skip = [slug(x) for x in scrape.get("skip", []) if slug(x) in sv]
    if later or good or skip:
        line = ("const SVLATE=" + json.dumps(later, separators=(",", ":")) + ";const SVGOOD=" + json.dumps(good) +
                ";const SVSKIP=" + json.dumps(skip) + ";")
        m = re.search(r"const SVLATE=[^\n]*", app.t)
        if m:
            app.t = app.t[:m.start()] + line + app.t[m.end():]
        else:
            i, j = app.line("SVBEST")
            app.t = (app.t[:j + 1] + "\n/* dotacounterpick: best souvenirs later in the run per hero; good on almost anyone; usually not worth it. Daily. */\n"
                     + line + app.t[j + 1:])


def add_recipes(app, items, dota_keys):
    """Add REC/IMAP/GSIMAP entries for Dota items the app doesn't know yet. Returns {dota key: app id}."""
    rec = app.parse_block("REC")
    new, imap, gsimap, heroes = build_shop_items.plan(items, rec, {"_": dota_keys})
    if new:
        rec.update(new)
        app.set_block("REC", dict(sorted(rec.items())), ",\n")
    if imap:
        im = app.get_json("IMAP")
        im.update({k: v for k, v in imap.items() if k not in im})
        app.set_json("IMAP", im)
    if gsimap:
        gi, gj = app.line("GSIMAP")
        gs = dict(re.findall(r"(\w+):'([^']+)'", app.t[gi:gj]))
        gs.update({k: v for k, v in gsimap.items() if k not in gs})
        app.set_line("GSIMAP", "{" + ",".join(f"{k}:{js_str(v)}" for k, v in gs.items()) + "}")
    return dict(zip(dota_keys, heroes.get("_", []))), [v[0] for v in new.values()]


def apply_hinfo(app, scrape, items, notes):
    """HINFO: each hero's card from dotacounterpick (role, skill order, tips, win rate by medal, teammates, late-game items)."""
    try:
        old = app.get_json("HINFO")
    except KeyError:
        old = {}
    rec = app.parse_block("REC")
    ai, aj = app.block("ANTS")
    ants = set(re.findall(r'^"([a-z0-9-]+)":\[', app.t[ai:aj], flags=re.M))
    by_name = {}
    if items:
        for k, v in items.items():
            if v.get("dname") and not k.startswith("recipe_"):
                by_name.setdefault(slug(v["dname"]), k)
    want, out = [], {}
    for name, h in scrape["heroes"].items():
        k = NAMES.get(name)
        if not k:
            continue
        def known(nm):
            i = slug(nm)
            if i in rec or i in ants:
                return i
            if i in by_name:
                want.append(by_name[i])
                return i
            return None
        best = {}
        for nm, d in h.get("lateBest") or []:
            i = known(nm)
            if i:
                best[i] = d
        lt = []
        for row in h.get("late") or []:
            i = known(row[0])
            if i:
                lt.append([i, row[1], best.get(i)])
        lb = [[i, d] for i, d in best.items()]
        mt = [[NAMES[m[0]], m[1], m[2]] for m in h.get("mates") or [] if m[0] in NAMES]
        e = {"r": h.get("role") or "", "sk": h.get("skills") or [], "skn": h.get("skillNote") or "", "tp": h.get("tips") or [],
             "md": h.get("medal") or [], "mt": mt, "lr": h.get("lateRuns"), "lt": lt, "lb": lb}
        # keep yesterday's values for anything the page didn't show today
        for f in ("sk", "tp", "md", "mt", "lt", "lb"):
            if not e[f] and old.get(k, {}).get(f):
                e[f] = old[k][f]
        if not e["lr"] and old.get(k, {}).get("lr"):
            e["lr"] = old[k]["lr"]
        out[k] = e
    for k, v in old.items():
        out.setdefault(k, v)
    if want and items:
        mapped, added = add_recipes(app, items, sorted(set(want)))
        if added:
            notes.append("Recipes added for late-game items: " + ", ".join(added))
    for k, e in out.items():
        o = old.get(k)
        if o and o.get("lt") and e["lt"] and o["lt"][0][0] != e["lt"][0][0]:
            notes.append(f"{SHORT.get(k, k)}: most common late-game item is now {e['lt'][0][0].replace('-', ' ').title()}")
    body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    try:
        app.set_line("HINFO", body)
    except KeyError:
        i, j = app.line("SVBEST")
        app.t = app.t[:j + 1] + "/* dotacounterpick hero cards, written by tools/daily_update.py: r role, sk skill order, skn note, tp tips, md win rate by medal, mt best teammates [key, win rate, runs], lr late-game runs counted, lt late-game items [id, % of long runs that end with it, how much more the hero wins with it or null], lb items the hero wins most with [id, +%]. */\nconst HINFO=" + body + ";" + app.t[j:]


def apply_tickets(app, tk, notes):
    """TICKETS: overworld tickets each Midway hero gives, per act (from tools/build_tickets.py)."""
    npc = dict(re.findall(r"(\w+):'(\w+)'", app.t[slice(*app.line("HNPC"))]))
    try:
        old = app.get_json("TICKETS")
    except KeyError:
        old = {}
    out = {}
    for act, d in tk.items():
        hs = {k: d["heroes"][n] for k, n in npc.items() if n in d["heroes"]}
        out[act] = {"t": d["tokens"], "h": hs}
        for k, v in hs.items():
            o = old.get(act, {}).get("h", {}).get(k)
            if o and sorted(o) != sorted(v):
                notes.append(f"{SHORT.get(k, k)} now gives different Act {act} tickets")
        if act not in old and old:
            notes.append(f"Act {act} overworld tickets added")
    body = json.dumps(out, separators=(",", ":"))
    try:
        app.set_line("TICKETS", body)
    except KeyError:
        i, j = app.line("SVBEST")
        app.t = app.t[:j + 1] + "/* overworld tickets each hero gives when you play them, per act (t: tickets in game order, h: hero -> 3 tickets). Written by tools/daily_update.py from tools/build_tickets.py. */\nconst TICKETS=" + body + ";" + app.t[j:]


def apply_teams(app, scrape, notes):
    """BEST / WORST: dotacounterpick's best teams and teams to avoid (all difficulties together)."""
    tm = scrape.get("teams") or {}
    for name, rows in (("BEST", tm.get("best") or []), ("WORST", tm.get("avoid") or [])):
        rows = [r for r in rows if len(r[0]) == 4 and all(n in NAMES for n in r[0])]
        if len(rows) < 3:
            continue
        m = re.search(r"const " + name + r"=(\[.*?\]\]);", app.t)
        old = json.loads(m.group(1).replace("'", '"')) if m else []
        body = "[" + ",".join("[[" + ",".join(js_str(n) for n in r[0]) + f"],{r[1]:g},{int(r[2])}]" for r in rows) + "]"
        app.t = re.sub(r"const " + name + r"=\[.*?\]\];", lambda _: f"const {name}={body};", app.t, count=1)
        if name == "BEST" and old and sorted(old[0][0]) != sorted(rows[0][0]):
            notes.append("Best team overall is now " + ", ".join(rows[0][0]) + f" ({rows[0][1]:g}% won)")


HARDN = {"Harlequin": 4, "Puppet King": 5, "Insanity": 6}


def apply_hard(app, scrape, notes):
    """HARD: dotacounterpick's tier lists for Harlequin, Puppet King and Insanity, and the highest Insanity wins."""
    hard = scrape.get("hard") or {}
    t, runs = {}, {}
    for d, v in hard.items():
        n = HARDN.get(d)
        rows = [[NAMES[a], b, c] for a, b, c in v.get("rows", []) if a in NAMES]
        if n and len(rows) >= 20:
            t[n], runs[n] = rows, v.get("runs")
    rec = [{"who": r.get("who", ""), "team": [NAMES[x] for x in r["team"]], "lvl": r.get("level"), "time": r.get("time", "")}
           for r in scrape.get("records") or [] if all(x in NAMES for x in r["team"])]
    m = re.search(r"const HARD=(\{[^\n]*\});", app.t)
    old = json.loads(m.group(1)) if m else {}
    if not t:
        return
    new = {"date": scrape.get("updated") or "", "runs": runs, "t": t, "rec": rec or old.get("rec", [])}
    for n in ("5", "6"):
        o, w = (old.get("t") or {}).get(n), t.get(int(n))
        if o and w and o[0][0] != w[0][0]:
            notes.append(f"Strongest hero on {['Puppet King', 'Insanity'][int(n) - 5]} is now {SHORT.get(w[0][0], w[0][0])} (was {SHORT.get(o[0][0], o[0][0])})")
    if rec and old.get("rec") and (rec[0]["team"], rec[0]["lvl"]) != (old["rec"][0]["team"], old["rec"][0]["lvl"]):
        notes.append("New highest Insanity win: " + ", ".join(SHORT.get(k, k) for k in rec[0]["team"]) + f" (level {rec[0]['lvl']})")
    line = "const HARD=" + json.dumps(new, ensure_ascii=False, separators=(",", ":")) + ";"
    if m:
        app.t = app.t[:m.start()] + line + app.t[m.end():]
    else:
        i = app.t.find("const ROLE=")
        app.t = (app.t[:i] + "/* dotacounterpick, daily: per-difficulty tier lists (t: 4 Harlequin, 5 Puppet King, 6 Insanity -> [key, tier, strength]; runs counted), "
                 "rec = highest Insanity wins [{who, team, lvl, time}] */\n" + line + "\n" + app.t[i:])


def guess_cat(desc):
    d = desc.lower()
    rules = [("Summon", r"summon|turret|\bward\b|spirits?\b|creature|minion|horror"),
             ("Economy", r"\bgold\b|shop|discount|luck"),
             ("Mobility", r"movement speed|blink|teleport|dash|leap|unicycle|travel"),
             ("Attack", r"attack|critical|crit\b|lifesteal"),
             ("Survival", r"health|armor|heal|regeneration|shield|damage taken|evasion|barrier|block"),
             ("Control", r"\bstun|\bslow|\broot|silence|knock|taunt|hex|pull")]
    for cat, pat in rules:
        if re.search(pat, d):
            return cat
    return "Spell"




def apply_gamefiles(app, gf, items, notes, look):
    npc = dict(re.findall(r"(\w+):'(\w+)'", app.t[slice(*app.line("NPC"))]))
    souv = gf["souvenirs"]
    sv = app.parse_block("SV")
    svic = app.get_json("SVIC")

    # 1. new souvenirs and reworded texts
    added, reworded = [], []
    for key, s in souv.items():
        sid = s["slug"]
        desc = re.sub(r"\s+", " ", s.get("desc") or "").strip()
        if not desc:
            continue
        if sid not in sv:
            sv[sid] = [s["name"], guess_cat(desc), desc, ""]
            svic[sid] = s.get("icon") or key.replace("item_", "")
            added.append(s["name"])
        elif re.sub(r"\W+", "", sv[sid][2].lower()) != re.sub(r"\W+", "", desc.lower()):
            sv[sid][2] = desc
            reworded.append(s["name"])
    if added:
        notes.append("New souvenirs: " + ", ".join(sorted(added)) + " (category guessed from the text)")
    if reworded:
        notes.append("Souvenir text changed (Valve balance update?): " + ", ".join(sorted(reworded)[:12]) +
                     (f" and {len(reworded) - 12} more" if len(reworded) > 12 else ""))
    if added or reworded:
        app.set_block("SV", sv, ",\n")
        app.set_json("SVIC", svic)

    # 2. souvenir pools
    gpool = app.get_json("GPOOL")
    for hero, p in gf["pools"].items():
        k = npc.get(hero)
        if not k:
            look.append(f"New hero in the game files: {hero}. It needs adding to the app.")
            continue
        main = " ".join(souv[x]["slug"] for x in p.get("m_Souvenirs", []) if x in souv)
        flex = " ".join(souv[x]["slug"] for x in p.get("m_FlexSouvenirPool", []) if x in souv)
        if not main:
            continue
        old = gpool.get(k, ["", ""])
        if [main, flex] != old:
            a = set(main.split()) | set(flex.split())
            b = set(old[0].split()) | set(old[1].split())
            plus = [sv[x][0] for x in sorted(a - b) if x in sv]
            minus = [sv[x][0] for x in sorted(b - a) if x in sv]
            if plus or minus:
                notes.append(f"{SHORT.get(k, k)} souvenir pool: " + "; ".join(
                    ([("added " + ", ".join(plus))] if plus else []) + ([("removed " + ", ".join(minus))] if minus else [])))
            gpool[k] = [main, flex]
    app.set_json("GPOOL", gpool)

    # 3. antique prices
    rec = app.parse_block("REC")
    ai, aj = app.block("ANTS")
    aj -= 1  # keep the closing brace out of the line list
    ants_lines = app.t[ai:aj].split("\n")
    for key, a in gf["antiques"].items():
        sid = a["slug"]
        line_no = next((n for n, l in enumerate(ants_lines) if l.startswith(json.dumps(sid) + ":[")), None)
        if line_no is None:
            look.append(f"New antique in the game files: {a['name']} ({a['cost']} gold). Not added automatically.")
            continue
        r = rec.get(sid)
        cost, scroll = a["cost"], a["recipe"].get("scroll", 0) if a.get("recipe") else 0
        if r and len(r) > 2 and len(a.get("recipe", {}).get("parts", [])) not in (0, len(r[2])):
            look.append(f"{a['name']}: recipe now has {len(a['recipe']['parts'])} parts (app has {len(r[2])}). Check the parts.")
        if r and (r[1] != cost or (len(r) > 3 and r[3] != scroll)):
            notes.append(f"{a['name']} now costs {cost:,} gold (was {r[1]:,})" + (f", recipe scroll {scroll}" if len(r) > 3 and r[3] != scroll else ""))
            r[1] = cost
            if len(r) > 3:
                r[3] = scroll
            l = ants_lines[line_no]
            l = re.sub(r"\]\],(\d+),(\d+),", f"]],{scroll},{cost},", l, count=1)
            ants_lines[line_no] = l
    app.t = app.t[:ai] + "\n".join(ants_lines) + app.t[aj:]

    # 4. regular shop items
    shop_notes = []
    if items:
        pools = {h: [x.replace("item_", "", 1) for x in p.get("m_Items", [])] for h, p in gf["pools"].items()}
        pools = {h: v for h, v in pools.items() if v and h in npc}
        (ROOT / "tools" / "shop_pools.json").write_text(json.dumps(pools, indent=0), encoding="utf-8")
        new_rec, imap, gsimap, heroes = build_shop_items.plan(items, rec, {npc[h]: v for h, v in pools.items()})
        shop = app.get_json("SHOP")
        for k, ids in heroes.items():
            s = " ".join(ids)
            if shop.get(k) and shop[k] != s:
                a, b = set(ids), set(shop[k].split())
                nm = lambda x: (rec.get(x) or new_rec.get(x) or [x])[0]
                bits = ([("added " + ", ".join(nm(x) for x in sorted(a - b)))] if a - b else []) + \
                       ([("removed " + ", ".join(nm(x) for x in sorted(b - a)))] if b - a else [])
                if bits:
                    shop_notes.append(f"{SHORT.get(k, k)} shop items: " + "; ".join(bits))
            shop[k] = s
        app.set_json("SHOP", shop)
        rec.update(new_rec)
        im = app.get_json("IMAP")
        im.update({k: v for k, v in imap.items() if k not in im})
        app.set_json("IMAP", im)
        gi, gj = app.line("GSIMAP")
        gs = dict(re.findall(r"(\w+):'([^']+)'", app.t[gi:gj]))
        gs.update({k: v for k, v in gsimap.items() if k not in gs})
        app.set_line("GSIMAP", "{" + ",".join(f"{k}:{js_str(v)}" for k, v in gs.items()) + "}")
        if new_rec:
            shop_notes.append("Recipes added for " + ", ".join(v[0] for v in new_rec.values()))
    notes.extend(shop_notes)
    app.set_block("REC", dict(sorted(rec.items())), ",\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scrape")
    ap.add_argument("--gamefiles")
    ap.add_argument("--items")
    ap.add_argument("--tickets")
    ap.add_argument("--build", default="")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args()

    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8")) if p and Path(p).exists() else None
    scrape, gf, items, tk = load(a.scrape), load(a.gamefiles), load(a.items), load(a.tickets)
    app = App(APP.read_text(encoding="utf-8"))
    before = app.t
    notes, look = [], []

    old_data = re.search(r"const DATA=\{date:'([^']*)',runs:(\d+),build:'([^']*)'(?:,changed:'([^']*)')?,notes:(\[[^\n]*\])\};", app.t)
    runs = int(old_data.group(2)) if old_data else 0
    build = a.build or (old_data.group(3) if old_data else "")

    if scrape and len(scrape.get("heroes", {})) >= 20:
        runs = apply_stats(app, scrape, notes, look) or runs
        sv = app.parse_block("SV")
        apply_svbest(app, scrape, sv, notes)
        apply_hinfo(app, scrape, items, notes)
        apply_teams(app, scrape, notes)
        apply_hard(app, scrape, notes)
        # catch silent layout changes on dotacounterpick (yesterday's numbers are kept for anything missing)
        hs = scrape.get("heroes", {}).values()
        for what, ok in (("hero cards (teammates, late-game items)", sum(1 for h in hs if h.get("mates") and h.get("late")) >= 20),
                         ("best souvenirs per hero", len(scrape.get("souvenirs") or {}) >= 20),
                         ("hard-difficulty tier lists", len(scrape.get("hard") or {}) >= 3),
                         ("best teams", len((scrape.get("teams") or {}).get("best") or []) >= 3)):
            if not ok:
                look.append(f"dotacounterpick's {what} could not be read today, so older numbers are shown. Its page layout may have changed.")
    else:
        look.append("Win rates were not refreshed today (dotacounterpick could not be read). Yesterday's numbers are kept.")
    if gf:
        apply_gamefiles(app, gf, items, notes, look)
        if old_data and a.build and a.build != old_data.group(3) and old_data.group(3):
            notes.insert(0, f"New Dota game build {a.build} (was {old_data.group(3)})")
    else:
        look.append("Game files were not checked today.")
    if tk:
        apply_tickets(app, tk, notes)

    shown = notes + ["Needs a look: " + x for x in look]
    if shown:
        changed, note_src = a.date, "[" + ",".join(js_str(x) for x in shown) + "]"
    else:  # quiet day: keep showing the last real changes, only the "checked" date moves
        changed = (old_data.group(4) or old_data.group(1)) if old_data else a.date
        note_src = old_data.group(5) if old_data else "[]"
    data = f"const DATA={{date:'{a.date}',runs:{runs},build:{js_str(build)},changed:'{changed}',notes:{note_src}}};"
    app.t = re.sub(r"const DATA=\{[^\n]*\};", lambda m: data, app.t, count=1)

    if app.t == before:
        print("No changes.")
        return
    APP.write_text(app.t, encoding="utf-8")
    if not shown:
        print(f"Checked {a.date}: no changes worth noting (last changes {changed}).")
        return
    log = f"## {a.date}\n\n" + "\n".join(f"- {x}" for x in shown) + "\n\n"
    old = CHANGES.read_text(encoding="utf-8") if CHANGES.exists() else "# Data changes\n\nWritten by the daily update. Newest first.\n\n"
    head, _, rest = old.partition("\n## ")
    CHANGES.write_text(head.rstrip() + "\n\n" + log + ("## " + rest if rest else ""), encoding="utf-8")
    print(f"Updated app/index.html: {len(notes)} changes, {len(look)} to look at.")
    for x in shown:
        print(" -", x)


if __name__ == "__main__":
    main()
