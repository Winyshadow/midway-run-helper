"""Overworld tickets per hero, from Valve's Dark Carnival overworld files.

Run:  python tools/build_tickets.py <GameTracking-Dota2 checkout> tickets.json

Needs these files in the checkout (the daily job sparse-clones them):
  game/dota/pak01_dir/scripts/events/dark_carnival/darkcarnival_act1.vdata
  game/dota/pak01_dir/scripts/events/dark_carnival/darkcarnival_act2.vdata
  game/dota/pak01_dir/scripts/npc/heroes/npc_dota_hero_*.txt   (for HeroID)

Writes {"1": {"tokens": [names in game order], "heroes": {"sniper": ["TheHermit", "TheHermit", "Strength"], ...}}, "2": {...}}
Hero keys are npc names without "npc_dota_hero_". Only tokens that some hero gives are kept
(so unlock tokens, scrap and quest items drop out).
"""
import glob
import json
import os
import re
import sys


def main(root, out):
    ids = {}
    for f in glob.glob(os.path.join(root, "game/dota/pak01_dir/scripts/npc/heroes/npc_dota_hero_*.txt")):
        m = re.search(r'"HeroID"\s*"(\d+)"', open(f, encoding="utf-8", errors="ignore").read())
        if m:
            ids[int(m.group(1))] = os.path.basename(f)[len("npc_dota_hero_"):-4]
    acts = {}
    for n in (1, 2, 3):
        f = os.path.join(root, f"game/dota/pak01_dir/scripts/events/dark_carnival/darkcarnival_act{n}.vdata")
        if not os.path.exists(f):
            continue
        t = open(f, encoding="utf-8", errors="ignore").read()
        order = [name for _, name in re.findall(r'm_unID = (\d+)\s*m_sName = "(\w+)"\s*m_eTokenType', t)]
        i = t.find("m_vecHeroRewards")
        heroes = {}
        for hid, body in re.findall(r'm_unHeroID = (\d+)\s*m_vecTokenNames =\s*\[(.*?)\]', t[i:], re.S):
            if int(hid) in ids:
                heroes[ids[int(hid)]] = re.findall(r'"(\w+)"', body)
        used = {x for v in heroes.values() for x in v}
        acts[str(n)] = {"tokens": [x for x in order if x in used], "heroes": heroes}
    if not acts:
        print("No overworld files found")
        return 1
    json.dump(acts, open(out, "w"), indent=1)
    print(", ".join(f"act {k}: {len(v['tokens'])} tickets, {len(v['heroes'])} heroes" for k, v in acts.items()), "->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "tickets.json"))
