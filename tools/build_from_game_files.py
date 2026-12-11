"""Read Midway of Madness data straight from Dota's game files (SteamDatabase/GameTracking-Dota2 on GitHub).

Usage:  python gamefiles.py <GameTracking-Dota2 checkout> <out.json>
"""
import json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/tmp/gt')
ADDON = ROOT / 'game/dota_addons/dark_carnival'
PAK = ROOT / 'game/dota/pak01_dir'


def kv1(text):
    """Minimal Valve KeyValues (KV1) parser -> nested dicts (duplicate keys: last wins)."""
    toks = re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])|//[^\n]*', text)
    pos = 0

    def block():
        nonlocal pos
        d = {}
        while pos < len(toks):
            s, br = toks[pos]
            if br == '}':
                pos += 1
                return d
            if br == '{':  # stray
                pos += 1
                continue
            if s == '' and br == '':  # comment
                pos += 1
                continue
            key = s
            pos += 1
            while pos < len(toks) and toks[pos] == ('', ''):
                pos += 1
            if pos >= len(toks):
                break
            s2, br2 = toks[pos]
            if br2 == '{':
                pos += 1
                d[key] = block()
            else:
                d[key] = s2
                pos += 1
        return d
    return block()


def tokens(path):
    """Localization files: one "key" "value" pair per line (values may hold stray quotes, so read line by line)."""
    out = {}
    for line in path.read_text(encoding='utf-8-sig', errors='replace').splitlines():
        m = re.match(r'\s*"([^"]+)"\s+"(.*)"\s*(//.*)?$', line)
        if m:
            out[m.group(1).lower()] = m.group(2).replace('\\"', '"')
    return out


def slug(s):
    s = re.sub(r"['’!]", '', s.lower())
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def clean(s):
    s = re.sub(r'<br\s*/?>', ' ', s)
    s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def fill(desc, vals):
    def rep(m):
        k = m.group(1)
        if k == '':
            return '%'
        v = vals.get(k) or vals.get(k.lower())
        if isinstance(v, dict):
            v = v.get('value', '')
        return str(v).split()[0] if v not in (None, '') else '?'
    return clean(re.sub(r'%([A-Za-z0-9_]*)%', rep, desc))


def pools():
    txt = (PAK / 'scripts/dark_carnival_game_mode_item_pool.vdata').read_text()
    out = {}
    for m in re.finditer(r'\n\t(\w+) = \s*\{\s*m_sHeroName = "npc_dota_hero_(\w+)"(.*?)\n\t\}', txt, re.S):
        body = m.group(3)
        sec = {}
        for name in ('m_Items', 'm_Antiques', 'm_Souvenirs', 'm_FlexSouvenirPool'):
            mm = re.search(name + r' = \s*\{\s*m_vecItemNames = \s*\[(.*?)\]', body, re.S)
            sec[name] = re.findall(r'"([^"]+)"', mm.group(1)) if mm else []
        out[m.group(2)] = sec
    return out


def main(out_path):
    en = tokens(ADDON / 'resource/addon_english.txt')
    ab_en = tokens(PAK / 'resource/localization/abilities_english.txt')
    relics = kv1((ADDON / 'scripts/npc/npc_items_relics.txt').read_text(errors='replace'))
    relics = relics.get('DOTAAbilities', relics)
    items_custom = kv1((ADDON / 'scripts/npc/npc_items_custom.txt').read_text(errors='replace'))
    items_custom = items_custom.get('DOTAAbilities', items_custom)
    affixes = kv1((ADDON / 'scripts/npc/npc_items_affixes.txt').read_text(errors='replace'))
    affixes = affixes.get('DOTAAbilities', affixes)
    P = pools()

    def name_of(item):
        for k in (f'dota_tooltip_ability_{item}', f'dota_tooltip_{item}'):
            if k in en:
                return en[k]
            if k in ab_en:
                return ab_en[k]
        return None

    souv = {}
    for hero, sec in P.items():
        for rid in sec['m_Souvenirs'] + sec['m_FlexSouvenirPool']:
            if rid in souv:
                continue
            r = relics.get(rid, {})
            vals = r.get('AbilityValues', {}) if isinstance(r, dict) else {}
            nm = name_of(rid) or rid
            desc = en.get(f'dota_tooltip_ability_{rid}_description', '')
            tex = (r.get('AbilityTextureName', '') if isinstance(r, dict) else '')
            souv[rid] = {'name': nm, 'slug': slug(nm), 'desc': fill(desc, vals),
                         'icon': re.sub(r'^.*/|\.png$', '', tex)}
    # antiques: recipe + names
    recipes = {}
    for k, v in items_custom.items():
        if isinstance(v, dict) and k.startswith('item_recipe_') and 'ItemResult' in v:
            reqs = v.get('ItemRequirements', {})
            first = next(iter(reqs.values()), '') if isinstance(reqs, dict) else ''
            recipes[v['ItemResult']] = {'parts': [x for x in first.split(';') if x], 'scroll': int(float(v.get('ItemCost', 0)))}
    ants = {}
    for hero, sec in P.items():
        for aid in sec['m_Antiques']:
            if aid in ants:
                continue
            it = items_custom.get(aid, {})
            nm = name_of(aid) or aid
            desc = en.get(f'dota_tooltip_ability_{aid}_description', '')
            vals = it.get('AbilityValues', {}) if isinstance(it, dict) else {}
            ants[aid] = {'name': nm, 'slug': slug(nm), 'cost': int(float(it.get('ItemCost', 0) or 0)) if isinstance(it, dict) else 0,
                         'recipe': recipes.get(aid), 'desc': fill(desc, vals)[:400]}
    # augments per hero ability (only for the heroes we need)
    augs = {}
    for k, v in affixes.items():
        if not (isinstance(v, dict) and k.startswith('item_dark_carnival_affix_')):
            continue
        av = v.get('AbilityValues', {})
        for abil, stats in av.items():
            if not isinstance(stats, dict):
                continue
            augs.setdefault(abil, []).append({'id': k, 'stats': {s: (x if isinstance(x, str) else x.get('value', '')) for s, x in stats.items()}})
    abil_names = {k[len('dota_tooltip_ability_'):]: v for k, v in ab_en.items() if k.startswith('dota_tooltip_ability_') and '_' in k and not k.endswith(('_description', '_lore', '_note0', '_note1', '_note2', '_note3'))}
    json.dump({'pools': P, 'souvenirs': souv, 'antiques': ants, 'augments': augs,
               'ability_names': {k: v for k, v in abil_names.items() if any(k.startswith(p) for p in ('bex_', 'dawnbreaker_'))}},
              open(out_path, 'w'), indent=1, ensure_ascii=False)
    print(len(P), 'heroes;', len(souv), 'souvenirs;', len(ants), 'antiques;', len(augs), 'augmented abilities')


if __name__ == '__main__':
    main(sys.argv[2] if len(sys.argv) > 2 else 'gamefiles.json')
