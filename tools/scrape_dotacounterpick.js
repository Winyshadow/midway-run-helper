// Runs inside https://dotacounterpick.com/midway-of-madness (via Playwright's page.evaluate).
// Returns hero tiers/strength/win rate/pick rate and each hero's best starting souvenirs (best first).
// Everything is read from the visible page text, so a layout change makes it return fewer rows, not wrong ones.
async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const main = () => document.querySelector('main').innerText;
  const num = s => s == null ? null : parseFloat(String(s).replace('−', '-').replace('±', ''));
  const out = {runs: null, updated: null, heroes: {}, souvenirs: {}};

  let t = main();
  const runs = t.match(/([\d,]+)\nRuns counted/);
  if (runs) out.runs = parseInt(runs[1].replace(/,/g, ''), 10);
  const upd = t.match(/Updated ([^\n·]+)/);
  if (upd) out.updated = upd[1].trim();

  // 1. Tier list: tier letter lines followed by "Name" / "+1.2" pairs
  const a = t.indexOf('TIER LIST'), b = t.indexOf('We adjust it for rank');
  const lines = t.slice(a, b > a ? b : a + 4000).split('\n').map(x => x.trim()).filter(Boolean);
  let tier = '';
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    if (/^[SABCD]$/.test(l)) { tier = l; continue; }
    if (/^[+−±-]?\d+(\.\d+)?$/.test(lines[i + 1] || '') && /^[+−±-]/.test(lines[i + 1]) &&
        !/^(NEW|Broken|Really good|Decent|Kinda weak|Avoid|Tier list|Win rates)/.test(l)) {
      out.heroes[l] = {tier, str: num(lines[i + 1]), wr: null, pick: null};
      i++;
    }
  }
  // New heroes table gives win rate directly: "Name\n\tB +2.6\t33.3%\t171,912"
  const nh = t.indexOf('New heroes, first runs');
  if (nh >= 0) {
    for (const m of t.slice(nh, nh + 3000).matchAll(/\n([^\n\t]+)\n\t([SABCD]) ([+−±-]?[\d.]+)\t([\d.]+)%\t/g)) {
      const h = out.heroes[m[1].trim()];
      if (h) h.wr = num(m[4]);
    }
  }

  // 2. Per-hero detail card: click each hero, read "Win rate" and "Picked in"
  for (const name of Object.keys(out.heroes)) {
    const btn = [...document.querySelectorAll('button,a,[role=button]')]
      .find(x => x.textContent.trim().startsWith(name) && /[+−±-]\d|±/.test(x.textContent));
    if (!btn) continue;
    btn.click();
    await sleep(250);
    const tt = main();
    const i = tt.indexOf('\n' + name + '\n', tt.indexOf('Which hero to unlock first'));
    if (i < 0) continue;
    const seg = tt.slice(i, i + 500);
    const wr = seg.match(/Win rate\n([\d.]+)%/), pk = seg.match(/Picked in\n([\d.]+)%/);
    if (wr) out.heroes[name].wr = num(wr[1]);
    if (pk) out.heroes[name].pick = num(pk[1]);
  }

  // 3. "Best souvenirs to start with": up to 3 souvenir names per hero, best first ("TBD" for heroes too new to call)
  const bestBtn = [...document.querySelectorAll('button,[role=tab]')].find(x => x.textContent.trim() === 'Best souvenirs');
  if (bestBtn) {
    bestBtn.click();
    await sleep(500);
    const tt = main();
    const s = tt.indexOf('Best souvenirs to start with'), e = tt.indexOf('\nANTIQUES\n', s);
    if (s >= 0) {
      const names = new Set(Object.keys(out.heroes));
      let cur = null;
      for (const raw of tt.slice(s, e > s ? e : s + 6000).split('\n')) {
        const l = raw.trim();
        if (!l || l === 'NEW' || l === 'TBD' || l === '?' || /^Too new|^Best souvenirs/.test(l)) continue;
        if (names.has(l)) { cur = l; out.souvenirs[cur] = []; continue; }
        if (cur && out.souvenirs[cur].length < 5) out.souvenirs[cur].push(l);
      }
      for (const k of Object.keys(out.souvenirs)) if (!out.souvenirs[k].length) delete out.souvenirs[k];
    }
  }
  return out;
}
