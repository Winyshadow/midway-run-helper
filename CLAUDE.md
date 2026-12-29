# CLAUDE.md: Midway Run Helper

## Who and what
- The main users aren't programmers: explain changes in plain words and keep them out of the code where you can.
- The app: a build helper for Dota 2's **Midway of Madness** co-op event (Dark Carnival Act II, patch 7.42a). The player ticks the souvenirs and augments they got; the app scores the builds for their hero and shows:
  - the best build, with alternatives
  - the buy order, with crafting routes
  - an upgrade-point plan
  - squad fit
- Other Dota live-data tools often use port 3000; this one uses **3011** and its own cfg file name so they can run side by side. Never touch another tool's cfg.

## Layout
```
Start Midway Helper.bat   -> powershell app\server.ps1
app/index.html            the entire app (single file, ~190 KB)
app/server.ps1            HttpListener on http://localhost:3011/
dota-cfg/…midway_helper.cfg  GSI cfg (uri http://localhost:3011/gsi, token below)
tools/build_from_game_files.py  PRIMARY SOURCE: reads Valve's Midway files (pools, souvenirs, antiques, augments)
tools/build_shop_items.py recipes for shop-pool items (OpenDota constants -> REC/IMAP/GSIMAP/SHOP)
tools/shop_pools.json     hero -> regular equipment keys (from midwaymadness.org)
tests/mock_gsi.py         fake GSI on :3011 (Hoodwink, some Force Boots parts, 2,350 gold)
tests/test_app.py         Playwright smoke test (errors, overflow, recipes, live mode)
```

## Look (eldritch carnival theme, 11 Dec 2026)
- Layers, last wins: the older base styles, the "Night-midway skin" (layout, Archivo, tokens), "Motion and glow", then the **eldritch theme** (`theme/eldritch.css`) and its **rendered art** layer (`theme/eldritch_art.css`), which sit at the end of the last `<style>` before `<script>`. Change looks there.
- Palette: indigo night `#08060f`/`#120e22`, plum-black panels, oxblood velvet, candle gold (`--candle`, `--gold`) only for "do this now" (next buy, Bought, bulbs), violet `--violet` for selection and things that watch, cracked bone `--bone` for text and the ticket. Tiers: S crimson, A gold, B violet, C bone, D ash.
- Type: Archivo (text, numbers), IM Fell English (headings, ticket, buttons), Sancreek (marquee title and logo only). All embedded as base64 woff2 (SIL OFL).
- Home screen: `carnivalSign()` builds the stage: velvet curtains (`.cdrape`), swag valance with gold fringe (`.rtop::before`), tentacles (`.ctent`), the moon-eye (`.cmoon`; its iris follows the pointer in the `pointermove` listener, `.clid` blinks) and the gilded sign with a skull crest. The selected hero hangs from violet puppet strings (`.rhero.on::before`) and sways.
- Art is procedural (`theme/art/render.py`, numpy + OpenCV, no outside images), embedded as base64 WebP (~100 KB). Re-render from the repo root with `python theme/art/render.py [curtain|valance|velvet_tile|tentacles|moon|iris|sky]`, then swap the base64 in `app/index.html`. `theme/apply_theme.py` records how the theme was applied to an unthemed page; don't run it on the current app.
- Next buy is an "Admit one" bone ticket: the notches are `.rnh::before/::after` circles filled with `--bg`, the tear line is `.rnh`'s dashed border.
- Motion respects prefers-reduced-motion. Colours inspired by dark-carnival artwork the owner shared; no outside images, code or branding copied.

## Hard constraints
- **`app/index.html` must stay one self-contained file.** The same file is published as a Claude artifact.
  - Artifact slug: `70ea2d22-105e-4dbb-84ad-ee36ea0336ac`.
  - Its CSP blocks remote images and fetches. Only Google Fonts load.
  - So: no build step, no external JS, no fetching data at runtime.
