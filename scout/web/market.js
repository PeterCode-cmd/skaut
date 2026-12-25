import { T } from './czas.js';
import { esc, money, pc } from './charts.js';
import { flip, calm } from './motion.js';
/* Zdanie i filtry pracuja na tej samej liscie warunkow. src 'q' = ze zdania, 'f' = ustawione recznie (reczne wygrywa). */
const EX = () => [
  'lewy skrzydłowy poniżej 24 lat, xG od 0,2, średnio 4 gole i 4 asysty na sezon',
  'lewonożny stoper do 24 lat, dobrze gra piłką, do 1,5 mln',
  'szóstka, która dużo odbiera i nie traci piłek, nie z Ekstraklasy',
  `ktoś jak ${T.wzor}, ale młodszy`,
  'rosły napastnik z Bałkanów, minimum 3 gole głową',
];
const NEW = () => ({
  q: '',
  conds: [],
  drop: [],
  similar: null,
  notes: {},
  sort: '',
  dir: -1,
  n: 40,
  cols: [],
  asked: '',
});
export const ms = NEW();
let FD,
  FB = {};
const ls = (k, v) => {
  try {
    if (v === undefined) return localStorage[k];
    localStorage[k] = v;
  } catch {}
};
/* widok panelu: on | off | wide; zwiniete grupy; sposob ustawiania progow */
const UI = {
  view: ls('fview') || 'on',
  shut: new Set(JSON.parse(ls('fshut') || '["l","c"]')),
  mode: ls('fmode') || 'v',
  row: null,
  find: '',
};
const GR = {
    BR: 'GK',
    SO: 'CB',
    LO: 'FB',
    PO: 'FB',
    LW: 'FB',
    PW: 'FB',
    DP: 'CM',
    SP: 'CM',
    OP: 'AM',
    LS: 'AM',
    PS: 'AM',
    N: 'ST',
  },
  XY = {
    BR: [50, 92],
    LO: [13, 72],
    SO: [50, 77],
    PO: [87, 72],
    LW: [11, 54],
    DP: [50, 61],
    PW: [89, 54],
    SP: [50, 46],
    LS: [14, 25],
    OP: [50, 30],
    PS: [86, 25],
    N: [50, 12],
  },
  AB = {
    BR: 'BR',
    SO: 'ŚO',
    LO: 'LO',
    PO: 'PO',
    LW: 'LW',
    PW: 'PW',
    DP: 'DP',
    SP: 'ŚP',
    OP: 'OP',
    LS: 'LS',
    PS: 'PS',
    N: 'N',
  };
const BASIC = new Set(['age', 'value', 'height', 'mins', 'contract', 'form']);
const GROUPS = [
  ['fo', 'Gra i forma', (f) => f.g == 'Gra i forma' || f.k == 'caps'],
  ['st', 'Strzelanie', (f) => f.g == 'Strzelanie'],
  ['kr', 'Kreacja i podania', (f) => f.g == 'Kreacja i podania'],
  ['dr', 'Drybling i utrzymanie piłki', (f) => f.g == 'Drybling i utrzymanie piłki'],
  ['ob', 'Obrona i pojedynki', (f) => f.g == 'Obrona i pojedynki'],
  ['br', 'Bramkarz', (f) => f.g == 'Bramkarz'],
  ['ro', 'Rola i profil', (f) => f.g == 'Ogólny profil' || f.g.startsWith('Rola')],
  ['dy', 'Dyscyplina i stałe fragmenty', (f) => f.g == 'Dyscyplina i stałe fragmenty'],
  ['ry', 'Rynek i prognozy', (f) => f.g == 'Rynek'],
];
const RG = {
  GK: 'Rola: bramkarz',
  CB: 'Rola: stoper',
  FB: 'Rola: boczny',
  CM: 'Rola: pomocnik',
  AM: 'Rola: skrzydłowy',
  ST: 'Rola: napastnik',
};
const scale = (f) => (f.u == '%' ? 100 : f.u == 'eur' ? 1e-6 : 1),
  num = (x, d = 2) => (x == null ? '' : String(+(+x).toFixed(d)).replace('.', ',')),
  unit = { lat: 'lat', cm: 'cm', eur: 'mln €', '%': '%', 90: 'na mecz', min: 'min', m: 'm', pct: '' };
const dg = (f) => (f.u == '90' || f.u == 'eur' ? 2 : f.u == '%' ? 0 : f.d),
  show = (f, v, p) => (v == null ? '' : p ? String(Math.round(v)) : num(v * scale(f), dg(f)));
const SH = {
    g12: 'Gole, 12 mies.',
    a12: 'Asysty, 12 mies.',
    ga12: 'Gole i asysty, 12 mies.',
    gs: 'Gole, ten sezon',
    as: 'Asysty, ten sezon',
    sg: 'Gole na sezon',
    sa: 'Asysty na sezon',
    mins: 'Minuty',
    s120: 'Minuty, 4 mies.',
    share: 'Udział minut',
    startp: 'Od początku',
    airp: 'W powietrzu, %',
    air: 'Wygrane w powietrzu',
    injm: 'Mecze z urazem',
    ppl: 'Gra w Ekstraklasie',
    up: 'Ruch w górę',
    q50: 'Prognoza wartości',
    mv12: 'Zmiana wartości',
    gap: 'Taniej o',
    outg: 'Gole zza pola',
    subg: 'Gole z ławki',
    f3: 'Podania w tercję',
    caps: 'Kadra',
  },
  shn = (f) => SH[f.k] || name(f);
const ALT = {
    air: 'głową główki',
    airp: 'głową główki',
    lost: 'traci',
    passp: 'technika gra piłką',
    chances: 'kluczowe podania',
    bcc: 'okazje',
    conv: 'wykończenie',
    over: 'wykończenie skuteczność',
    recov: 'odbiór',
    fks: 'wolne',
    fkg: 'wolne',
    pk: 'karne jedenastki',
    corner: 'stałe fragmenty rogi',
    injm: 'kontuzje',
    injd: 'kontuzje',
    cupm: 'liga mistrzów europy konferencji europa',
    cupg: 'liga mistrzów europy konferencji',
    up: 'transfer awans',
    drib: 'kiwka jeden na jeden',
    keep: 'pewność przy piłce',
    f3: 'gra do przodu progresywne',
    long: 'przerzuty',
    cross: 'wrzutki',
    caps: 'kadra',
    startp: 'pierwszy skład',
    card: 'kartki',
    past: 'minięty ograny',
    sweep: 'libero',
    ppl: 'nadaje się',
    savep: 'obronione',
    hg: 'główki',
    subg: 'joker rezerwowy',
    b2b: 'box to box',
  },
  CODE = {},
  code = (t) => {
    if (!CODE.x) {
      for (const k in FD.pos) CODE[FD.pos[k]] = AB[k];
      CODE.x = 1;
    }
    return CODE[t] || t;
  };
