# Midway Run Helper

A build helper for Dota 2's **Midway of Madness** co-op mode (Dark Carnival Act II), for all 31 heroes.

1. Pick your hero.
2. Tap the exclusive souvenir you took.
3. Get a buy order with every item's full recipe, the souvenirs and augments worth taking, and an upgrade-point plan.
4. See more: souvenirs rated by how many guides back them, a hero card (win rate by medal, best teammates, skill order, tips) and an "Also good" list of items players finish long runs with, including boots.

**Live mode:** while Dota runs, the helper reads your hero, gold and inventory, then ticks off what you already own, so you don't have to Alt-Tab and tick things yourself.

**Squads:** who wins on the hard difficulties (Harlequin, Puppet King, Insanity): the highest Insanity wins, a suggested squad and tier list per difficulty, the best heroes per role, each hero's build, and the teams that win most and the teams to avoid.

**Tickets:** which heroes give each Dark Carnival overworld ticket.

There's also a Cog tracker that shows how far you are from unlocking everything.

## Setup (Windows, about 2 minutes)

1. Click the green **Code** button on GitHub, then **Download ZIP**.
2. Right-click the ZIP, open **Properties**, tick **Unblock** and press OK.
   - This stops Windows warning about every file.
   - If Windows still shows "Windows protected your PC", click **More info**, then **Run anyway**.
3. Extract the folder anywhere, for example `Documents\Midway Run Helper`.
4. Double-click **`Setup - run once.bat`**.
   - It finds your Dota install through Steam and adds the small live-data file Dota needs.
   - It makes a private key for your PC only.
5. In Steam, right-click **Dota 2**, go to **Properties**, then **General**, then **Launch Options**, and add `-gamestateintegration`.
   - If you already use another live-data app for Dota, this is already there.
6. Restart Dota.

## Every time you play

Double-click **`Start Midway Helper.bat`**.
- It first downloads the newest version of the helper from this GitHub page (takes a second). If you're offline it just uses the copy you have.
- It only checks for an update when it starts. If you leave it running for days, close the black window and start it again to get the latest data.
- Your browser opens at `http://localhost:3011/`.
- Keep the black window open while you play. Close it to stop.
- It also works in the Steam overlay browser: press Shift+Tab in game and open `http://localhost:3011/`.

Nothing is installed. The helper is one web page plus a small PowerShell script. It only listens on your own PC and sends nothing anywhere. The only thing it fetches is the update of `app\index.html` from this repository.

Without live mode, you can also just open `app\index.html` in a browser and tick things yourself.

## What's in this folder

| Path | What it is |
|---|---|
| `Setup - run once.bat` | Adds Dota's live-data file (`app\setup.ps1`) |
| `Start Midway Helper.bat` | Starts the local server and opens the page |
| `app/index.html` | The whole app: one page with all data, styles and code |
| `app/server.ps1` | Small local server that receives Dota's live data |
| `dota-cfg/` | Example of the live-data file, if you want to copy it by hand instead |
| `tools/` | Scripts behind the daily update (game files, dotacounterpick reader, `daily_update.py`) |
| `CHANGES.md` | What each daily update changed |
| `.github/workflows/` | The daily update job |
| `tests/` | Automated checks (optional, need Python + Playwright) |

## Where the data comes from

- **Valve's game files** for souvenir, shop and antique pools, antique recipes, and Bex & Bogg's and Dawnbreaker's souvenirs and augments.
  - Read from [SteamDatabase/GameTracking-Dota2](https://github.com/SteamDatabase/GameTracking-Dota2) by `tools/build_from_game_files.py`.
- **midwaymadness.org** for souvenir and augment details and each hero's recommended perk paths (a December snapshot; the site no longer allows automated reading, so it isn't refreshed).
- **dotacounterpick.com** for hero tiers and win rates (OpenDota data), the per-difficulty tier lists and Insanity records (from Midway Madness Stats), the best teams and teams to avoid, the souvenirs and items that win most, and the Cog and perk guides.
- **OpenDota item data** for normal Dota item recipes.
- **esports.gg** for a perk guide.

## Daily updates

A GitHub job (`.github/workflows/daily-update.yml`) runs every morning (about 05:30 South Africa time):

1. Reads Dota's game files: souvenir pools, souvenir texts, antique prices and each hero's shop items.
2. Reads dotacounterpick: tiers (overall and per hard difficulty), win rates, hero cards, best teams, Insanity records, and the souvenirs and items that win most.
3. Writes the changes into `app/index.html` (`tools/daily_update.py`) and lists them in `CHANGES.md`.
4. Runs the tests. Only if they pass, it saves the update as a new commit.

The home screen shows **Data checked** with the date and what changed. Every day is its own commit, so any day can be rolled back from the GitHub history.

Some changes need a person and are listed as **Needs a look** instead of being made automatically: new heroes, new antiques, antique recipes whose parts changed, and augment changes.

To turn the auto-download off on your PC, create an empty file `app\no-auto-update.txt`. The previous version is kept as `app\index.previous.html`.

The page uses the Archivo, IM Fell English and Sancreek typefaces (SIL Open Font License), built into the page so it works offline. The curtains, tentacles, moon and sky are rendered in code (`theme/art/render.py`), no outside images. The Dark Carnival ticket icons on the Tickets screen are Valve's, taken from the game files.

Fan-made and not affiliated with Valve. Dota 2 and its art belong to Valve.