- **Icons** come from Steam's CDN: `https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/` with `items/…`, `abilities/…`, `heroes/<npc>` and `heroes/icons/<npc>`.
  - They load in the local version.
  - In the artifact they fail, and a capture-phase `error` listener removes the `<img>`, leaving the lettered badge `ic()` drew underneath. Keep that fallback.
- **Live mode** turns on only when `location.hostname` is localhost or 127.0.0.1.
  - The page then polls `/state` every second; data counts as fresh for 20s.
  - The server stores a POST to `/gsi` only if its body contains the token. `Setup - run once.bat` (`app/setup.ps1`) makes a random token, saves it in `app/token.txt` (git-ignored) and writes the Dota cfg with it. Without token.txt, the server falls back to the old default token, which matches `dota-cfg/`.
- **Don't copy midwaymadness.org's code or branding.** Their *data* is used; the look is our own, in a similar style (Cinzel caps, night-purple panels, gold edges, crafting-route chips).
- **Saved state** lives in localStorage key `mwm-helper-v2`: `{hero,diff,stage,pts,mates,only,sel,tab,view,step,cog}`. `sel[hero]` is `{s,a,d,p,skip}`. Bump the key if the shape changes.

## Two views (the helper is used mid-game, so the in-game view comes first)
- **In-game view** (default, `st.view='run'`, rendered by `renderRun()` into `#run`).
  - Three steps in `st.step`: `hero` → `souv` (the hero's exclusive souvenirs) → `items`.
  - The items screen shows the next buy as a big card with its full crafting tree always open (`rLines`), then the rest of the order as compact rows with their parts inline (`rItem`), then "Take if offered" chips.
  - "Then" rows are collapsed to a strip of part icons. Tap a row to open its full tree (`ROPEN`, kept in memory per hero and item).
  - Rows open by themselves when a part is ticked or owned ("Started"), and so does the first unbought item after the next buy, so pressing Bought opens the following one.
  - On desktop, "Take if offered" and the tips sit under the next-buy card in the left column, so everything fits on one screen.
  - Keep it glanceable: icons, names and gold. Text-heavy content stays in the Full planner or the collapsed tips.
  - User feedback: collapsed item recipes and walls of text are unusable mid-game.
- **Full planner** (`st.view='full'`): the original two-pane UI with every souvenir, augment, upgrade and squad option.

## Upgrade-point plan (`perkPlan`, `perkSteps`, `perkCard`; shown on the souvenir step and in Full planner > Upgrades)
- **Up to 6 points:** Extra Life (Resources 1–4). Both dotacounterpick and esports.gg say this first.
- **Up to 15 points:** + Power 4, Survival 2, Shop 1 (dotacounterpick).
- **16–40 points:** dotacounterpick's 40-point role setups. The role comes from the hero's first favoured path (`h.prio`, midwaymadness.org's "recommended paths").
  - Caster = Spells 8, Power 7, Resources 5.
  - Tank = Resources 8, Power 7, Survival 6.
  - Carry = Attack 8, Power 7, Fortune 2, plus Extra Life and Survival 2 instead of their Survival 5. We keep Extra Life for everyone.
- **Past 40 points:** our own order. No guide covers it, and the card says so.
- `st.pts` is shared with the Cog tracker.
- **Max Fortune option** (`st.fortuneMax`, on by default at the user's request). Order becomes Extra Life → Fortune 8/8 (18 pts) → role setup → extras. Evidence on luck is thin: one player Q&A (nerdburglars) says max luck only shifts augment tiers a little (tier 1 61%→58%). The real value is the Legendary Augments node (2x legendary chance) and the capstone (+1 augmented component per shop roll).
 (home screen of the in-game view: `cogCard()`, `cogCalc()`)
- Valve's GSI feed has no Cog balance, so the player types their bank in. "+ Won a run" adds a perfect run.
- **Spent** = perk points (`20n + n(n−1)`, shared with `st.pts`) + 100 per unlocked hero.
- **Earned** = bank + spent. **Goal** = 80 points (7,920) + 22 paid heroes (2,200) = 10,120. Bex & Bogg is free.
- **Rewards:** +1 per star, +16 for beating Cogliacci, +100 first clear. All are scaled +10% per difficulty above Clown (Valve patch, 7 Dec 2026). Perfect runs: Clown 49, Joker 54, Jester 59.
- **Runs left** = (still to earn − unclaimed first clears) / perfect run at the farmed difficulty (`st.diff`, clamped to 1–3).
- **State:** `st.cog = {bank, owned[], clears[]}`. Farm and first-clear choices cover difficulties 1–5.
- The party bonus (+5% per teammate) is left out because players report it doesn't work.

## Daily update (automatic)
`.github/workflows/daily-update.yml` runs every day at 03:23 UTC and on demand (Actions tab, "Run workflow"):
1. Sparse-clones SteamDatabase/GameTracking-Dota2 (the item-pool vdata, `npc_items_*.txt`, `addon_english.txt`, `abilities_english.txt`, `steam.inf` for the build number) and runs `tools/build_from_game_files.py gt gamefiles.json`. Downloads OpenDota `items.json`.
2. `tools/scrape.py scrape.json` loads dotacounterpick in headless Chromium and runs `tools/scrape_dotacounterpick.js`: tier list, the per-difficulty tier lists (Harlequin, Puppet King, Insanity), highest Insanity wins, best teams / teams to avoid, each hero's card ("Back to the list" view: win/pick rate, role, skills, tips, medals, teammates, best souvenirs to start with and later, late-game items most picked and best), and the souvenirs good on anyone / not worth it. Lower sections only render once scrolled to and some use `content-visibility`, so the script scrolls through and unhides them first. If the layout changes, fix that JS file; `daily_update.py` adds a "Needs a look" note when hero cards, souvenirs, hard tier lists or teams come back empty (this broke silently from 14 to 29 Dec 2026).
- **midwaymadness.org is not read automatically any more.** Its terms (17 Dec 2026) forbid scripts and scheduled tasks reading its data, its `/api/` and `/data/` are blocked in robots.txt, and the API answers 403. The December snapshot (`SITE`, shop pools) stays; don't add new automated reads.
3. `tools/build_tickets.py gt tickets.json` reads the overworld ticket rewards (act vdata + `scripts/npc/heroes/*.txt` for hero IDs). `tools/daily_update.py` writes `TICKETS`, `HARD`, `BEST`/`WORST`, `STATS`, `SVBEST`/`SVLATE`/`SVGOOD`/`SVSKIP`, `HINFO`, `GPOOL`, `SV`/`SVIC` (new souvenirs get a category guessed from their text; changed texts are replaced), antique cost/scroll in `REC` and `ANTS`, `SHOP` (+ `REC`/`IMAP`/`GSIMAP` for new items), and `DATA` (date, runs, build, changed, notes). Notes go to the home-screen "Data checked" card and to `CHANGES.md`. On a quiet day only `DATA.date` moves and the last notes stay.
4. `tests/test_app.py` must pass before the commit is pushed.
- The hero-name map for dotacounterpick is `NAMES` in `daily_update.py`. New heroes, new antiques, changed antique parts and augment changes are only flagged ("Needs a look"), never added automatically.
- `app/server.ps1` downloads `app/index.html` from the repo's `main` branch on every start (10s timeout, keeps the local copy on failure, backs up to `index.previous.html`; opt out with `app/no-auto-update.txt`). Only `index.html` updates this way; changes to the .ps1/.bat files need a new download.

## Adding a new hero or antique by hand (after a "Needs a look" note)
1. Run step 1 above locally (`python tools/build_from_game_files.py gt tools/gamefiles.json`).
2. New hero: add it to `NEW` (key, name, cost, role, prio, abilities, main, flex, augs, tip), `HNPC`, `NPC`, `NAMES` in `daily_update.py`, `APP_KEYS` in `build_shop_items.py`. New antique: add to `ANTS` and `REC`.
3. Not in the game files: each hero's recommended perk paths (`h.prio`, from midwaymadness.org).
4. Run `python tests/test_app.py`.
- Bex & Bogg's and Dawnbreaker's `prio` (perk paths) are our estimate. No site published theirs yet.

## Where things are in `app/index.html` (single `<script>` block)
| Table / function | What it holds |
|---|---|
| `SV` | souvenir slug → [name, category, effect, upgrade augment] (~140) |
| `EXS` | set of the 80 hero-exclusive souvenirs |
| `GEN`, `GEN_ID`, `PERKS` | general augments, upgrade-point perks |
| `ANTS` | 25 antiques: [name, role, tier, parts, scroll, total, effect, heroes] |
| `ALIAS`, `ANOTE`, `ant()` | short antique ids (`horn`, `ring`, `fboots`…), notes, lookup |
| `REC` | every recipe: `id: [name, cost, [component ids], scroll]`; basic items have no components. The Midway tree comes first and keeps Midway prices. Normal Dota items come after, from OpenDota. |
| `RALT` | alternate-recipe notes |
| `IMAP`, `itemIcon()`, `SVIC`, `HAB`, `HNPC`, `ic()` | icon file names and the icon renderer |
| `STATS` | dotacounterpick: tier, strength, win rate, pick rate per hero |
| `H` | 5 hand-written heroes (lc, largo, timber, sniper, veno), each with `paths[]` = {id, n, b, w (weights), buy[], tips[]} |
| `NEW` + `antFor()` | the 15 generated heroes; one path per exclusive souvenir |
| `SITE` | midwaymadness.org featured exclusives (`fx`), key augment, main/flex pick, antique order, stage augments |
| `SVSTAT` | early souvenir win-rate edges (7 Dec snapshot, not updated) |
| `SVBEST`, `SVLATE`, `SVGOOD`, `SVSKIP` | dotacounterpick (daily, last five days of runs): souvenirs that win most for each hero at the start and later in the run; souvenirs good on almost anyone; usually not worth it |
| `HINFO`, `heroCard()` | dotacounterpick hero cards (daily): role, skill order, tips, win rate by medal, best teammates, late-game items `lt` [id, % of long runs that end with it, how much more the hero wins with it] and `lb` (items the hero wins most with, [id, +%]) |
| `svRate()` | souvenir stars = evidence for it: wins most to start with (#1 3, #2 2, #3 1), wins most later (+1), good on anyone (+1), usually not worth it (−2), dotacounterpick tip (+2), December midwaymadness.org pick (+1) |
| `rAlt()`, `BOOTS` | "Also good" list on the items step: late-game items not in the build (fallback: hero's shop pool), plus a boots suggestion when the build has none |
| `TICKETS`, `TKIMG`, `TKCOL`, `ticketsView()`, `tkHero()`, `tkChip()` | overworld tickets per act (`t` ticket names in game order, `h` hero → its 3 tickets, duplicates = ×2), from Valve's `darkcarnival_act*.vdata` via `tools/build_tickets.py` (daily). Tickets screen = `st.step='tickets'` (top-bar "Tickets"); state `st.tk={act,sel[]}`. Picking several tickets groups heroes by how many of them they give. Ticket art is Valve's, extracted from the owner's game files by `tools/extract_ticket_icons.py` (needs a local Dota install) into `theme/tickets/`, embedded as base64 WebP in `TKIMG` (colours in `TKCOL`). New tickets (e.g. Act 3) need a re-extract and new TKIMG entries; until then they show a plain coloured tab |
| `HARD`, `BEST`/`WORST`, `squadsView()`, `SQROLE`, `sqPick()`, `SQTIPS` | Squads screen (`st.step='squads'`, top-bar "Squads"; difficulty filter `st.sq` = '4'/'5'/'6', default Puppet King). `HARD` = dotacounterpick's tier lists per hard difficulty (`t[4|5|6]` = [key, tier, strength], `runs`) and highest Insanity wins (`rec`), daily. `BEST`/`WORST` = best teams / teams to avoid (daily, all difficulties). `SQROLE` (each hero's jobs: frontline/boss/wave/support), the suggested squad (`sqPick`: strongest hero per job on that difficulty) and `SQTIPS` are our own. Members show the app's first build path and the items the hero wins most with (`HINFO.lb`) |
| `DATA`, `dataCard()` | last check date, runs, game build, what changed (daily) |
| `SHOP`, `NROLE`, `MELEE`, `normFor()` | per-hero regular shop pool. Generated paths interleave 3 antiques with 3 pool items picked by build style (attack / melee / spell / tank / support) |
| `TG`/`TAGS`, `RULES`, `pairsFor()`, `augRecs()` | mechanic tags and pairing/clash rules. No pairing data exists anywhere, so these are reasoned, not sourced |
| `LIVE`, `NPC`, `GSIMAP`, `gsiId()`, `liveSets()`, `poll()` | live mode. `gsiId` strips `item_`, `dc_`, `dark_carnival_`, `_dc` |
| `score()`, `perkPlan()` | build scoring, upgrade plan |
| `renderBuild()`, `buyItem()`, `chipFor()`, `route()`, `renderPerks()`, `renderTeam()` | rendering. Panels are switched by `body[data-tab]` |
| `window.__mwm` | debug hook used by the tests |

Buy-order entries can be antique ids, REC ids or item names. `buyItem` resolves them via `ant()` and then `recId()`.

## Data sources (how to refresh)
- **midwaymadness.org** (by hand only, see Daily update; JS-rendered, so use a real browser):
  - Each page has `#mm-bootstrap-data` JSON. Pages: `/souvenirs`, `/heroes/<slug>`, `/antiques`, `/augments` (rows use a words table), `/best-heroes`.
  - Hero shop pools are in `/_s/t-hero-detail.<hash>.js` as `const heroDossierData = {heroes:{<npc>:{equipment:[…]}}, items:{…}}`.
- **OpenDota constants:** `https://raw.githubusercontent.com/odota/dotaconstants/master/build/items.json` (GitHub is reachable from scripts).
- **dotacounterpick:** hero stats, hero cards, souvenirs, teams and hard-difficulty tiers, read daily by `tools/scrape.py` (robots.txt allows everything).
- **Liquipedia:** spot recipes.

## Testing
```
pip install playwright && playwright install chromium
python tests/test_app.py
```
- Test at 1300px and 390px wide; no sideways scroll at either.
- Panes scroll independently on desktop (≥901px).
- Mobile has a sticky bar and tabs.

## Known gaps / open questions
- **10 Dec 2026 update.** Added the 9 Summoning heroes (arc, dazzle, invoker, kotl, mars, oracle, sb, ursa, wr), plus Bex & Bogg and Dawnbreaker, and opened the Harlequin, Puppet King and Insanity difficulties.
  - Bex & Bogg and Dawnbreaker have builds (in `NEW`) built from the game files.
  - All 25 antiques from the game files are in `ANTS` (checked 29 Dec). Souvenir texts follow the game files daily. Valve's 17 Dec update made augments for 39 abilities about 25% stronger; the app's per-ability augment numbers aren't tracked.
  - **New heroes' win rates** come from their first ~187k runs, mostly quick losses, so they start low. Use the strength number.
- Midway-specific GSI item names are unverified. Unknown names show in the Items tab; add them to `GSIMAP` when they're reported.
- Nobody has confirmed whether augments on shop items survive combining. The app advises using an Augment Extractor first.
- Some hand-written builds buy items outside that hero's shop pool, e.g. LC's Vladmir's Offering. Vladmir's is a part of Ristul's Devotion, which is in her pool.
- Normal-item totals use OpenDota scroll costs on top of Midway component prices, so totals can be slightly off.