const name = (f) => (f.g.startsWith('Rola') ? f.h[0].toUpperCase() + f.h.slice(1) : f.l),
  norm = (t) =>
    t
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/ł/g, 'l');
export const preload = async (api) => {
  if (!FD) {
    FD = await api('/api/fields');
    FB = Object.fromEntries(FD.fields.map((f) => [f.k, f]));
  }
};
/* wejscie z innych stron z gotowymi warunkami */
export const openWith = (conds) => {
  Object.assign(ms, NEW(), { conds: conds.map((c, i) => ({ ...c, src: 'f', id: 'z' + i })) });
  location.hash = '#/rynek';
};
export function setup(x) {
  const { lgn, app, $, $$, api, LS, who, upc, nearRows, wait, many, th0, setSeq } = x;
  const post = async (b) => {
    const r = await fetch('/api/find', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(b),
    });
    if (!r.ok) throw Error((await r.json().catch(() => ({}))).detail || 'Błąd serwera');
    return r.json();
  };
  const get = (f, m) => ms.conds.find((c) => c.f == f && (!m || (c.m || 'v') == m) && !c.extra),
    grp = () => {
      const p = get('pos');
      if (!p || p.no) return '';
      const s = new Set(p.in.map((k) => GR[k]));
      return s.size == 1 ? [...s][0] : '';
    },
    hist = (F) => F.hist[grp()] || F.hist[''];
  return function market() {
    let last = null,
      my = 0;
    app.innerHTML = `<div class="mk field">
      <div class="mkr">
      <h1>Rynek</h1>
      <div class="qb wide"><input type="search" id="q" aria-label="Opisz zawodnika" placeholder="Opisz piłkarza, np. ${EX()[1]}" value="${esc(ms.q)}" autocomplete="off"><kbd aria-hidden="true">/</kbd>
      <div class="hint" id="ex" hidden></div></div></div>
      <div class="chips" id="ch" aria-live="polite"></div></div>
 <div class="find" id="find"><aside class="side" id="side" aria-label="Filtry">
      <div class="sh">
      <h2>Filtry <em id="fc"></em></h2><button class="lk2" id="rs">Wyczyść</button><button class="ib" id="wd"></button><button class="ib" id="hd">Ukryj</button></div>
      <div class="sb" id="sb"></div>
      <div class="sf"><button class="btn pri" id="go"></button></div></aside>
 <div class="res2">
      <div class="rbar"><button class="btn" id="sf"></button><span class="count" id="n"></span><button class="btn" id="rz" data-tip="Nie sama cena: także liga, poziom, wiek, minuty i zamożność klubu. Sprawdzone na 5081 transferach. Pensji nie znamy">W zasięgu Ekstraklasy</button><select id="so" aria-label="Sortowanie"></select>
      <div class="pop" id="co"></div><button class="btn" id="sv" data-tip="Zapisane wyszukiwania pojawią się po kliknięciu pola wyszukiwania">Zapisz</button><button class="btn" id="csv" data-tip="Pobierz wynik do arkusza">CSV</button></div>
      <div class="list" id="t"></div></div></div>`;
    const S = $('#side'),
      B = $('#sb');
    /* ---- uklad: panel siega zawsze do dolu okna ---- */
    const fit = () => {
      if (!S.isConnected) return (removeEventListener('scroll', fit), removeEventListener('resize', fit));
      const t = Math.max(S.parentElement.getBoundingClientRect().top, 56);
      S.style.setProperty('--h', Math.max(innerHeight - t, 320) + 'px');
    };
    addEventListener('scroll', fit, { passive: true });
    addEventListener('resize', fit);
    const small = () => innerWidth <= 860,
      view = (v) => {
        if (v) {
          UI.view = v;
          if (!small() || v != 'wide') ls('fview', v);
        }
        const w = small()
            ? v && v != 'off' && v != 'init'
              ? 'wide'
              : 'off'
            : UI.view == 'init'
              ? 'on'
              : UI.view,
          F = $('#find');
        F.dataset.v = w;
        document.body.classList.toggle('noscroll', w == 'wide');
        const n = last?.conds.length || 0;
        $('#sf').innerHTML = `Filtry${n ? ` <em>${n}</em>` : ''}`;
        $('#sf').setAttribute('aria-expanded', w != 'off');
        $('#wd').textContent = w == 'wide' ? (small() ? 'Zamknij' : 'Zwiń do boku') : 'Rozszerz';
        $('#hd').hidden = w == 'wide' && small();
        fit();
      };
    $('#sf').onclick = () => view(small() ? 'wide' : 'on');
    $('#hd').onclick = () => view('off');
    $('#wd').onclick = () => view(small() ? 'off' : UI.view == 'wide' ? 'on' : 'wide');
    $('#go').onclick = () => view(small() ? 'off' : 'on');
    /* ---- zmiany warunkow ---- */
    const touch = () => {
        ms.n = 40;
        side();
        run();
      },
      drop = (f) => {
        if (!ms.drop.includes(f)) ms.drop.push(f);
      };
    const put = (c, quiet) => {
      const i = ms.conds.findIndex(
        (k) => k.f == c.f && !k.extra && (!FB[c.f] || (k.m || 'v') == (c.m || 'v') || k.id == c.id),
      );
      c = { ...c, src: 'f', id: c.id || ms.conds[i]?.id || Math.random().toString(36).slice(2) };
      delete c.label;
      delete c.bez;
      delete c.nie_wiem;
      if (i < 0) ms.conds.push(c);
      else ms.conds[i] = c;
      quiet ? live() : touch();
      return c;
    };
    const del = (c, quiet) => {
        ms.conds = ms.conds.filter((k) => k != c);
        if (c.src == 'q') drop(c.f);
        quiet ? live() : touch();
      },
      live = wait(() => {
        ms.n = 40;
        run();
      }, 110);
    /* ---- elementy panelu ---- */
    const multi = (id, l, opts, sel, ph) =>
      `<details class="mult" data-m="${id}">
        <summary>${
        sel.length
          ? `<b>${esc(
              sel
                .map((k) => opts.find((o) => o[0] == k)?.[1] ?? k)
                .slice(0, 3)
                .join(', '),
            )}${sel.length > 3 ? ` i ${sel.length - 3} więcej` : ''}</b>`
          : `<span class="mut">${ph}</span>`
      }</summary>
        <div class="mbox"><input type="search" placeholder="Szukaj" aria-label="Szukaj: ${l}">
        <div class="mlist">${opts.map(([k, t, n]) => `<label><input type="checkbox" value="${esc(String(k))}"${sel.some((s) => s == k) ? ' checked' : ''}><span>${esc(t)}</span>${n ? `<em>${n}</em>` : ''}</label>`).join('')}</div></div></details>`;
    const rng = (f, l) => {
      const c = get(f) || {},
        F = FB[f];
      return `<div class="rg" data-r="${f}"><span>${l}</span><input inputmode="decimal" data-e="lo" aria-label="${l} od" placeholder="od" value="${show(F, c.lo)}"><i>–</i><input inputmode="decimal" data-e="hi" aria-label="${l} do" placeholder="do" value="${show(F, c.hi)}"><small>${unit[F.u] || ''}</small></div>`;
    };
    const sec = (k, t, h, n) =>
      `<section class="fs${UI.shut.has(k) ? ' shut' : ''}" data-k="${k}"><button class="fh" aria-expanded="${!UI.shut.has(k)}">${t}${n ? `<em>${n}</em>` : ''}</button>
        <div class="fb">${h}</div></section>`;
    const stepOf = (F, p) =>
      p
        ? 1
        : F.u == '%'
          ? 0.01
          : F.u == '90'
            ? F.d >= 2
              ? 0.01
              : F.d
                ? 0.05
                : 1
            : F.d == 2
              ? 0.01
              : F.d
                ? 0.1
                : 1;
    const lim = (F, p) => {
      if (p) return [0, 100];
      const h = hist(F),
        s = stepOf(F, p);
      const r = (v) => +v.toFixed(4);
      return h ? [r(Math.floor(h.a / s + 1e-9) * s), r(Math.ceil(h.b / s - 1e-9) * s)] : [0, 1];
    };
    const part = (F, c, p) => {
      if (p) return (c.hi ?? 100) - (c.lo ?? 0);
      const h = hist(F);
      if (!h) return null;
      const w = (h.b - h.a) / 24;
      let a = 0,
        t = 0;
      h.c.forEach((v, i) => {
        const m = h.a + w * (i + 0.5);
        t += v;
        if (m >= (c.lo ?? -1e18) && m <= (c.hi ?? 1e18)) a += v;
      });
      return (a / t) * 100;
    };
    const said = (F, c, p) => {
      if (!c) return '';
      const lo = c.lo != null ? show(F, c.lo, p) : null,
        hi = c.hi != null ? show(F, c.hi, p) : null,
        u = F.u == '%' && !p ? '%' : '';
      if (p)
        return lo != null && hi == null
          ? `najlepsze ${100 - lo}%`
          : lo == null
            ? `do ${hi} pct.`
            : `${lo}–${hi} pct.`;
      return lo != null && hi != null ? `${lo}–${hi}${u}` : lo != null ? `od ${lo}${u}` : `do ${hi}${u}`;
    };
    const hs = (F, c) => {
      const h = hist(F);
      if (!h) return '';
      const lo = c?.lo ?? -Infinity,
        hi = c?.hi ?? Infinity,
        w = (h.b - h.a) / 24;
      return `<svg class="hs" viewBox="0 0 240 20" preserveAspectRatio="none" aria-hidden="true">${h.c
        .map((v, i) => {
          const m = h.a + w * (i + 0.5),
            y = v ? Math.max(Math.pow(v / 100, 0.6) * 20, 1.5) : 0;
          return `<rect x="${i * 10 + 0.5}" width="9" y="${(20 - y).toFixed(1)}" height="${y.toFixed(1)}" class="${c && m >= lo && m <= hi ? 'on' : ''}"/>`;
        })
        .join('')}</svg>`;
    };
    const row = (F) => {
      const c = get(F.k),
        only = F.u == 'pct',
        p = only || (c ? c.m == 'p' : UI.mode == 'p' && F.p),
        [a, b] = lim(F, p),
        s = stepOf(F, p),
        op = UI.row == F.k,
        q = !p && hist(F)?.q,
        lw = F.low && !p,
        sh = c && part(F, c, p);
      return `<div class="cd${c ? ' act' : ''}${c?.nice ? ' nice' : ''}" data-f="${F.k}">
        <div class="ct"><button class="nm2" data-op aria-expanded="${!!op}"${F.h && !F.g.startsWith('Rola') ? ` data-tip="${esc(F.h)}"` : ''}>${esc(name(F))}</button><output>${said(F, c, p) || `<span class="mut">${p ? 'percentyl' : unit[F.u] || ''}</span>`}</output>${c ? `<button data-x aria-label="Usuń filtr: ${esc(name(F))}">×</button>` : ''}</div>
  <div class="hw${p ? ' flat' : ''}">${p ? '' : hs(F, c)}
        <div class="dual"><input type="range" data-s2="lo" aria-label="${esc(name(F))} od" min="${a}" max="${b}" step="${s}" value="${c?.lo ?? a}"><input type="range" data-s2="hi" aria-label="${esc(name(F))} do" min="${a}" max="${b}" step="${s}" value="${c?.hi ?? b}"></div></div>
  ${
    op
      ? `<div class="mo">
        <div class="rg"><input inputmode="decimal" data-e="lo" aria-label="Od" placeholder="od" value="${show(F, c?.lo, p)}"><i>–</i><input inputmode="decimal" data-e="hi" aria-label="Do" placeholder="do" value="${show(F, c?.hi, p)}"><small>${p ? 'percentyl' : unit[F.u] || ''}</small></div>${F.p ? `<div class="seg sm2" data-md><button data-v="v" class="${p ? '' : 'on'}" aria-pressed="${!p}">Wartość</button><button data-v="p" class="${p ? 'on' : ''}" aria-pressed="${p}">Na tle ligi</button></div>` : ''}
  <div class="qk">${(p
    ? [
        [50, 'lepsi niż połowa'],
        [75, 'najlepsze 25%'],
        [90, 'najlepsze 10%'],
      ]
    : q
      ? (lw
          ? [
              [q[2], 'mediana'],
              [q[1], 'najlepsze 25%'],
              [q[0], 'najlepsze 10%'],
            ]
          : [
              [q[2], 'mediana'],
              [q[3], 'najlepsze 25%'],
              [q[4], 'najlepsze 10%'],
            ]
        ).map(([v, l]) => [v, `${l}: ${show(F, v)}`])
      : []
  )
    .map(([v, l]) => `<button data-q="${v}" data-low="${lw ? 1 : ''}">${l}</button>`)
    .join('')}</div>
  ${c ? `<label class="nc"><input type="checkbox" data-n${c.nice ? ' checked' : ''}> tylko mile widziane</label>${sh != null && !p ? `<p class="mut">Spełnia to około ${Math.round(sh)}% graczy${grp() ? ' na tej pozycji' : ''}.</p>` : ''}` : ''}</div>`
      : ''
  }</div>`;
    };
    const relevant = (F) => {
      const g = grp();
      if (BASIC.has(F.k)) return false;
      if (!g) return true;
      if (F.g.startsWith('Rola')) return F.g == RG[g];
      if (F.g == 'Bramkarz') return g == 'GK';
      if (g == 'GK') return !['Strzelanie', 'Drybling i utrzymanie piłki', 'Ogólny profil'].includes(F.g);
      return true;
    };
    const side = () => {
      if (!S.isConnected) return;
      const top = B.scrollTop,
        ae = document.activeElement,
        key = ae &&
          B.contains(ae) && [
            ae.closest('[data-f]')?.dataset.f,
            ae.dataset.s2,
            ae.dataset.e,
            ae.closest('[data-r]')?.dataset.r,
            ae.id,
            ae.dataset.p,
            ae.closest('.fs')?.dataset.k,
          ],
        P = get('pos') || { in: [] },
        ft = get('foot')?.in || [],
        lg = get('lig'),
        kr = get('nat'),
        rg = get('reg'),
        cl = get('club'),
        ct = get('contract'),
        mo = $$('.mult[open]', B).map((d) => d.dataset.m),
        tg = (f, l, no) =>
          `<label class="tg"><input type="checkbox" data-t="${f}"${no ? ' data-no="1"' : ''}${ms.conds.some((c) => c.f == f && !!c.no == !!no) ? ' checked' : ''}> ${l}</label>`,
        w = norm(UI.find).split(/\s+/).filter(Boolean),
        cnt = (k) => k.filter((f) => get(f)).length;
      const G = GROUPS.map(([k, t, f]) => [
          k,
          t,
          [...FD.fields]
            .sort((a, b) => (a.k == 'caps') - (b.k == 'caps'))
            .filter(
              (F) =>
                f(F) &&
                (relevant(F) || (get(F.k) && !BASIC.has(F.k))) &&
                w.every((z) => norm(name(F) + ' ' + t + ' ' + F.h + ' ' + (ALT[F.k] || '')).includes(z)),
            ),
        ]).filter((g) => g[2].length),
        nst = FD.fields.filter((F) => !BASIC.has(F.k) && get(F.k)).length;
      B.innerHTML = `<div class="cols">
        <div class="bsc">${sec(
        'p',
        'Pozycja',
        `<div class="mp" role="group" aria-label="Pozycje">${Object.entries(XY)
          .map(
            ([k, [a, b]]) =>
              `<button data-p="${k}" aria-pressed="${P.in.includes(k)}" class="${P.in.includes(k) ? 'on' : ''}" style="left:${a}%;top:${b}%" data-tip="${esc(FD.pos[k])}" aria-label="${esc(FD.pos[k])}">${AB[k]}</button>`,
          )
          .join('')}</div>
  ${
    P.in.length
      ? `<div class="mpo"><label>Gra tam co najmniej <select id="pm2">${[
          [0.1, '10%'],
          [0.25, '25%'],
          [0.5, '50%'],
          [0.75, '75%'],
        ]
          .map(([v, l]) => `<option value="${v}"${(P.min || 0.25) == v ? ' selected' : ''}>${l}</option>`)
          .join(
            '',
          )}</select> minut</label>${P.in.length > 1 ? `<label class="tg"><input type="checkbox" id="pa"${P.all ? ' checked' : ''}> musi grać na każdej z nich</label>` : ''}</div>`
      : ''
  }`,
        P.in.length,
      )}
  ${sec(
    'b',
    'Podstawowe',
    `<div class="bs">${rng('age', 'Wiek')}${rng('value', 'Wartość')}${rng('height', 'Wzrost')}${rng('mins', 'Minuty')}
      <div class="rg"><span>Kontrakt</span><select id="ctr" aria-label="Kontrakt"><option value="">dowolny</option>${[
      ['hi', T.konm, `do ${T.kont}`],
      ['hi', T.konm + 6, `do grudnia ${T.kony}`],
      ['hi', T.konm + 100, `do czerwca ${T.kony + 1}`],
      ['lo', T.konm + 100, `co najmniej do czerwca ${T.kony + 1}`],
    ]
      .map(
        ([e, v, l]) =>
          `<option value="${e}${v}"${ct && ct[e] == v && ct[e == 'hi' ? 'lo' : 'hi'] == null ? ' selected' : ''}>${l}</option>`,
      )
      .join(
        '',
      )}${ct && ![T.konm, T.konm + 6, T.konm + 100].includes(ct.hi ?? ct.lo) ? '<option selected value="x">według zdania</option>' : ''}</select></div>
  <div class="rg"><span>Noga</span>
      <div class="seg sm2" id="ftg">${[
    ['left', 'lewa'],
    ['right', 'prawa'],
    ['both', 'obie'],
  ]
    .map(
      ([k, l]) =>
        `<button data-v="${k}" class="${ft.includes(k) ? 'on' : ''}" aria-pressed="${ft.includes(k)}">${l}</button>`,
    )
    .join('')}</div></div></div>`,
    cnt(['age', 'value', 'height', 'mins', 'contract', 'foot']),
  )}
  ${sec(
    'l',
    'Liga, kraj i klub',
    `<span class="lb">Liga${lg?.no ? ' (wykluczone)' : ''}</span>${multi(
      'lig',
      'Liga',
      FD.lig.map((l) => [l[0], l[1], l[2]]),
      lg?.in || [],
      'wszystkie ligi',
    )}<label class="tg"><input type="checkbox" id="nl"${lg?.no ? ' checked' : ''}${lg ? '' : ' disabled'}> wyklucz wybrane ligi</label><label class="tg"><input type="checkbox" id="n3"${lg?.no && [47, 87, 53, 54, 55].every((k) => lg.in.includes(k)) ? ' checked' : ''}> pomiń 5 najmocniejszych lig</label><span class="lb">Narodowość</span>${multi('nat', 'Narodowość', FD.nat, kr?.in || [], 'dowolna')}<span class="lb">Region (liga lub narodowość)</span>${multi('reg', 'Region', FD.reg, rg?.in || [], 'dowolny')}<span class="lb">Klub Ekstraklasy</span>${multi('club', 'Klub', FD.club, cl?.in || [], 'dowolny')}`,
    cnt(['lig', 'nat', 'reg', 'club', 'kraj']),
  )}
  ${sec('c', 'Cechy szczególne', `${tg('now', 'dostępny do gry (bez urazu i zawieszenia)', 1)}<label class="tg"><input type="checkbox" data-g="form"${get('form')?.lo != null ? ' checked' : ''}> ostatnio lepiej niż zwykle</label>${tg('loan', 'na wypożyczeniu')}${tg('inv', 'odwrócony skrzydłowy')}${tg('multi', 'gra na co najmniej dwóch pozycjach')}${tg('eu', 'paszport UE (według narodowości)')}`, cnt(['form']) + ms.conds.filter((c) => ['now', 'loan', 'inv', 'multi', 'eu'].includes(c.f)).length)}</div>
  <div class="stb">
        <div class="stt">
        <h3>Statystyki${nst ? ` <em>${nst}</em>` : ''}</h3><button class="lk2" id="all">${G.every((g) => UI.shut.has(g[0])) ? 'Rozwiń wszystkie' : 'Zwiń wszystkie'}</button></div>
        <div class="sth"><input type="search" id="ff" placeholder="Szukaj statystyki" aria-label="Szukaj statystyki" value="${esc(UI.find)}">
        <div class="seg sm2" id="md" data-tip="Wartość: konkretna liczba. Na tle ligi: porównanie z graczami na tej pozycji w tej samej lidze"><button data-v="v" class="${UI.mode == 'v' ? 'on' : ''}" aria-pressed="${UI.mode == 'v'}">Wartość</button><button data-v="p" class="${UI.mode == 'p' ? 'on' : ''}" aria-pressed="${UI.mode == 'p'}">Na tle ligi</button></div></div></div>
  <div class="grs">${G.map(([k, t, f]) => sec(w.length ? '_' + k : k, t, f.map(row).join(''), f.filter((F) => get(F.k)).length)).join('') || '<p class="mut">Nie ma takiej statystyki. Szybkości, pressingu i zarobków nie ma w danych.</p>'}</div></div>`;
      $('#fc').textContent = ms.conds.length || '';
      mo.forEach((m) => {
        const d = $(`.mult[data-m=${m}]`, B);
        if (d) d.open = true;
      });
      B.scrollTop = top;
      pb();
      if (key) {
        const [f, s2, e, r, id, p, k] = key,
          el = f
            ? $(`[data-f="${f}"] ${s2 ? `[data-s2=${s2}]` : e ? `[data-e=${e}]` : '[data-op]'}`, B)
            : r
              ? $(`[data-r=${r}] [data-e=${e}]`, B)
              : id
                ? document.getElementById(id)
                : p
                  ? $(`[data-p=${p}]`, B)
                  : k
                    ? $(`.fs[data-k=${k}] .fh`, B)
                    : null;
        el?.focus({ preventScroll: true });
        if (el?.type == 'search') el.setSelectionRange(el.value.length, el.value.length);
      }
    };
    const paint = (d) => {
        const [a, b] = $$('input', d),
          m = +a.min,
          r = a.max - m || 1;
        d.style.setProperty('--a', ((a.value - m) / r) * 100 + '%');
        d.style.setProperty('--b', ((b.value - m) / r) * 100 + '%');
      },
      pb = () => $$('.dual', B).forEach(paint);
    const fOf = (e) => FB[e.closest('.cd')?.dataset.f],
      rd = (v, f, p) => {
        v = v.trim().replace(',', '.');
        if (v === '') return null;
        const n = +v;
        return isFinite(n) ? (p ? n : n / scale(f)) : undefined;
      },
      isP = (F) => {
        const c = get(F.k);
        return F.u == 'pct' || (c ? c.m == 'p' : UI.mode == 'p' && !!F.p);
      };
    const toggle = (f, k) => {
      const c = get(f),
        a = new Set((c?.in || []).map(String));
      a.has(String(k)) ? a.delete(String(k)) : a.add(String(k));
      if (a.size) put({ ...c, f, in: [...a] });
      else if (c) del(c);
    };
    const clear = () => {
      Object.assign(ms, NEW());
      UI.find = '';
      UI.row = null;
      $('#q').value = '';
      touch();
    };
    $('#rs').onclick = clear;
    B.onclick = (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      const F = fOf(b),
        c = F && get(F.k),
        d = b.dataset;
      if (b.classList.contains('fh')) {
        const s = b.parentElement,
          k = s.dataset.k,
          o = s.classList.toggle('shut');
        b.setAttribute('aria-expanded', !o);
        o ? UI.shut.add(k) : UI.shut.delete(k);
        return ls('fshut', JSON.stringify([...UI.shut].filter((z) => z[0] != '_')));
      }
      if (b.id == 'all') {
        const g = GROUPS.map((z) => z[0]),
          o = g.every((z) => UI.shut.has(z) || !$(`.fs[data-k=${z}]`, B));
        g.forEach((z) => (o ? UI.shut.delete(z) : UI.shut.add(z)));
        ls('fshut', JSON.stringify([...UI.shut]));
        return side();
      }
      if (b.closest('#md')) {
        UI.mode = d.v;
        ls('fmode', d.v);
        return side();
      }
      if (d.p) toggle('pos', d.p);
      else if (b.closest('#ftg')) toggle('foot', d.v);
      else if (d.x != null) {
        UI.row = null;
        del(c);
      } else if (d.op != null) {
        UI.row = UI.row == F.k ? null : F.k;
        side();
      } else if (b.parentElement.dataset.md != null) {
        const p = d.v == 'p';
        if (!c) {
          UI.mode = d.v;
          ls('fmode', d.v);
          return side();
        }
        if ((c.m == 'p') != p) {
          const q = hist(F)?.q;
          ms.conds = ms.conds.filter((k) => k != c);
          if (c.src == 'q') drop(c.f);
          put({
            f: c.f,
            id: c.id,
            nice: c.nice,
            ...(p ? { m: 'p', lo: 75 } : F.low ? { hi: q?.[1] } : { lo: q?.[3] }),
          });
        }
      } else if (d.q != null) {
        const n = { ...(c || { f: F.k, ...(isP(F) && F.p ? { m: 'p' } : {}) }) };
        delete n.lo;
        delete n.hi;
        n[d.low ? 'hi' : 'lo'] = +d.q;
        put(n);
      }
    };
    B.oninput = (e) => {
      const t = e.target;
      if (t.id == 'ff') {
        UI.find = t.value;
        return side();
      }
      if (t.type == 'search' && t.closest('.mbox')) {
        const v = norm(t.value);
        return $$('label', t.closest('.mbox')).forEach((l) => (l.hidden = !norm(l.textContent).includes(v)));
      }
      if (t.dataset.s2) {
        const F = fOf(t),
          d = t.parentElement,
          k = t.closest('.cd'),
          [a, b] = $$('input', d),
          p = isP(F);
        if (+a.value > +b.value) t == a ? (a.value = b.value) : (b.value = a.value);
        let c = get(F.k);
        const n = { ...(c || { f: F.k, ...(p && F.p ? { m: 'p' } : {}) }) };
        delete n.strict;
        +a.value <= +a.min ? delete n.lo : (n.lo = +a.value);
        +b.value >= +b.max ? delete n.hi : (n.hi = +b.value);
        const off = n.lo == null && n.hi == null;
        if (off) {
          if (c) del(c, true);
          c = null;
        } else c = put(n, true);
        k.classList.toggle('act', !off);
        $('output', k).innerHTML =
          said(F, c, p) || `<span class="mut">${p ? 'percentyl' : unit[F.u] || ''}</span>`;
        const lo = $('[data-e=lo]', k),
          hi = $('[data-e=hi]', k);
        if (lo) {
          lo.value = show(F, n.lo, p);
          hi.value = show(F, n.hi, p);
        }
        const h = hist(F);
        if (!p && h)
          $$('.hs rect', k).forEach((r, i) => {
            const m = h.a + ((h.b - h.a) / 24) * (i + 0.5);
            r.classList.toggle('on', !off && m >= (n.lo ?? -1e18) && m <= (n.hi ?? 1e18));
          });
        paint(d);
      }
    };
    B.onchange = (e) => {
      const t = e.target,
        F = fOf(t);
      if (t.dataset.s2) {
        UI.row = get(F.k) ? F.k : null;
        return side();
      }
      if (t.dataset.e) {
        const f = t.closest('[data-r]')?.dataset.r || F.k,
          X = FB[f],
          c = get(f),
          p = BASIC.has(f) ? false : isP(X),
          v = rd(t.value, X, p);
        t.setAttribute('aria-invalid', v === undefined);
        if (v === undefined) return;
        const n = { ...(c || { f, ...(p && X.p ? { m: 'p' } : {}) }) };
        delete n.strict;
        v == null ? delete n[t.dataset.e] : (n[t.dataset.e] = v);
        if (n.lo != null && n.hi != null && n.lo > n.hi) [n.lo, n.hi] = [n.hi, n.lo];
        if (n.lo == null && n.hi == null) return c && del(c);
        return put(n);
      }
      if (t.dataset.n != null) {
        const n = { ...get(F.k) };
        t.checked ? (n.nice = true) : delete n.nice;
        return put(n);
      }
      if (t.id == 'pm2') return put({ ...get('pos'), min: +t.value });
      if (t.id == 'pa') return put({ ...get('pos'), all: t.checked });
      if (t.id == 'n3') {
        const k = get('lig'),
          T = [47, 87, 53, 54, 55],
          a = [...(k?.no ? k.in : []).filter((x) => !T.includes(x)), ...(t.checked ? T : [])];
        ms.conds = ms.conds.filter((c) => c != k);
        return a.length ? put({ f: 'lig', in: a, no: true }) : touch();
      }
      if (t.id == 'nl') {
        const k = get('lig');
        if (k) put({ ...k, no: t.checked });
        return;
      }
      if (t.id == 'ctr') {
        const k = get('contract');
        if (!t.value) return k && del(k);
        if (t.value != 'x') return put({ f: 'contract', [t.value.slice(0, 2)]: +t.value.slice(2) });
        return;
      }
      if (t.dataset.t) {
        const k = ms.conds.find((z) => z.f == t.dataset.t);
        return t.checked
          ? put({
              f: t.dataset.t,
              ...(t.dataset.no ? { no: true } : {}),
              ...(t.dataset.t == 'multi' ? { lo: 2 } : {}),
            })
          : k && del(k);
      }
      if (t.dataset.g) {
        const k = get(t.dataset.g);
        return t.checked ? put({ f: t.dataset.g, lo: 1.28 }) : k && del(k);
      }
      const m = t.closest('.mult');
      if (m && t.type == 'checkbox') {
        const id = m.dataset.m,
          a = $$('input:checked', m).map((z) => z.value),
          k = get(id),
          v = id == 'lig' || id == 'club' ? a.map(Number) : a,
          sc = $('.mlist', m).scrollTop;
        if (v.length) put({ ...k, f: id, in: v });
        else if (k) del(k);
        const d = $(`.mult[data-m=${id}]`, B);
        $('.mlist', d).scrollTop = sc;
      }
    };
    /* ---- wynik ---- */
    const dyn = () =>
      [
        ...new Set([
          ...ms.conds
            .flatMap((c) => (c.f == 'any' ? c.of.map((z) => z.f) : [c.f]))
            .filter((k) => FB[k] && !['age', 'value', 'lvl'].includes(k)),
          ...(ms.sort && FB[ms.sort] && !['age', 'value', 'lvl'].includes(ms.sort) ? [ms.sort] : []),
          ...ms.cols,
        ]),
      ].slice(0, 8);
    const body = () => ({
      conds: ms.conds,
      similar: ms.similar?.id,
      sort: ms.sort,
      dir: ms.dir,
      limit: ms.n,
      cols: dyn(),
    });
    const chips = (r) => {
      const n = ms.notes;
      $('#ch').innerHTML =
        (ms.similar
          ? `<button class="chip" data-sim aria-label="Usuń: podobny do ${esc(ms.similar.name)}">podobny stylem do: ${esc(ms.similar.name)} ×</button>`
          : '') +
        r.conds
          .map(
            (c, i) =>
              `<button class="chip${c.nice ? ' soft' : ''}" data-i="${i}" data-tip="${c.nice ? 'Mile widziane, wpływa na kolejność' : `Bez tego warunku: ${th0(c.bez)} ${many(c.bez)}${c.nie_wiem ? `\nW tym bez danych: ${c.nie_wiem}` : ''}`}\nKliknij, aby usunąć" aria-label="Usuń warunek: ${esc(c.label)}">${esc(c.label)} ×</button>`,
          )
          .join('') +
        (n.words?.length ? `<span class="chip no">nie rozumiem: ${esc(n.words.join(', '))}</span>` : '') +
        (n.nope || []).map((t) => `<span class="chip no">nie ma danych o: ${esc(t)}</span>`).join('') +
        (n.notes || []).map((t) => `<span class="chip no">${esc(t)}</span>`).join('') +
        (n.fixed || [])
          .map((t) => `<span class="chip no">„${esc(t[0])}” czytam jako „${esc(t[1])}”</span>`)
          .join('') +
        (r.conds.length + !!ms.similar > 1
          ? '<button class="chip clr" data-clear>Wyczyść wszystko</button>'
          : '');
    };
    const SO = () =>
      [
        ['', 'Dopasowanie'],
        ['level', 'Poziom'],
        ['value', 'Wartość'],
        ['age', 'Wiek'],
        ['ppl', 'Szansa gry w Ekstraklasie'],
        ['q50', 'Prognoza wartości'],
        ...dyn().map((k) => [k, name(FB[k])]),
      ].filter((a, i, z) => z.findIndex((b) => b[0] == a[0]) == i);
    const th = (k, l, cls = '', tip = '') =>
      `<th class="${cls}"${(ms.sort || last?.sort) == k ? ` aria-sort="${ms.dir < 0 ? 'descending' : 'ascending'}"` : ''}><button data-s="${k}"${tip ? ` data-tip="${esc(tip)}"` : ''}>${esc(l)}${(ms.sort || last?.sort) == k ? (ms.dir < 0 ? ' ↓' : ' ↑') : ''}</button></th>`;
    const table = (r) => {
      const C = dyn(),
        wide = C.length > 1,
        W = new Set(LS.get('watch'));
      return `<div class="scroll" id="sc">
        <table class="tb fnd">
        <thead>
        <tr>${th('name', 'Zawodnik')}
        <th>Pozycja</th>${th(ms.similar && !ms.sort ? 'sim' : 'score', ms.similar && !ms.sort ? 'Podobieństwo' : ms.conds.length ? 'Dopasowanie' : 'Ocena', 'r h1', '60% to cechy, o które pytasz, 30% poziom gry, 10% regularność')}${th('age', 'Wiek', 'r')}${th('value', 'Wartość', 'r')}${C.map((k) => th(k, shn(FB[k]), 'r dy', name(FB[k]) + (FB[k].u == '90' ? ', na 90 minut' : FB[k].h ? '. ' + FB[k].h : ''))).join('')}${C.length > 2 ? '' : th('lvl', 'Poziom w lidze', 'r h2')}${wide ? '' : th('ppl', 'Gra w Ekstraklasie', 'r h2', 'Szansa na regularną grę, jeśli kupi go przeciętny klub Ekstraklasy')}
        <th class="h1"><span class="vh">Obserwuj</span></th></tr></thead>
        <tbody>${r.rows
        .map(
          (p) =>
            `<tr data-id="${p.id}">
              <td>${who(p, esc(lgn(p)))}</td>
              <td class="ps" data-tip="${esc(p.pp.join(', '))}"><b>${code(p.pp[0] || '')}</b> ${p.pp.slice(1).map(code).join(' ')}</td>
              <td class="r h1"><b class="money">${ms.similar && !ms.sort ? p.sim + '%' : p.score}</b></td>
              <td class="r">${p.age == null ? '<span class="mut">–</span>' : Math.floor(p.age)}</td>
              <td class="r">${p.value == null ? '<span class="mut">brak wyceny</span>' : `<span class="money">${money(p.value)}</span>`}</td>${C.map(
              (k) => {
                const [v, q] = p.v[k];
                return `<td class="r dy"${q != null ? ` data-tip="Lepiej niż ${q}% graczy na pozycji w lidze"` : ''}>${v == 'brak danych' ? '<span class="mut">–</span>' : esc(v.replace(/ (na mecz|min|cm|m|lat)$/, ''))}${q != null ? `<i class="qb2"><u style="width:${q}%"></u></i>` : ''}</td>`;
              },
            ).join(
              '',
            )}${C.length > 2 ? '' : `<td class="r h2">${p.g == 'GK' ? '<span class="mut" data-tip="Ocena bramkarza z danych prawie nie powtarza się rok do roku">nie oceniamy</span>' : (p.lvl ?? p.own) == null ? '<span class="mut" data-tip="Mniej niż 450 minut w ostatnim roku, więc nie oceniamy poziomu">mała próba</span>' : Math.round(p.lvl ?? p.own)}</td>`}${wide ? '' : `<td class="r h2">${p.ek ? '<span class="mut">już tu gra</span>' : (p.zas != null ? p.zas < 10 : p.value > 3e6) ? '<span class="mut">poza zasięgiem</span>' : upc(p.ppl)}</td>`}
              <td class="r h1"><button class="star${W.has(p.id) ? ' on' : ''}" data-w="${p.id}" aria-pressed="${W.has(p.id)}" aria-label="Obserwuj: ${esc(p.name)}">${W.has(p.id) ? '★' : '☆'}</button></td></tr>`,
        )
        .join('')}</tbody></table></div>`;
    };
    const relax = (r) => {
      const z = r.conds
        .map((c, i) => [c, i])
        .filter(([c]) => c.bez > 0)
        .sort((a, b) => b[0].bez - a[0].bez);
      return `<div class="empty">
        <h2>Nikt nie spełnia wszystkich warunków</h2>${
        z.length
          ? `<p>Usuń jeden z nich:</p>
            <div class="rx">${z
              .slice(0, 6)
              .map(
                ([c, i]) =>
                  `<button class="btn" data-i="${i}">${esc(c.label)} <em>${c.bez} ${many(c.bez)}</em></button>`,
              )
              .join('')}</div>`
          : '<p>Usuń co najmniej dwa warunki. Żaden pojedynczy nie wystarczy.</p>'
      }</div>`;
    };
    const run = async () => {
      const t = ++my;
      let r;
      const none = ms.q.trim() && !ms.conds.length && !ms.similar && !ms.sort && ms.notes.words?.length;
      try {
        r = await post({ ...body(), miss: !!none });
      } catch (e) {
        if (t == my && $('#t'))
          $('#t').innerHTML =
            `<div class="empty"><h2>Nie udało się wyszukać</h2><p>${esc(e.message)}</p></div>`;
        return;
      }
      if (t != my || !$('.mk')) return;
      last = r;
      setSeq(r.ids);
      chips(r);
      view();
      const rz = get('zas')?.lo >= 20;
      $('#rz').classList.toggle('on', rz);
      $('#rz').setAttribute('aria-pressed', rz);
      $('#n').innerHTML = `${th0(r.total)} <small>${many(r.total)}</small>`;
      $('#go').textContent = r.total
        ? `Pokaż ${th0(r.total)} ${many(r.total)}`
        : 'Nikt nie pasuje, zobacz dlaczego';
      $('#fc').textContent = ms.conds.length || '';
      $('#so').innerHTML = SO()
        .map(([k, l]) => `<option value="${k}"${ms.sort == k ? ' selected' : ''}>Sortuj: ${esc(l)}</option>`)
        .join('');
      flip(
        $('#t'),
        () =>
          ($('#t').innerHTML = none
            ? `<div class="empty">
              <h2>Nie rozumiem tego opisu</h2>
              <p>Nie ma takiego nazwiska ani klubu w bazie. Spróbuj opisać pozycję, wiek, cenę lub styl gry.</p></div>`
            : (r.rows.length
                ? table(r) +
                  (r.total > r.rows.length ? '<button class="btn more" id="mo">Pokaż więcej</button>' : '')
                : relax(r)) + nearRows(r.near)),
      );
      stick();
      if ($('#mo'))
        $('#mo').onclick = (e) => {
          e.stopPropagation();
          ms.n += 60;
          run();
        };
    };
    const stick = () => {
      const c = $('#sc');
      if (c) c.classList.toggle('fits', c.scrollWidth <= c.clientWidth + 1);
    };
    addEventListener('resize', function f() {
      if (!S.isConnected) return removeEventListener('resize', f);
      stick();
      if (!small()) view();
    });
    /* dodawanie kolumn */
    {
      const c = $('#co');
      c.innerHTML =
        '<div class="add"><input type="search" placeholder="+ kolumna" aria-label="Dodaj kolumnę" autocomplete="off"><div class="al" hidden></div></div>';
      const al = $('.al', c),
        inp = $('input', c),
        draw = () => {
          const w = norm(inp.value).split(/\s+/).filter(Boolean),
            m = FD.fields.filter(
              (f) =>
                !dyn().includes(f.k) &&
                !['age', 'value', 'lvl'].includes(f.k) &&
                w.every((z) => norm(name(f) + ' ' + f.g + ' ' + (ALT[f.k] || '')).includes(z)),
            ),
            g = [...new Set(m.map((f) => f.g))];
          al.innerHTML =
            (ms.cols.length
              ? `<h4>Dodane</h4>${ms.cols.map((k) => `<button data-u="${k}">${esc(name(FB[k]))}<small>usuń</small></button>`).join('')}`
              : '') +
            g
              .map(
                (k) =>
                  `<h4>${esc(k)}</h4>${m
                    .filter((f) => f.g == k)
                    .map((f) => `<button data-a="${f.k}">${esc(name(f))}</button>`)
                    .join('')}`,
              )
              .join('');
          al.hidden = false;
        };
      inp.oninput = inp.onfocus = inp.onclick = draw;
      al.onclick = (e) => {
        const b = e.target.closest('button');
        if (!b) return;
        b.dataset.a ? ms.cols.push(b.dataset.a) : (ms.cols = ms.cols.filter((k) => k != b.dataset.u));
        al.hidden = true;
        inp.value = '';
        run();
      };
    }
    const ask = async () => {
        const q = ms.q.trim(),
          man = ms.conds.filter((c) => c.src == 'f');
        if (!q) {
          ms.conds = man;
          ms.similar = null;
          ms.notes = {};
          ms.drop = [];
          if (ms.asked) ms.sort = '';
          ms.asked = '';
          return touch();
        }
        const r = await api('/api/parse?q=' + encodeURIComponent(q));
        if (q != ms.q.trim() || !$('.mk')) return;
        ms.asked = q;
        ms.conds = [
          ...r.conds
            .filter((c) => !ms.drop.includes(c.f) && !man.some((m) => m.f == c.f && !c.extra))
            .map((c, i) => ({ ...c, src: 'q', id: 'q' + i + c.f })),
          ...man,
        ];
        ms.similar = r.similar;
        ms.notes = r;
        ms.sort = r.sort?.[0] || '';
        ms.sort = ms.sort == 'lvl' ? 'level' : ms.sort;
        ms.dir = r.sort?.[1] ?? -1;
        touch();
      },
      later = wait(ask, 260);
    /* podpowiedzi i zapisane wyszukiwania pod polem */
    const hint = (o) => {
      const h = $('#ex'),
        s = LS.get('saved');
      h.hidden = !o || !!ms.q.trim();
      if (h.hidden) return;
      h.innerHTML =
        (s.length
          ? `<h4>Zapisane</h4>${s.map((z, i) => `<div class="sv1"><button data-l="${i}">${esc(z.name)}</button><button data-d="${i}" aria-label="Usuń zapisane: ${esc(z.name)}">×</button></div>`).join('')}`
          : '') +
        `<h4>Przykłady</h4>${EX()
          .map((t, i) => `<button data-e="${i}">${t}</button>`)
          .join('')}`;
    };
    $('#q').onfocus = $('#q').onclick = () => hint(true);
    $('#q').oninput = (e) => {
      ms.q = e.target.value;
      ms.drop = [];
      hint(true);
      later();
    };
    $('#q').onkeydown = (e) => {
      if (e.key == 'Escape' || e.key == 'Enter') hint(false);
    };
    $('#ex').onclick = (e) => {
      const b = e.target.closest('button'),
        d = b?.dataset;
      if (!d) return;
      if (d.e != null) {
        Object.assign(ms, NEW(), { q: EX()[d.e] });
        $('#q').value = ms.q;
        hint(false);
        ask();
      } else if (d.l != null) {
        const z = LS.get('saved')[d.l];
        Object.assign(ms, structuredClone(z.s), { n: 40 });
        $('#q').value = ms.q;
        hint(false);
        touch();
      } else {
        const s = LS.get('saved');
        s.splice(d.d, 1);
        LS.set('saved', s);
        hint(true);
      }
    };
    app.onpointerdown = (e) => {
      if (!e.target.closest('.add')) $$('.al').forEach((a) => (a.hidden = true));
      if (!e.target.closest('.qb')) $('#ex').hidden = true;
      $$('.mult[open]').forEach((d) => {
        if (!d.contains(e.target)) d.open = false;
      });
    };
    const kill = (e) => {
      if (e.target.closest('[data-clear]')) {
        clear();
        return true;
      }
      const b = e.target.closest('[data-i]');
      if (b) {
        const c = last.conds[+b.dataset.i],
          k = ms.conds.find((z) => z.f == c.f && (z.m || 'v') == (c.m || 'v') && !!z.extra == !!c.extra);
        if (k) del(k);
        return true;
      }
      if (e.target.closest('[data-sim]')) {
        ms.similar = null;
        touch();
        return true;
      }
    };
    $('#ch').onclick = kill;
    $('#rz').onclick = () => {
      const v = get('zas');
      v?.lo >= 20 ? del(v) : put({ f: 'zas', lo: 20 });
    };
    $('#so').onchange = (e) => {
      ms.sort = e.target.value;
      ms.dir = e.target.value == 'age' ? 1 : -1;
      run();
    };
    $('#t').onclick = (e) => {
      if (kill(e)) return;
      const w = e.target.closest('[data-w]');
      if (w) {
        const i = +w.dataset.w,
          a = LS.get('watch'),
          o = !a.includes(i);
        LS.set('watch', o ? [...a, i] : a.filter((z) => z != i));
        w.classList.toggle('on', o);
        w.textContent = o ? '★' : '☆';
        w.setAttribute('aria-pressed', o);
        return;
      }
      const b = e.target.closest('[data-s]');
      if (b) {
        const k = b.dataset.s,
          s = k == 'score' || k == 'sim' ? '' : k,
          cur = ms.sort || '';
        ms.dir = s == cur ? -ms.dir : /name|age/.test(k) ? 1 : -1;
        ms.sort = s;
        return run();
      }
      const t = e.target.closest('tr[data-id]');
      if (t && !e.target.closest('a,button')) location.hash = '#/p/' + t.dataset.id;
    };
    $('#sv').onclick = (e) => {
      if (!ms.conds.length && !ms.similar) return;
      const s = LS.get('saved'),
        n = (ms.q.trim() || last.conds.map((c) => c.label).join(', ')).slice(0, 90);
      LS.set(
        'saved',
        [
          {
            name: n,
            s: {
              q: ms.q,
              conds: ms.conds,
              drop: ms.drop,
              similar: ms.similar,
              notes: {},
              sort: ms.sort,
              dir: ms.dir,
              cols: ms.cols,
              asked: ms.asked,
            },
          },
          ...s.filter((z) => z.name != n),
        ].slice(0, 12),
      );
      e.target.textContent = 'Zapisano';
      setTimeout(() => {
        if (e.target) e.target.textContent = 'Zapisz';
      }, 1400);
    };
    $('#csv').onclick = async () => {
      const C = dyn(),
        r = await post({ ...body(), limit: 1500 }),
        q = (v) => {
          v = v == null ? '' : String(v);
          if (/^[=+\-@]/.test(v) && !/^-?[\d,.]+( |%|$)/.test(v)) v = "'" + v;
          return '"' + v.replace(/"/g, '""') + '"';
        },
        H = [
          'Zawodnik',
          'Wiek',
          'Pozycje',
          'Klub',
          'Liga',
          'Narodowość',
          'Noga',
          'Wzrost',
          'Kontrakt do',
          'Wartość (€)',
          'Minuty',
          'Dopasowanie',
          'Poziom w lidze',
          ...C.map((k) => name(FB[k])),
        ],
        L = r.rows.map((p) => [
          p.name,
          String(p.age).replace('.', ','),
          p.pp.join(' / '),
          p.club,
          p.league,
          p.nat,
          FD.foot[p.foot] || '',
          p.height,
          p.contract,
          p.value,
          p.mins,
          p.score,
          p.lvl ?? p.own,
          ...C.map((k) => p.v[k][0]),
        ]),
        a = document.createElement('a');
      a.href = URL.createObjectURL(
        new Blob(['\ufeff' + [H, ...L].map((z) => z.map(q).join(';')).join('\r\n')], { type: 'text/csv' }),
      );
      a.download = 'wyszukiwanie.csv';
      a.click();
      URL.revokeObjectURL(a.href);
    };
    side();
    view(small() ? 'off' : undefined);
    run();
  };
}
