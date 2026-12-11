// Runs inside https://dotacounterpick.com/midway-of-madness (via Playwright's page.evaluate).
// Returns per hero: tier, strength, win rate, pick rate, role, skill order, tips, win rate by medal, best teammates,
// late-game items (name, % of 30+ min runs that have it, % of those won), each hero's recommended first souvenirs,
// and the best teams / teams to avoid (four heroes, win rate, runs).
// Everything is read from the visible page text, so a layout change makes it return fewer rows, not wrong ones.
async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const main = () => document.querySelector('main').innerText;
  const num = s => s == null ? null : parseFloat(String(s).replace('−', '-').replace('±', ''));
  const out = {runs: null, updated: null, heroes: {}, souvenirs: {}, teams: {best: [], avoid: []}};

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

  // 1b. Best teams / teams to avoid: four hero names, then "65%", then "21,233 runs"
  const ta = t.indexOf('\nBest teams\n'), tb = t.indexOf('\nSOUVENIRS\n', ta);
  if (ta >= 0) {
    let list = out.teams.best, team = [];
    for (const raw of t.slice(ta, tb > ta ? tb : ta + 3000).split('\n')) {
      const l = raw.trim();
      if (!l || l === 'Best teams') continue;
      if (l === 'Teams to avoid') { list = out.teams.avoid; team = []; continue; }
      const w = l.match(/^([\d.]+)%$/), r = l.match(/^([\d,]+) runs$/);
      if (w) { team.wr = num(w[1]); continue; }
      if (r) { if (team.length === 4 && team.wr != null) list.push([team.slice(), team.wr, num(r[1].replace(/,/g, ''))]); team = []; continue; }
      if (l.length < 30 && !/[.%]/.test(l)) team.push(l); else team = [];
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
    let e = tt.indexOf('counters in regular Dota', i);
    if (e < 0 || e - i > 5000) e = tt.indexOf('\nTEAMS\n', i);
    const seg = tt.slice(i, e > i ? e : i + 3000);
    const wr = seg.match(/Win rate\n([\d.]+)%/), pk = seg.match(/Picked in\n([\d.]+)%/);
    const H = out.heroes[name];
    if (wr) H.wr = num(wr[1]);
    if (pk) H.pick = num(pk[1]);
    // the rest of the hero card: role, skill order, tips, win rate by medal, best teammates, late-game items
    const part = (a, b) => { const x = seg.indexOf(a); if (x < 0) return ''; const y = b ? seg.indexOf(b, x + a.length) : -1; return seg.slice(x + a.length, y > x ? y : undefined); };
    const role = seg.split('\n').map(s => s.trim()).filter(Boolean)[1] || '';
    H.role = /·/.test(role) ? role.split('·')[0].trim() : '';
    const sk = part('SKILL ORDER\n', 'GOOD TO KNOW').split('\n').map(s => s.trim()).filter(Boolean);
    H.skills = sk.slice(0, 3); H.skillNote = sk.slice(3).join(' ');
    H.tips = part('GOOD TO KNOW\n', '\nWIN RATE BY MEDAL').split('\n').map(s => s.trim()).filter(Boolean);
    H.medal = [...part('WIN RATE BY MEDAL\n', '\nBEST TEAMMATES').matchAll(/([^\n]+)\n([\d.]+)%/g)].map(m => [m[1].trim(), num(m[2])]);
    H.mates = [...part('BEST TEAMMATES\n', '\nLATE GAME ITEMS').matchAll(/([^\n]+)\n([\d.]+)% · ([\d,]+)/g)].map(m => [m[1].trim(), num(m[2]), num(m[3].replace(/,/g, ''))]);
    const li = part('LATE GAME ITEMS\n'), lr = li.match(/From ([\d,]+) runs/);
    H.lateRuns = lr ? num(lr[1].replace(/,/g, '')) : null;
    H.late = [...li.matchAll(/\n([^\n]+?)(EVENT)?\n(\d+)% have it\n([\d.]+)% won/g)].map(m => [m[1].trim(), num(m[3]), num(m[4])]);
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
