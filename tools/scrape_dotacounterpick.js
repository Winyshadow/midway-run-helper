// Runs inside https://dotacounterpick.com/midway-of-madness (via Playwright's page.evaluate). Layout of late December 2026.
// Returns:
//   heroes[name]: tier, strength, win rate, pick rate, role, skill order, tips, win rate by medal, best teammates,
//                 late-game items (most picked: name + % of 30+ min runs that end with it; best: name + how much more the hero wins)
//   souvenirs[name]: best souvenirs to start with;  later[name]: best souvenirs later in the run
//   good / skip: souvenirs that are good on almost anyone / usually not worth it
//   teams: best teams and teams to avoid (four heroes, win rate, runs)
//   hard: per-difficulty tier lists for Harlequin, Puppet King, Insanity ([name, tier, strength], runs)
//   records: highest Insanity wins (team label, four heroes, level reached, time)
async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const main = () => document.querySelector('main').innerText;
  const num = s => s == null ? null : parseFloat(String(s).replace('−', '-').replace('±', '').replace(/,/g, ''));
  const out = {runs: null, updated: null, heroes: {}, souvenirs: {}, later: {}, good: [], skip: [],
               teams: {best: [], avoid: []}, hard: {}, records: []};
  const btnText = (txt, sel = 'button,[role=tab],[role=radio]') =>
    [...document.querySelectorAll(sel)].find(x => x.textContent.trim() === txt);
  const between = (s, a, ends) => {
    const x = s.indexOf(a); if (x < 0) return '';
    let y = -1;
    for (const e of ends) { const z = s.indexOf(e, x + a.length); if (z > 0 && (y < 0 || z < y)) y = z; }
    return s.slice(x + a.length, y > 0 ? y : undefined);
  };
  // Lower sections render only once scrolled to, and some use content-visibility, so scroll through and unhide them.
  const reveal = async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 1200) { window.scrollTo(0, y); await sleep(100); }
    window.scrollTo(0, 0);
    document.querySelectorAll('main section, main div').forEach(s => {
      if (getComputedStyle(s).contentVisibility !== 'visible') s.style.contentVisibility = 'visible';
    });
    await sleep(300);
  };
  const tierList = t => {
    const a = t.indexOf('Difficulty\nAll');
    const seg = between(t.slice(a >= 0 ? a : t.indexOf('TIER LIST')), '\n', ['We adjust it for rank', 'From Midway Madness Stats']);
    const lines = seg.split('\n').map(x => x.trim()).filter(Boolean), rows = [];
    let tier = '';
    for (let i = 0; i < lines.length; i++) {
      const l = lines[i];
      if (/^[SABCD]$/.test(l)) { tier = l; continue; }
      if (/^[+−±-]\d+(\.\d+)?$/.test(lines[i + 1] || '') &&
          !/^(NEW|Broken|Really good|Decent|Kinda weak|Avoid|Tier list|Win rates|Difficulty|All)/.test(l)) {
        rows.push([l, tier, num(lines[i + 1])]); i++;
      }
    }
    return rows;
  };

  await reveal();
  let t = main();
  const runs = t.match(/([\d,]+)\nRuns counted/);
  if (runs) out.runs = parseInt(runs[1].replace(/,/g, ''), 10);
  const upd = t.match(/Updated ([^\n·]+)/);
  if (upd) out.updated = upd[1].trim();

  // 1. Main tier list (all difficulties)
  for (const [name, tier, str] of tierList(t)) out.heroes[name] = {tier, str, wr: null, pick: null};
  const names = new Set(Object.keys(out.heroes));

  // 1b. Highest Insanity wins
  for (const blk of between(t, 'Highest Insanity wins', ['Free, made by', 'TIER LIST']).split(/\n\d+\.\n/).slice(1)) {
    const ls = blk.split('\n').map(x => x.trim()).filter(Boolean);
    const team = ls.filter(x => names.has(x)), lvl = ls.findIndex(x => x === 'INSANITY');
    const time = ls.find(x => /^\d+:\d\d(:\d\d)?$/.test(x));
    if (team.length === 4) out.records.push({who: ls[0], team, level: lvl > 0 ? num(ls[lvl - 1]) : null, time: time || ''});
  }

  // 1c. Best teams / teams to avoid
  const tm = between(t, '\nBest teams\n', ['\nSOUVENIRS\n', 'These are mostly free heroes']);
  {
    let list = out.teams.best, team = [];
    for (const raw of tm.split('\n')) {
      const l = raw.trim();
      if (!l) continue;
      if (l === 'Teams to avoid') { list = out.teams.avoid; team = []; continue; }
      const w = l.match(/^([\d.]+)%$/), r = l.match(/^([\d,]+) runs$/);
      if (w) { team.wr = num(w[1]); continue; }
      if (r) { if (team.length === 4 && team.wr != null) list.push([team.slice(), team.wr, num(r[1])]); team = []; continue; }
      if (names.has(l)) team.push(l); else team = [];
    }
  }

  // 1d. Souvenirs good on anyone / usually not worth it
  const bestBtn = btnText('Best souvenirs');
  if (bestBtn) {
    bestBtn.click(); await sleep(600); await reveal();
    const tt = main(), list = s => s.split('\n').map(x => x.trim()).filter(x => x.length > 2);
    out.good = list(between(tt, 'Good on almost anyone who can get them', ['Usually not worth it']));
    const sk = list(between(tt, 'Usually not worth it', ['\nANTIQUES\n']));
    const stop = sk.findIndex(x => names.has(x));
    out.skip = sk.slice(0, stop >= 0 ? stop : 8);
  }
  // 2. Tier lists per hard difficulty
  for (const d of ['Harlequin', 'Puppet King', 'Insanity']) {
    const b = btnText(d); if (!b) continue;
    b.click(); await sleep(700);
    const tt = main(), rows = tierList(tt), n = tt.match(/Only ([\d,]+) runs/);
    if (rows.length >= 20) out.hard[d] = {runs: n ? num(n[1]) : null, rows};
  }
  { const b = btnText('All'); if (b) { b.click(); await sleep(600); } }

  // 3. Hero cards
  for (const name of names) {
    const btn = [...document.querySelectorAll('button,a,[role=button]')]
      .find(x => x.textContent.trim().startsWith(name) && /[+−±-]\d/.test(x.textContent));
    if (!btn) continue;
    btn.click();
    let seg = '';
    for (let k = 0; k < 8; k++) {
      await sleep(200);
      const tt = main(), i = tt.indexOf('Back to the list');
      if (i < 0) continue;
      let e = tt.indexOf('counters in regular Dota', i);
      if (e < 0) e = tt.indexOf('\nNew heroes, first runs', i);
      seg = tt.slice(i, e > i ? e : i + 6000);
      if (seg.split('\n').slice(0, 8).map(x => x.trim()).includes(name)) break;
      seg = '';
    }
    if (!seg) continue;
    const H = out.heroes[name], ls = seg.split('\n').map(x => x.trim());
    const ni = ls.indexOf(name), role = ls.slice(ni + 1).find(Boolean) || '';
    H.role = /·/.test(role) ? role.split('·')[0].trim() : (/Cogs|Free/.test(role) ? '' : role);
    const wr = seg.match(/Win rate\n([\d.]+)%/), pk = seg.match(/Picked in\n([\d.]+)%/);
    if (wr) H.wr = num(wr[1]);
    if (pk) H.pick = num(pk[1]);
    const sk = between(seg, 'SKILL ORDER\n', ['GOOD TO KNOW', 'WIN RATE BY MEDAL']).split('\n').map(s => s.trim()).filter(Boolean);
    H.skills = sk.slice(0, 3); H.skillNote = sk.slice(3).join(' ');
    H.tips = between(seg, 'GOOD TO KNOW\n', ['WIN RATE BY MEDAL', 'BEST TEAMMATES']).split('\n').map(s => s.trim()).filter(Boolean);
    H.medal = [...between(seg, 'WIN RATE BY MEDAL\n', ['BEST TEAMMATES', 'BEST SOUVENIRS']).matchAll(/([^\n]+)\n([\d.]+)%/g)].map(m => [m[1].trim(), num(m[2])]);
    H.mates = [...between(seg, 'BEST TEAMMATES\n', ['BEST SOUVENIRS', 'ANTIQUES YOU CAN', 'LATE GAME']).matchAll(/([^\n]+)\n([\d.]+)%\n([\d,]+) runs/g)]
      .map(m => [m[1].trim(), num(m[2]), num(m[3])]);
    const bs = between(seg, 'BEST SOUVENIRS\n', ['All ' + name + ' souvenirs', 'ANTIQUES YOU CAN', 'LATE GAME']);
    const sv = s => s.split('\n').map(x => x.trim()).filter(x => x.length > 2 && !/^Nothing clearly|^To start with|^Later in the run/.test(x)).slice(0, 5);
    const st = sv(between(bs, 'To start with', ['Later in the run'])), la = sv(between(bs, 'Later in the run', ['\u0000']));
    if (st.length) out.souvenirs[name] = st;
    if (la.length) out.later[name] = la;
    const li = between(seg, 'LATE GAME ITEMS\n', ['Teams that are winning', '\n\n' + name + ' counters']);
    const lr = li.match(/From ([\d,]+) runs/);
    H.lateRuns = lr ? num(lr[1]) : null;
    H.late = [...between(li, 'how many runs ended with it\n', ['\nBest\n']).matchAll(/([\d.]+)%\n([^\n%]+?)(?:EVENT)?(?=\n|$)/g)].map(m => [m[2].trim(), num(m[1])]);
    H.lateBest = [...between(li, 'wins with it\n', ['\nBest value']).matchAll(/([+−-][\d.]+)%\n([^\n%]+?)(?:EVENT)?(?=\n|$)/g)].map(m => [m[2].trim(), num(m[1])]);
  }
  { const back = btnText('Back to the list', 'button,a'); if (back) { back.click(); await sleep(300); } }

  return out;
}
