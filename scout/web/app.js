import {
  esc,
  money,
  pc,
  dec,
  mount,
  clearCharts,
  leagueMap,
  filterMap,
  setCard,
  hideTip,
  valueChart,
  formChart,
  spark,
  bar,
  pitchMap,
  shotMap,
} from './charts.js';
import { setup, preload, openWith } from './market.js';
import { moveBox, bindMove, testRows } from './move.js';
import { setupLook } from './look.js';
import { factCard, mountFacts, quiz, ranking } from './facts.js';
import { compareSetup } from './compare.js';
import { abroadSetup, abroad, preAbroad } from './abroad.js';
import { T, zima } from './czas.js';
import { go, share, slide, count, reveal, flip, calm } from './motion.js';
const $ = (s, e = document) => e.querySelector(s),
  $$ = (s, e = document) => [...e.querySelectorAll(s)],
  app = $('#app'),
  root = document.documentElement;
let VER,
  stale = false;
const seen = (r) => {
  const v = r.headers.get('x-skaut');
  if (v) {
    VER ??= v;
    if (v != VER) stale = true;
  }
  return r;
};
const api = async (u) => {
  const r = seen(await fetch(u));
  if (!r.ok) throw Error((await r.json().catch(() => ({}))).detail || 'Błąd serwera');
  return r.json();
};
const LS = {
    get: (k) => {
      try {
        return JSON.parse(localStorage[k] || '[]');
      } catch {
        return [];
      }
    },
    set: (k, v) => {
      localStorage[k] = JSON.stringify(v);
      cnt();
    },
  },
  cnt = () => {
    for (const [i, k] of [
      ['#wc', 'watch'],
      ['#cc', 'cmp'],
    ]) {
      const e = $(i),
        v = String(LS.get(k).length || '');
      if (e.textContent != v) {
        e.textContent = v;
        if (v && !calm())
          e.animate([{ transform: 'scale(1.7)' }, { transform: 'none' }], {
            duration: 320,
            easing: 'cubic-bezier(.2,1.6,.4,1)',
          });
      }
    }
  };
setupLook({
  load: async () => {
    CL ??= await api('/api/clubs');
    return CL.filter((c) => c.lig == 196).sort((a, b) => a.name.localeCompare(b.name, 'pl'));
  },
});
let D;
const G = { GK: 'Bramkarze', CB: 'Stoperzy', FB: 'Boczni', CM: 'Środek', AM: 'Ofensywni', ST: 'Napastnicy' },
  G1 = {
    GK: 'Bramkarz',
    CB: 'Środkowy obrońca',
    FB: 'Boczny obrońca',
    CM: 'Środkowy pomocnik',
    AM: 'Skrzydłowy / ofensywny',
    ST: 'Napastnik',
  },
  FOOT = { left: 'lewonożny', right: 'prawonożny', both: 'obunożny' };
const CLUB = {
  Cracovia: ['#b5102a', '#fff'],
  'GKS Katowice': ['#f5c518', '#111'],
  'Górnik Zabrze': ['#1c4a9b', '#fff'],
  'Jagiellonia Białystok': ['#f4c300', '#111'],
  'Korona Kielce': ['#c9221c', '#fff'],
  'Lech Poznań': ['#14489e', '#fff'],
  'Legia Warszawa': ['#0e5a36', '#fff'],
  'Motor Lublin': ['#f7d117', '#111'],
  'Piast Gliwice': ['#1c54a5', '#fff'],
  'Pogoń Szczecin': ['#5b1a34', '#fff'],
  'Radomiak Radom': ['#12713a', '#fff'],
  'Raków Częstochowa': ['#b5121b', '#fff'],
  'Śląsk Wrocław': ['#0d6e3b', '#fff'],
  'Widzew Łódź': ['#c70f1c', '#fff'],
  'Wieczysta Kraków': ['#f0c419', '#111'],
  'Wisła Kraków': ['#c4161c', '#fff'],
  'Wisła Płock': ['#1763b0', '#fff'],
  'Zagłębie Lubin': ['#a8480a', '#fff'],
};
const col = (p) => {
    const c = CLUB[p.club];
    return c ? `--c:${c[0]};--k:${c[1]}` : '';
  },
  yr = (a) => {
    if (a == null) return 'wiek nieznany';
    const n = Math.floor(a);
    return n + (n % 10 > 1 && n % 10 < 5 && (n < 10 || n > 20) ? ' lata' : ' lat');
  },
  mon = (d) => (d ? new Date(d).toLocaleDateString('pl-PL', { month: 'short', year: 'numeric' }) : '–'),
  th0 = (n) => (n == null ? '–' : Math.round(n).toLocaleString('pl-PL')),
  cap = (s) => s[0].toUpperCase() + s.slice(1),
  posn = (p) =>
    p.pos ||
    (p.side && p.side != 'O' && /FB|AM/.test(p.g)
      ? (p.side == 'L' ? 'Lewy ' : 'Prawy ') + (p.g == 'FB' ? 'obrońca' : 'skrzydłowy')
      : G1[p.g]);
const ini = (n) =>
    n
      .split(/\s+/)
      .map((x) => x[0])
      .filter((_, i, z) => !i || i == z.length - 1)
      .join(''),
  av = (p) =>
    `<span class="av" style="${col(p)}" aria-hidden="true">${p.photo ? `<img src="${esc(p.photo)}" alt="" loading="lazy">` : esc(ini(p.name))}</span>`,
  club = (p) =>
    `${p.crest ? `<img class="crest" src="${esc(p.crest)}" alt="" loading="lazy">` : ''}${esc(p.club || 'bez klubu')}`;
const pln = (n, a, b, c) => (n == 1 ? a : n % 10 > 1 && n % 10 < 5 && (n % 100 < 10 || n % 100 > 20) ? b : c);
const FORM = (t) =>
  t == null
    ? ['–', '']
    : t >= 1.28
      ? ['lepsza niż zwykle', 'up']
      : t <= -1.28
        ? ['słabsza niż zwykle', 'down']
        : ['jak zwykle', ''];
const form = (t) => {
  const [l, c] = FORM(t);
  return `<span class="frm ${c}" data-tip="Ostatnie 8 występów wobec reszty roku.\nTo opis: w testach nie zapowiadał kolejnych meczów">${c ? (c == 'down' ? '↓ ' : '↑ ') : ''}${l}</span>`;
};
let CL,
  RS,
  NOTES,
  SEQ = [];
const PC = {},
  pl = (id) =>
    (PC[id] ??= api('/api/players/' + id).catch((e) => {
      delete PC[id];
      throw e;
    })),
  loadBase = async () => {
    [RS, CL] = await Promise.all([RS ?? api('/api/research'), CL ?? api('/api/clubs')]);
  };
const STAT = { see: 'Do obejrzenia', yes: 'Polecam', wait: 'Obserwuję dalej', no: 'Odrzucony' };
let intro = false;
const st = {
  q: '',
  ids: null,
  conds: [],
  g: '',
  club: '',
  a1: '',
  v1: '',
  m: '',
  pre: '',
  sort: 'value',
  dir: -1,
  n: 40,
};
const PRE = {
  mlodzi: [
    'Młodzi, którzy już grają',
    'Do 22 lat, co najmniej połowa minut drużyny',
    (p) => p.age < 23 && p.share >= 0.5 && p.mins >= 700,
  ],
  okazje: [
    'Okazje do odsprzedaży',
    'Do 26 lat, poziom od 60, cena niższa, niż wynika z gry',
    (p) => p.age < 27 && p.mins >= 700 && p.lvl >= 60 && p.gap >= 0.15,
  ],
  sprzedaz: [
    'Następni na sprzedaż',
    'Co najmniej 25% szans na ruch do silniejszej ligi',
    (p) => p.up >= 0.25,
  ],
  get kontrakt() {
    return [
      'Kończą się kontrakty',
      `Do końca ${T.kont}, grali min. 900 minut`,
      (p) => p.contract && p.contract <= T.kon && p.mins >= 900,
    ];
  },
};
const cols = [
  ['name', 'Zawodnik'],
  ['age', 'Wiek', 1, 'h1'],
  ['mins', 'Minuty (rok)', 1, 'h2'],
  ['lvl', 'Poziom'],
  ['form', 'Forma', 0, 'h2'],
  ['value', 'Wartość', 1],
  ['gap', 'Cena wobec gry', 1, 'h1'],
  ['up', 'Ruch w górę', 1, 'h1'],
  ['contract', 'Kontrakt', 1, 'h2'],
];
const lvl = (p) =>
  p.g == 'GK'
    ? '<span class="mut sm" data-tip="Ocena bramkarza z danych prawie nie powtarza się rok do roku, więc jej nie podajemy">nie oceniamy</span>'
    : p.lvl != null
      ? `<div class="lv${p.mins < 700 ? ' thin' : ''}"><b>${p.lvl}</b><small class="iv">${p.lo}–${p.hi}</small>
        <div class="rng"><u style="left:${p.lo}%;right:${100 - p.hi}%"></u><i style="left:${p.lvl}%"></i></div></div>`
      : '<span class="mut sm">za mało minut</span>';
/* gap: o ile wartosc z modelu gry jest wyzsza (+) albo nizsza (-) od ceny */
const gap = (x) =>
  x == null
    ? '–'
    : x >= 0.15
      ? `<span class="tag good">tańszy o ${pc(1 - 1 / (1 + x))}</span>`
      : x <= -0.2
        ? `<span class="tag">droższy ${dec(1 / (1 + x), 1)}×</span>`
        : 'zbliżona';
const upc = (x) => (x == null ? '–' : `<b class="money">${pc(x)}</b>`);
const lgn = (p) => (p.was ? `statystyki: ${p.league}` : p.league || '');
const who = (p, s) =>
  `<div class="who">${av(p)}
    <div><a href="#/p/${p.id}">${esc(p.name)}</a>${p.fl ? ` <i class="fl" title="${esc(p.nat || '')}">${p.fl}</i>` : ''}<span class="sub">${club(p)}<span class="h3">, ${s || posn(p).toLowerCase()}</span></span></div></div>`;
const head = (cs, s) =>
  `<thead>
    <tr>${cs.map(([k, l, r, h]) => `<th class="${r ? 'r ' : ''}${h || ''}"${s.sort == k ? ` aria-sort="${s.dir < 0 ? 'descending' : 'ascending'}"` : ''}><button data-s="${k}">${l}${s.sort == k ? (s.dir < 0 ? ' ↓' : ' ↑') : ''}</button></th>`).join('')}</tr></thead>`;
const rows = (ps) =>
  `<table class="tb">${head(cols, st)}
    <tbody>${ps.map((p) => `<tr data-id="${p.id}">
    <td>${who(p)}</td>
    <td class="r h1">${Math.floor(p.age)}</td>
    <td class="r h2">${th0(p.mins)}</td><td${p.lvl != null ? ` data-tip="Lepszy niż ${p.lvl}% na swojej pozycji\nZ 80% pewnością: ${p.lo}–${p.hi}${p.mins < 700 ? '\nMała próba minut, ocena wstępna' : ''}"` : ''}>${lvl(p)}</td>
    <td class="h2">${form(p.form)}</td>
    <td class="r"><span class="money">${money(p.value)}</span></td>
    <td class="r h1">${gap(p.gap)}</td>
    <td class="r h1" data-tip="Szansa na przejście do silniejszej ligi w ciągu roku\nŚrednia ligi: ${pc(D.upb)}">${upc(p.up)}</td>
    <td class="r h2">${mon(p.contract)}</td></tr>`).join('')}</tbody></table>`;
const sorted = (ps) =>
  [...ps].sort((a, b) => {
    if (st.ord) return st.ord.get(a.id) - st.ord.get(b.id);
    const x = a[st.sort],
      y = b[st.sort];
    if (x == null) return 1;
    if (y == null) return -1;
    return (typeof x == 'string' ? x.localeCompare(y, 'pl') : x - y) * st.dir;
  });
const bind = (el, re, s = st) => {
  el.onclick = (e) => {
    const b = e.target.closest('[data-s]');
    if (b) {
      const k = b.dataset.s;
      s.ord = null;
      s.dir = s.sort == k ? -s.dir : /name|age|contract/.test(k) ? 1 : -1;
      s.sort = k;
      return re();
    }
    const t = e.target.closest('tr[data-id]');
    if (t && !e.target.closest('a,button')) location.hash = '#/p/' + t.dataset.id;
  };
};
const many = (k) => (k == 1 ? 'zawodnik' : 'zawodników'),
  chips = (r) =>
    r.conds.map((x) => `<span class="chip">${esc(x)}</span>`).join('') +
    (r.words?.length ? `<span class="chip no">nie rozumiem: ${esc(r.words.join(', '))}</span>` : '') +
    (r.nope || []).map((x) => `<span class="chip no">brak danych o: ${esc(x)}</span>`).join('');
const wait = (f, ms = 200) => {
  let t;
  return (...a) => {
    clearTimeout(t);
    t = setTimeout(() => f(...a), ms);
  };
};
const nearRows = (n) =>
  n.length
    ? `<section class="near">
      <h2>Byli blisko</h2>
      <p class="mut">Nie spełniają dokładnie jednego warunku.</p>
      <div class="ngrid">${n.map((x) => `<a href="#/p/${x.p.id}">${av(x.p)}<span><b>${esc(x.p.name)}</b><span class="sub">${esc(x.p.club || '')}, ${yr(x.p.age)}, ${money(x.p.value)}</span><span class="sub miss">${esc(x.cond)}: ma ${esc(x.val)}</span></span></a>`).join('')}</div></section>`
    : '';
function list() {
  const clubs = [...new Set(D.players.map((p) => p.club))].sort((a, b) => a.localeCompare(b, 'pl'));
  app.innerHTML = `<div class="band field home">
    <div>
    <h1>Kto rządzi w Ekstraklasie?</h1>
    <div class="qb"><input type="search" id="q" aria-label="Szukaj zawodnika" placeholder="np. lewy obrońca do 23 lat, do 1 mln" value="${esc(st.q)}"><kbd aria-hidden="true">/</kbd></div>
    <div class="chips" id="ch"></div>
    <div class="pre">${Object.entries(
    PRE,
  )
    .map(
      ([k, [l, d, f]]) =>
        `<button data-p="${k}"><strong>${l}</strong><span>${d}</span><em>${D.players.filter(f).length}</em></button>`,
    )
    .join(
      '',
    )}</div></div>
    <div class="map">
    <div class="cap"><span>Poziom na tle pozycji (w górę) i wartość (w prawo)</span><span><i style="background:var(--card)"></i>do 23 lat &nbsp; <i style="background:var(--dot)"></i>starsi</span></div>
    <div id="map"></div></div></div>
 <div class="bar">
    <div class="seg" id="g"><button data-g="">Wszyscy</button>${Object.entries(G)
   .map(([k, v]) => `<button data-g="${k}">${v}</button>`)
   .join(
     '',
   )}</div><select id="c" aria-label="Klub"><option value="">Wszystkie kluby</option>${clubs.map((c) => `<option${st.club == c ? ' selected' : ''}>${esc(c)}</option>`).join('')}</select><label class="fld">Wiek do <input id="a1" type="number" min="15" max="45" value="${st.a1}"></label><label class="fld">Do <input id="v1" type="number" min="0" step="0.5" value="${st.v1}"> mln €</label><button class="btn" id="mf">Wszystkie filtry</button><span class="count" id="n"></span></div>
    <div class="list" id="t"></div>`;
  $('#mf').onclick = () => {
    const c = [{ f: 'lig', in: [196] }],
      P = {
        GK: ['BR'],
        CB: ['SO'],
        FB: ['LO', 'PO', 'LW', 'PW'],
        CM: ['DP', 'SP'],
        AM: ['LS', 'PS', 'OP'],
        ST: ['N'],
      };
    if (st.g) c.push({ f: 'pos', in: P[st.g] });
    if (st.a1) c.push({ f: 'age', hi: +st.a1 });
    if (st.v1) c.push({ f: 'value', hi: st.v1 * 1e6 });
    if (st.m) c.push({ f: 'mins', lo: +st.m });
    if (st.club) c.push({ f: 'club', in: [D.players.find((p) => p.club == st.club).team] });
    openWith(c);
  };
  let sel = () => true,
    mw = 0,
    mh = 0;
  const M = $('#map');
  mount(M, (w, h) => {
    mw = w;
    mh = h;
    return leagueMap(D.players, sel, w, h);
  });
  if (!intro && !calm()) {
    intro = true;
    M.classList.add('intro');
    setTimeout(() => M.classList.remove('intro'), 1200);
  }
  const hot = (id) => {
    M.querySelector('.hot')?.classList.remove('hot');
    if (id) M.querySelector(`circle[data-id="${id}"]`)?.classList.add('hot');
  };
  $('#t').onpointerover = (e) => {
    const r = e.target.closest('tr[data-id]');
    hot(r?.dataset.id);
    if (r) pl(r.dataset.id).catch(() => {});
  };
  $('#t').onpointerleave = () => hot();
  const re = (keep) => {
    if (keep !== true) st.n = 40;
    const pr = PRE[st.pre]?.[2];
    sel = (p) =>
      (!st.g || p.g == st.g) &&
      (!st.club || p.club == st.club) &&
      (!st.a1 || p.age < +st.a1 + 1) &&
      (!st.v1 || (p.value != null && p.value <= st.v1 * 1e6)) &&
      (!st.m || p.mins >= +st.m) &&
      (!pr || pr(p)) &&
      (!st.ids || st.ids.has(p.id));
    const ps = sorted(D.players.filter(sel));
    SEQ = ps.map((p) => p.id);
    filterMap(M, D.players, sel, mw, mh);
    $('#n').innerHTML = `${ps.length} <small>${many(ps.length)}</small>`;
    $$('#g button').forEach((b) => {
      b.classList.toggle('on', b.dataset.g == st.g);
      b.setAttribute('aria-pressed', b.dataset.g == st.g);
    });
    slide($('#g'), $('#g .on'));
    $$('.pre button').forEach((b) => {
      b.classList.toggle('on', b.dataset.p == st.pre);
      b.setAttribute('aria-pressed', b.dataset.p == st.pre);
    });
    flip(
      $('#t'),
      () =>
        ($('#t').innerHTML =
          (ps.length
            ? rows(ps.slice(0, st.n)) +
              (ps.length > st.n
                ? `<button class="btn more" id="mo">Pokaż kolejnych ${Math.min(60, ps.length - st.n)}</button>`
                : '')
            : `<div class="empty">
              <h2>Nikt nie spełnia tych warunków</h2>
              <p>Poluzuj któryś z filtrów albo poszukaj w 27 innych ligach.</p><button class="btn" id="cl0">Wyczyść filtry</button> <a class="btn lnk" href="#/rynek">Szukaj na całym rynku</a></div>`) +
          nearRows(st.near || [])),
    );
    if ($('#mo'))
      $('#mo').onclick = (e) => {
        e.stopPropagation();
        st.n += 60;
        re(true);
      };
    if ($('#cl0'))
      $('#cl0').onclick = () => {
        Object.assign(st, { q: '', ids: null, near: [], g: '', club: '', a1: '', v1: '', m: '', pre: '' });
        clearCharts();
        list();
      };
  };
  const ask = wait(async () => {
    const q = st.q.trim();
    if (!q) {
      st.ids = null;
      st.ord = null;
      st.near = [];
      $('#ch').innerHTML = '';
      return re();
    }
    const r = await api('/api/search?scope=ek&limit=1&q=' + encodeURIComponent(q));
    if (q != st.q.trim() || !$('#ch')) return;
    st.ids = new Set(r.ids);
    st.ord = r.psort ? new Map(r.ids.map((x, i) => [x, i])) : null;
    st.near = r.near;
    $('#ch').innerHTML = chips(r);
    re();
  });
  $('#q').oninput = (e) => {
    st.q = e.target.value;
    ask();
  };
  $('#g').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) {
      st.g = b.dataset.g;
      re();
    }
  };
  $('#c').onchange = (e) => {
    st.club = e.target.value;
    re();
  };
  for (const k of ['a1', 'v1'])
    $('#' + k).oninput = (e) => {
      st[k] = e.target.value;
      re();
    };
  $('.pre').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) {
      st.pre = st.pre == b.dataset.p ? '' : b.dataset.p;
      re();
    }
  };
  $('#map').onclick = (e) => {
    const i = e.target.dataset?.id;
    if (i) location.hash = '#/p/' + i;
  };
  bind($('#t'), () => re(true));
  re();
  if (st.q) ask();
}
/* ---------- rynek: wyszukiwarka pro ---------- */
const market = setup({
  lgn,
  app,
  $,
  $$,
  api,
  LS,
  who,
  form,
  gap,
  upc,
  nearRows,
  wait,
  many,
  th0,
  pln,
  setSeq: (v) => (SEQ = v),
  total: () => D.n,
});
abroadSetup({
  app,
  $,
  $$,
  many: (k) => many(k),
  th0: (v) => th0(v),
  who: (p, s) => who(p, s),
  av: (p) => av(p),
  form: (t) => form(t),
  setSeq: (v) => (SEQ = v),
  norm: (s) =>
    String(s ?? '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/ł/g, 'l'),
});
/* ---------- kluby ---------- */
function clubsPage() {
  const m = new Map();
  D.players.forEach((p) => {
    if (!m.has(p.club)) m.set(p.club, []);
    m.get(p.club).push(p);
  });
  const C = [...m]
    .map(([n, s]) => {
      const l = s
        .filter((p) => p.lvl != null)
        .sort((a, b) => b.mins - a.mins)
        .slice(0, 11);
      return {
        n,
        t: s[0].team,
        crest: s[0].crest,
        v: s.reduce((a, p) => a + (p.value || 0), 0),
        l: l.reduce((a, p) => a + p.lvl, 0) / Math.max(l.length, 1),
      };
    })
    .sort((a, b) => b.v - a.v);
  app.innerHTML = `<div class="band field">
    <h1>Kogo potrzebuje Twój klub?</h1>
    <p class="mut" style="margin-top:12px">Wybierz klub, a panel wskaże najsłabsze pozycje i kandydatów w jego budżecie.</p></div>
    <div class="tiles">${C.map((c) => `<a href="#/kluby/${c.t}" style="${col({ club: c.n })}">${c.crest ? `<img src="${esc(c.crest)}" alt="">` : ''}<strong>${esc(c.n)}</strong><span>Kadra warta ${money(c.v)}</span><span>Średni poziom najczęściej grających: ${Math.round(c.l)}</span></a>`).join('')}</div>`;
}
/* kandydat: jedno zdanie zawsze widoczne, pelne uzasadnienie po rozwinieciu */
const cand = (p, i, c) => {
  const k = p.case;
  return `<details class="kd" data-id="${p.id}"${i ? '' : ' open'}>
    <summary><span class="kn">${i + 1}</span>${who(p, `${esc(lgn(p))}${p.role ? ', ' + p.role.toLowerCase() : ''}`)}<span class="ks">${yr(p.age)}</span><span class="ks" data-tip="Szansa na co najmniej połowę minut w pierwszym roku w tym klubie"><b class="money">${pc(p.pc)}</b><small>szansa gry</small></span><span class="ks"><b class="money">${money(p.value)}</b><small>${p.free ? '<em class="fr">za darmo ' + (zima(p.contract) ? 'zimą' : 'latem') + '</em>' : 'wartość'}</small></span><span class="kh">${esc(k.head)}</span></summary>
<div class="kb">
    <div>
    <h3>Dlaczego właśnie on</h3><dl>${k.pts.map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join('')}</dl></div>
    <div>${k.cmp.length ? `<h3>${esc(p.name.split(' ').slice(-1)[0])} i obecni gracze klubu</h3>
  <div class="legend"><span><i style="background:var(--s1)"></i>kandydat, w swojej lidze</span><span><i style="background:var(--s2)"></i>średnia podstawowych, w Ekstraklasie</span></div>${k.cmp.map(([a, x, y]) => `<div class="dt"><span>${esc(a)}</span>
  <div class="dtr"><u style="left:${Math.min(x, y)}%;width:${Math.abs(x - y)}%"></u><i style="left:${y}%;background:var(--s2)" data-tip="Obecni: ${y}"></i><i style="left:${x}%;background:var(--s1)" data-tip="${esc(p.name)}: ${Math.min(99, x)}"></i></div></div>`).join('')}` : ''}</div>
<div>
    <h3>Na co uważać</h3>${k.risk.length ? `<ul class="krk">${k.risk.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : '<p class="mut">Dane nie pokazują wyraźnego ryzyka.</p>'}${k.prec?.ex.length ? `<h3 style="margin-top:16px">Kto już przyszedł z tej ligi</h3>
  <p class="sm">${k.prec.ex.map((e) => `${esc(e[0])} (${esc(e[2] || '')}, ${e[4]}): ${e[3]}% minut`).join('<br>')}</p>
  <p class="mut sm">To przykłady, nie prognoza.</p>` : ''}
    <div class="kac">${k.repl ? `<button class="btn" data-vs="${p.id},${k.repl.id}">Porównaj: ${esc(k.repl.name)}</button>` : ''}<a class="btn lnk" href="#/p/${p.id}">Profil</a></div></div></div></details>`;
};
const XY = {
  GK: [[7, 50]],
  CB: [
    [23, 36],
    [23, 64],
  ],
  FB: [
    [31, 12],
    [31, 88],
  ],
  CM: [
    [48, 28],
    [43, 50],
    [48, 72],
  ],
  AM: [
    [72, 17],
    [72, 83],
  ],
  ST: [[86, 50]],
};
function clubPage(c) {
  document.title = c.name + ' · Skaut';
  const S = {
      g: c.needs[0].g,
      vmax: c.cap,
      amax: '',
      role: '',
      scope: 'abroad',
      plan: 'now',
      deal: 'all',
      style: '',
    },
    N = Object.fromEntries(c.needs.map((n) => [n.g, n]));
  const pit = () =>
    `<div class="eleven">${Object.entries(XY)
      .flatMap(([g, xy]) => {
        let core = N[g].players.filter((p) => p.core);
        if (/FB|AM/.test(g))
          core = [...core].sort(
            (a, b) => (({ L: 0, O: 1, P: 2 })[a.side] ?? 1) - ({ L: 0, O: 1, P: 2 }[b.side] ?? 1),
          );
        return xy.map(([x, y], i) => {
          const p = core[i];
          return `<a class="${N[g].need ? 'need' : ''}" ${p ? `href="#/p/${p.id}"` : ''} style="left:${x}%;top:${y}%"${p ? ` data-tip="${esc(p.name)}, ${yr(p.age)}\nPoziom: ${p.lvl ?? 'za mało minut'}\nKontrakt do: ${mon(p.contract)}"` : ''}>${p ? av(p) : '<span class="av">?</span>'}<b>${p ? esc(p.name.split(' ').slice(-1)[0]) : 'brak'}</b></a>`;
        });
      })
      .join('')}</div>`;
  app.innerHTML = `<div class="chero" style="${col({ club: c.name })}">${c.crest ? `<img src="${esc(c.crest)}" alt="">` : ''}
    <div>
    <h1>${esc(c.name)}</h1>
    <div class="meta"><span>${c.n} zawodników</span><span>kadra warta ${money(c.value)}</span><span>średni wiek ${dec(c.age, 1)}</span></div></div></div>
 <div class="sec">
    <section class="w7">
    <h2>Najczęściej grający</h2>
    <p class="mut sm">Według minut z ostatnich 4 miesięcy, w umownym ustawieniu. Kolorowa ramka: pozycja do wzmocnienia.</p>${pit()}</section>
    <section class="w5">
    <h2>Gdzie potrzeba wzmocnień</h2>
    <p class="mut sm">Kolejność podaje model, który sprawdziliśmy na dawnych sezonach${T.demo ? '' : ' 27 lig'}. Kończące się kontrakty podnoszą pozycję dodatkowo. Pasek: w ilu klubach ligi obsada tej pozycji jest gorsza.</p>
    <div class="needs" id="nd">${c.needs.map((n) => `<button data-g="${n.g}"><span><b>${n.name}</b><em class="ur${n.urg}">${['spokojnie', 'warto', 'pilne'][n.urg]}</em></span>${n.zr == null ? '' : `<div class="track" data-tip="Obsada lepsza niż w ${n.zr}% klubów ligi"><i style="width:${Math.max(n.zr, 2)}%"></i></div>`}<small>${n.why.length ? esc(cap(n.why.join('; '))) : 'Typowa sytuacja, bez wyraźnych sygnałów'}</small></button>`).join('')}</div></section></div>
 <div class="sec">${
   c.style
     ? `<section class="w6">
       <h2>Jak gra</h2>
       <p class="mut sm">Na tle 18 drużyn Ekstraklasy w ostatnich 12 miesiącach. Pokazujemy tylko cechy, które powtarzają się z rundy na rundę.</p>${[
         ['pos', 'Posiadanie piłki'],
         ['dir', 'Gra długą piłką'],
         ['air', 'Walka w powietrzu'],
         ['rec', 'Odbiór piłki'],
       ]
         .map(([k, l]) => bar(l, c.style[k], `${l}: częściej niż ${c.style[k]}% drużyn ligi`, { ref: 50 }))
         .join('')}</section>`
     : ''
 }${
   c.buys
     ? `<section class="w6">
       <h2>Na co go stać i kogo bierze</h2>
       <div class="figs" style="grid-template-columns:repeat(3,auto);margin:12px 0 14px">${[
         [`${c.vrank}.`, `kadra pod względem wartości, na ${c.nclub} klubów`],
         [
           `${Math.round((c.buys.free / c.buys.n) * 100)}%`,
           `z ${c.buys.n} definitywnych transferów od ${T.od3} roku było za darmo`,
         ],
         [c.buys.age == null ? '–' : dec(c.buys.age, 1), 'typowy wiek nowego gracza'],
       ]
         .map(([v, l]) => `<div class="fig"><strong>${v}</strong><span>${l}</span></div>`)
         .join(
           '',
         )}</div>
       <p class="mut sm">Pensji klub nie ujawnia, więc ostrzegamy tylko wtedy, gdy gracz jest w wyraźnie bogatszym klubie, niż te, z których naprawdę przychodzą piłkarze do Ekstraklasy.</p></section>`
     : ''
 }</div>
 <div class="sec" id="kand">
    <section class="w12">
    <h2 id="kh"></h2>
    <p class="mut sm">${c.budget.src == 'fee' ? `Tyle klub zwykle płaci najwyżej: trzy czwarte z ${c.budget.n} znanych zakupów od ${T.od3} roku było tańsze lub równe. Rekord to ${money(c.budget.top)} (${esc(c.budget.who)}, ${c.budget.year}).` : 'Budżet to szacunek z wartości kadry, bo znamy za mało kwot transferów tego klubu.'}</p>
    <div class="tools">
    <div class="seg" id="pn"><button data-v="now">Wzmocnienie na już</button><button data-v="invest">Inwestycja</button></div>
    <div class="seg" id="dl"><button data-v="all">Każdy</button><button data-v="free">Za darmo latem</button><button data-v="buy">Do kupienia</button></div>
    <div class="seg" id="sc"><button data-v="abroad">Z zagranicy</button><button data-v="ek">Z Ekstraklasy</button><button data-v="all">Wszyscy</button></div><select id="ro" aria-label="Rola"></select><select id="sy" aria-label="Styl gry"><option value="">Każdy styl gry</option><option value="klub">Jak gra klub dziś</option><option value="pos">Posiadanie piłki</option><option value="dir">Gra bezpośrednia</option><option value="rec">Mocny odbiór</option></select><label class="fld">Budżet do <input id="vm" type="number" step="0.1" min="0.1" value="${S.vmax}"> mln €</label><label class="fld">Wiek do <input id="am" type="number" min="17" max="40"></label><button class="btn" id="mf">Wszystkie filtry</button></div>
    <div id="tg"></div></section></div>`;
  let ROL = {
      GK: ['Grający nogami', 'Dominujący przedpole'],
      CB: ['Wyprowadzający piłkę', 'Od pojedynków', 'Doskakujący'],
      FB: ['Ofensywny', 'Defensywny', 'Rozgrywający'],
      CM: ['Odbierający', 'Rozgrywający', 'Ofensywny'],
      AM: ['Drybler', 'Kreator', 'Strzelec'],
      ST: ['Egzekutor', 'Wieża', 'Łącznik'],
    },
    my = 0;
  const run = async () => {
    const t = ++my;
    $$('#nd button').forEach((b) => {
      b.classList.toggle('on', b.dataset.g == S.g);
      b.setAttribute('aria-pressed', b.dataset.g == S.g);
    });
    for (const [i, k] of [
      ['#pn', 'plan'],
      ['#sc', 'scope'],
      ['#dl', 'deal'],
    ]) {
      $$(i + ' button').forEach((b) => b.classList.toggle('on', b.dataset.v == S[k]));
      slide($(i), $(i + ' .on'));
    }
    $('#kh').textContent = 'Kandydaci: ' + N[S.g].name.toLowerCase();
    $('#ro').innerHTML =
      '<option value="">Każda rola</option>' +
      ROL[S.g].map((r) => `<option${S.role == r ? ' selected' : ''}>${r}</option>`).join('');
    const r = await api(
      `/api/targets/${c.id}?` +
        new URLSearchParams({
          g: S.g,
          vmax: S.vmax || 0,
          amax: S.amax || 0,
          role: S.role,
          scope: S.scope,
          plan: S.plan,
          deal: S.deal,
          style: S.style,
        }),
    );
    if (t != my || !$('#tg')) return;
    SEQ = r.rows.map((p) => p.id);
    flip(
      $('#tg'),
      () =>
        ($('#tg').innerHTML = r.rows.length
          ? `<p class="mut">Najlepsi z ${r.total} zawodników w zasięgu klubu, w tym ${r.nfree} z kontraktem kończącym się do ${T.kont}. ${S.plan == 'now' ? 'Liczy się poziom, szansa na grę w tym klubie i realna cena.' : 'Najwięcej ważą prognoza wartości, poziom i wiek.'}${r.side ? ` Klub ma słabszą obsadę po ${r.side.side == 'L' ? 'lewej' : 'prawej'} stronie, więc tacy gracze dostają premię.` : ''}${r.noted ? ' Klub nie ma wyraźnego stylu, więc ranking go nie uwzględnia.' : r.style.length ? ` Wyżej są gracze pasujący do stylu: ${r.style.join(', ')}. To Twój wybór, a nie gwarancja lepszego transferu.` : ''}</p>
            <div class="kds">${r.rows.map((p, i) => cand(p, i, c)).join('')}</div>`
          : '<div class="empty"><h2>Nikt nie mieści się w tych warunkach</h2><p>Podnieś budżet, wiek albo wybierz inną rolę.</p></div>'),
    );
  };
  $('#mf').onclick = () => {
    const c = [
      {
        f: 'pos',
        in: {
          GK: ['BR'],
          CB: ['SO'],
          FB: ['LO', 'PO', 'LW', 'PW'],
          CM: ['DP', 'SP'],
          AM: ['LS', 'PS', 'OP'],
          ST: ['N'],
        }[S.g],
      },
      { f: 'mins', lo: 700 },
    ];
    if (S.vmax) c.push({ f: 'value', hi: S.vmax * 1e6 });
    if (S.amax) c.push({ f: 'age', hi: +S.amax });
    if (S.scope != 'all') c.push({ f: 'lig', in: [196], ...(S.scope == 'abroad' ? { no: true } : {}) });
    openWith(c);
  };
  const ask = wait(run);
  $('#nd').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) {
      S.g = b.dataset.g;
      S.role = '';
      run();
      if (innerWidth < 1080) $('#kand').scrollIntoView({ behavior: calm() ? 'auto' : 'smooth' });
    }
  };
  $('#pn').onclick = (e) => {
    if (e.target.dataset.v) {
      S.plan = e.target.dataset.v;
      run();
    }
  };
  $('#dl').onclick = (e) => {
    if (e.target.dataset.v) {
      S.deal = e.target.dataset.v;
      run();
    }
  };
  $('#sc').onclick = (e) => {
    if (e.target.dataset.v) {
      S.scope = e.target.dataset.v;
      run();
    }
  };
  $('#ro').onchange = (e) => {
    S.role = e.target.selectedIndex ? e.target.value : '';
    run();
  };
  $('#sy').onchange = (e) => {
    S.style = e.target.value;
    run();
  };
  $('#vm').oninput = (e) => {
    S.vmax = e.target.value;
    ask();
  };
  $('#am').oninput = (e) => {
    S.amax = e.target.value;
    ask();
  };
  $('#tg').onclick = (e) => {
    const v = e.target.closest('[data-vs]');
    if (v) {
      LS.set('cmp', v.dataset.vs.split(',').map(Number));
      location.hash = '#/porownanie';
    }
  };
  run();
}
/* ---------- profil ---------- */
const brief = (p) => {
  const o = [],
    r = p.roles && Object.entries(p.roles).sort((a, b) => b[1] - a[1])[0];
  if (p.lvl != null)
    o.push(
      `Gra lepiej niż ${p.lvl}% ligowców na swojej pozycji${p.mins < 700 ? ', ale to ocena wstępna, z małej liczby minut' : ''}.`,
    );
  else if (p.g == 'GK' && p.mins >= 450)
    o.push(
      'Bramkarzy nie oceniamy liczbą, bo ich oceny z danych prawie nie powtarzają się rok do roku. Decyduje obserwacja.',
    );
  else if (p.own != null)
    o.push(
      `W lidze, w której grał ostatnio (${p.league}), był lepszy niż ${Math.min(99, p.own)}% graczy na pozycji.`,
    );
  else
    o.push(
      p.mins
        ? `Tylko ${p.mins} minut w ostatnim roku, za mało na rzetelną ocenę.`
        : 'Bez minut w ostatnim roku.',
    );
  if (r && r[1] >= 65) o.push(`Najbliższa mu rola: ${r[0].toLowerCase()}.`);
  if (p.up != null)
    o.push(
      p.up >= 0.25
        ? `Szansa na przejście do silniejszej ligi w ciągu roku to ${pc(p.up)}, przy średniej ${pc(D.upb)}.`
        : p.up <= 0.08 && p.ek
          ? 'Ruch do silniejszej ligi jest mało prawdopodobny.'
          : '',
    );
  return o.filter(Boolean).join(' ');
};
const scen = (p) => {
  const s = Math.max(0, 1 - p.up - p.out);
  return `<div class="scn" role="img" aria-label="W górę ${pc(p.up)}, odejście bez awansu ${pc(p.out)}, zostaje w lidze ${pc(s)}"><i style="flex:${p.up};background:var(--good)"></i><i style="flex:${p.out};background:var(--bad)"></i><i style="flex:${s};background:var(--line)"></i></div>
    <div class="scl"><span><b>${pc(p.up)}</b><i style="background:var(--good)"></i>do silniejszej ligi</span><span><b>${pc(p.out)}</b><i style="background:var(--bad)"></i>zmiana ligi bez awansu lub wypadnięcie z gry</span><span><b>${pc(s)}</b><i style="background:var(--line)"></i>zostaje w tej lidze</span></div>`;
};
/* karta zawodnika: to, co chcesz wiedziec w pierwszej sekundzie; pokazujemy tylko to, co znamy */
const MIES = [
    'stycznia',
    'lutego',
    'marca',
    'kwietnia',
    'maja',
    'czerwca',
    'lipca',
    'sierpnia',
    'września',
    'października',
    'listopada',
    'grudnia',
  ],
  odm = (ym) => {
    const [y, m] = ym.split('-');
    return `${MIES[m - 1]} ${y}`;
  },
  mg = (m, g, gk) =>
    `${th0(m)} ${pln(m, 'mecz', 'mecze', 'meczów')}${gk || !g ? '' : `, ${th0(g)} ${pln(g, 'gol', 'gole', 'goli')}`}`;
const card = (p, m) => {
  const b = p.bio || {},
    gk = p.g == 'GK',
    C = [],
    add = (l, v, s) => v && C.push(`<div><dt>${l}</dt><dd>${v}${s ? `<span>${s}</span>` : ''}</dd></div>`),
    fl = (f, k) => `${f ? `<i class="fl">${f}</i> ` : ''}${esc(k)}`,
    d = b.ur?.split('-');
  add('Narodowość', b.kraj && fl(b.fl, b.kraj), b.kraj2 && 'także ' + fl(b.fl2, b.kraj2));
  add(
    'Urodzony',
    d && `${+d[2]} ${MIES[d[1] - 1]} ${d[0]}`,
    [b.miasto && esc(b.miasto), b.kraj_ur && fl(b.fl_ur, b.kraj_ur)].filter(Boolean).join(', '),
  );
  add('Wzrost', p.height && Math.round(p.height) + ' cm', FOOT[p.foot]);
  {
    const x = (p.posx || []).filter((a) => a[1] >= 0.12).map((a) => a[0]);
    add('Pozycja', esc(cap(x[0] || posn(p))), x.length > 1 && 'także ' + esc(x.slice(1, 3).join(', ')));
  }
  add('W klubie od', b.od && odm(b.od), b.przed && 'wcześniej ' + esc(b.przed));
  add(
    'Kontrakt do',
    p.contract && odm(p.contract.slice(0, 7)),
    m != null &&
      (m <= 0
        ? 'według danych już wygasł'
        : m <= 12
          ? `zostało ${m} mies.`
          : `zostało ${dec(m / 12, 1)} roku`),
  );
  {
    const k = b.kadra?.[0],
      y = b.mlodz?.[0];
    add(
      'Reprezentacja',
      k ? mg(k[1], k[2], gk) : y && `${y[0]}: ${mg(y[1], y[2], gk)}`,
      k
        ? b.kraj != k[0]
          ? esc(k[0])
          : y && `w ${y[0]}: ${mg(y[1], y[2], gk)}`
        : y && 'bez występu w pierwszej kadrze',
    );
  }
  add(
    'Dorobek seniorski',
    b.razem?.m > 0 && mg(b.razem.m, b.razem.g, gk),
    b.razem?.k > 0 && `w ${b.razem.k} ${b.razem.k == 1 ? 'klubie' : 'klubach'}, wszystkie rozgrywki`,
  );
  {
    const t = b.tro || [],
      n = t.reduce((a, x) => a + x[3].length, 0);
    add(
      'Trofea',
      n > 0 && String(n),
      n > 0 &&
        `ostatnie: ${esc(t[0][0])}${t[0][1] && !/Polsk|Ekstraklasa/.test(t[0][0]) ? ` (${esc(t[0][1])})` : ''}, ${esc(t[0][3].at(-1).replace(/^(\d{4})\/20(\d\d)$/, '$1/$2'))}`,
    );
  }
  add('Agencja', b.agent && esc(b.agent));
  const K = b.kar || [];
  return C.length
    ? `<section class="bio" aria-label="Karta zawodnika"><dl>${C.join('')}</dl>${K.length > 1 ? `<div class="kar" aria-label="Kariera klubowa">${K.map((k) => `<div${k.do ? '' : ' class="now"'}>${k.crest ? `<img src="${esc(k.crest)}" alt="" loading="lazy">` : '<i></i>'}<b>${esc(k.n)}</b><span>${k.do && k.od?.slice(0, 4) == k.do.slice(0, 4) ? k.do.slice(0, 4) : `${k.od?.slice(0, 4) || '?'}–${k.do ? k.do.slice(0, 4) : 'dziś'}`}${k.wyp ? ', wypożyczenie' : ''}</span><span>${k.m ? mg(k.m, k.g, gk) : 'bez meczu'}</span></div>`).join('')}</div>` : ''}</section>`
    : '';
};
const eff = (x) =>
  Math.abs(x) < 0.08
    ? 'bez wpływu'
    : (x > 0 ? 'pomaga' : 'przeszkadza') +
      (Math.abs(x) > 0.45 ? ' mocno' : Math.abs(x) < 0.2 ? ' lekko' : '');
function profile(p) {
  document.title = p.name + ' · Skaut';
  const R = RS,
    has = (k) => LS.get(k).includes(p.id),
    m = p.contract ? Math.round((new Date(p.contract) - new Date(D.generated)) / 2629e6) : null,
    sh = p.shots.filter((s) => s[4] != 'Penalty'),
    xg = sh.reduce((s, a) => s + (a[2] || 0), 0),
    gl = sh.filter((a) => a[3] == 'Goal').length,
    b = p.areas && p.mins >= 450,
    V = p.verdict,
    cs = p.cases,
    cur = p.seasons
      .filter(
        (s) => [T.sez, T.sezc].includes(s[0]) && !/^Puchar|^Liga (Mistrzów|Europy|Konferencji)$/.test(s[1]),
      )
      .at(-1),
    gk = p.g == 'GK',
    nt = NOTES[p.id] || {},
    base = p.lvl ?? p.own;
  const S = [
    ['werdykt', 'Werdykt', V],
    ['poziom', 'Gra', b],
    ['wartosc', 'Wartość', p.value],
    ['transfer', 'Transfer', p.up != null || p.move],
    ['podobni', 'Podobni', p.similar.length || cs],
    ['sezon', 'Historia', 1],
  ].filter((x) => x[2]);
  app.innerHTML = `<div class="hero" style="${col(p) || '--c:var(--field2);--k:#fff'}">${p.number ? `<span class="no" aria-hidden="true">${p.number}</span>` : ''}
    <div class="cut">${p.photo ? `<img src="${esc(p.photo)}" alt="${esc(p.name)}">` : p.crest ? `<img src="${esc(p.crest)}" alt="" class="cr">` : esc(ini(p.name))}</div>
    <div class="id">
    <h1>${esc(p.name)}</h1>
    <div class="meta"><span>${club(p)}</span>${p.loan ? `<span>wypożyczony z: ${esc(p.loan)}</span>` : ''}${p.ek ? '' : `<span>${esc(lgn(p))}</span>`}${p.bio?.kraj ? `<span>${p.bio.fl ? `<i class="fl">${p.bio.fl}</i> ` : ''}${esc(p.bio.kraj)}</span>` : ''}<span>${esc(cap(p.posx?.[0]?.[0] || posn(p)))}</span><span>${yr(p.age)}</span></div>
    <div class="acts"><button class="btn" id="w"></button><button class="btn" id="c"></button><button class="btn" id="pr">Zapisz PDF</button></div></div>
    <div class="val">${p.value == null ? '<strong>–</strong><span>brak wyceny</span>' : `<strong>${money(p.value)}</strong><span>wartość rynkowa, ${T.mies}</span>`}</div></div>
 ${card(p, m)}
 <div class="band sumy">
    <p class="brief">${brief(p)}</p>
    <div class="figs">${[
   [
     base == null ? '–' : Math.min(99, base),
     p.lvl != null
       ? `poziom w lidze, od ${p.lo} do ${p.hi}`
       : gk
         ? 'poziom: nie oceniamy'
         : 'poziom w swojej lidze',
   ],
   [FORM(p.form)[0].replace(' niż zwykle', ''), 'forma, ostatnie 8 meczów'],
   [cur ? cur[4] : '–', 'gole w sezonie'],
   [cur ? cur[5] : '–', 'asysty'],
   [th0(p.mins), p.cup ? `minuty w lidze, a w pucharach ${th0(p.cup.m + (p.cup.pp || 0))}` : 'minuty w roku'],
 ]
   .map(([v, l]) => `<div class="fig"><strong>${v}</strong><span>${l}</span></div>`)
   .join('')}</div></div>
 <div class="toc">
    <div class="lk">${S.map(([k, l]) => `<a href="#" data-j="${k}">${l}</a>`).join('')}</div>${pager(p.id)}</div>
 ${
   V
     ? `<div class="sec vd" id="werdykt">
       <section class="w4">
       <h2>Za</h2>
       <ul>${V.za.map((x) => `<li>${esc(x)}</li>`).join('') || '<li class="mut">Dane nie pokazują wyraźnego atutu.</li>'}</ul></section>
       <section class="w4">
       <h2>Ryzyka</h2>
       <ul class="rk">${V.ryzyka.map((x) => `<li>${esc(x)}</li>`).join('') || '<li class="mut">Brak wyraźnych sygnałów ostrzegawczych w danych.</li>'}</ul></section>
       <section class="w4">
       <h2>Sprawdź na meczu</h2>
       <ul class="qs">${V.pytania.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
       <p class="mut sm">Pressingu i charakteru nie ma w danych, a szybkość znamy tylko z Ekstraklasy 2025/26. To zawsze zostaje dla oka.</p></section>
 <section class="w12 np">
       <div class="note2"><label for="ns">Twoja decyzja</label><select id="ns"><option value="">Bez statusu</option>${Object.entries(
   STAT,
 )
   .map(([k, v]) => `<option value="${k}"${nt.status == k ? ' selected' : ''}>${v}</option>`)
   .join(
     '',
   )}</select><textarea id="nx" rows="2" aria-label="Notatki" placeholder="Notatki z obserwacji">${esc(nt.text || '')}</textarea><span class="mut sm" id="nm" role="status">${nt.at ? 'Zapisano ' + nt.at : ''}</span></div></section></div>`
     : ''
 }
 ${
   b
     ? `<div class="sec" id="poziom">
       <section class="w7">
       <h2>Jak gra</h2>
       <p class="mut sm">Percentyl na tej pozycji w lidze ${esc(p.ligpl ? 'Ekstraklasa' : p.league)}, dane z ostatnich 12 miesięcy. Kreska to mediana.</p>${p.lvl != null ? `<div class="lvb"><span class="big" data-n>${p.lvl}</span><span class="mut">poziom, z 80% pewnością między ${p.lo} a ${p.hi}</span></div>` : ''}${Object.entries(
         p.areas,
       )
         .map(([k, v]) => bar(k, v, `${k}: lepiej niż ${v}% ligi`, { ref: 50 }))
         .join(
           '',
         )}${gk ? '<p class="note" style="margin-top:12px">Skuteczność interwencji bramkarzy słabo powtarza się w kolejnych miesiącach. Traktuj ją jako opis, nie prognozę.</p>' : ''}${
         p.phys
           ? `<div class="figs" style="grid-template-columns:repeat(3,auto);justify-content:start;gap:16px 40px;margin:18px 0 4px">${[
               [dec(p.phys[0], 1) + ' km/h', 'najwyższa prędkość'],
               [dec(p.phys[1], 1), 'sprinty na mecz'],
               [dec(p.phys[2], 1) + ' km', 'dystans na mecz'],
             ]
               .map(([v, l]) => `<div class="fig"><strong>${v}</strong><span>${l}</span></div>`)
               .join('')}</div>
             <p class="mut sm">Oficjalne dane Ekstraklasy z sezonu 2025/26.</p>`
           : ''
       }
       <details>
       <summary>Wszystkie statystyki</summary>
       <table>
       <thead>
       <tr>
       <th>Statystyka</th>
       <th class="r">Wynik</th>
       <th class="r">Percentyl</th></tr></thead>
       <tbody>${Object.entries(
         p.st,
       )
         .map(
           ([k, [v, q]]) =>
             `<tr>
               <td>${esc(p.labels[k])}</td>
               <td class="r">${/^(pass_acc|longp|duel|aer|drib|savep)$/.test(k) ? pc(v) : dec(v) + '<span class="sub">na 90 minut</span>'}</td>
               <td class="r">${q}</td></tr>`,
         )
         .join('')}</tbody></table></details></section>
 <section class="w5">
       <h2>Jaki to typ</h2>
       <p class="mut sm">Dopasowanie do trzech ról na tej pozycji.</p>${Object.entries(
   p.roles || {},
 )
   .sort((x, y) => y[1] - x[1])
   .map(([k, v]) => bar(k, v, `${k}: lepiej niż ${v}% ligi`))
   .join('')}${
   p.why && p.ligpl
     ? `<h3 style="margin-top:26px">Skąd taki poziom</h3>
       <div class="fx">${p.why
         .filter((w) => Math.abs(w[1]) >= 0.012)
         .sort((x, y) => y[1] - x[1])
         .map(
           (w) =>
             `<span>${cap(esc(w[0]))}</span><b class="${w[1] > 0 ? 'plus' : 'minus'}">${w[1] > 0 ? 'podnosi' : 'obniża'}</b>`,
         )
         .join('')}</div>`
     : ''
 }</section>
 ${p.pitch.length ? `<section class="w5">
   <h2>Gdzie gra</h2>
   <p class="mut sm">Udział minut na pozycjach w tym sezonie, gdy zaczynał mecz. Atak w prawo.</p>
   <div class="pitch" id="pm"></div></section>` : ''}
 ${sh.length && !gk ? `<section class="w7">
   <h2>Strzały w tym sezonie</h2>
   <p class="mut sm">Wielkość koła to jakość okazji (xG), wyróżnione to gole. ${sh.length} ${pln(sh.length, 'strzał', 'strzały', 'strzałów')} bez karnych, ${dec(xg, 1)} xG, ${gl} ${pln(gl, 'gol', 'gole', 'goli')}.${sh.length >= 10 ? (gl - xg > 1.5 ? ' Strzela więcej, niż wynika z okazji, co rzadko trwa długo.' : xg - gl > 1.5 ? ' Strzela mniej, niż wynika z okazji, co może być pechem.' : '') : ''}</p>
   <div class="pitch" id="sm"></div></section>` : ''}</div>`
     : ''
 }
 ${p.value ? `<div class="sec" id="wartosc">
   <section class="w8">
   <h2>Wartość i prognoza na rok</h2>
   <p class="mut sm">${p.q ? `Najbardziej prawdopodobnie ${pc(p.q[2], 1)}. Z 80% szansą między ${pc(p.q[0], 1)} a ${pc(p.q[4], 1)}, jeśli nadal będzie grać w ligach, które śledzimy.` : 'Za mało minut na prognozę.'}</p>
   <div id="vc"></div>${p.q ? '<div class="legend"><span><i style="background:var(--ink)"></i>wartość</span><span><i style="background:var(--acc)"></i>prognoza, przedziały 50% i 80%</span></div>' : ''}</section>
   <section class="w4">
   <h3>Czy cena ma sens</h3>${p.fair ? `<div class="big">${money(p.fair)}</div>
   <p>Tyle wynika z samej gry, wieku, minut i ligi. ${p.gap >= 0.15 ? 'Rynek wycenia go <b>niżej</b>, a tacy piłkarze częściej drożeją. Pokazujemy tylko tę część różnicy, która w testach domykała się w ciągu roku.' : p.gap <= -0.2 ? 'Rynek płaci <b>więcej</b>, zwykle za wiek, markę klubu lub potencjał, którego statystyki jeszcze nie pokazują.' : 'Cena jest zbliżona.'}</p>` : '<p class="mut">Za mało minut, żeby to ocenić.</p>'}${p.fee ? `<h3 style="margin-top:20px">Spodziewana kwota transferu</h3>
   <p><b class="money">${money(p.fee[0])} – ${money(p.fee[2])}</b><br><span class="mut sm">${p.tmv ? `Z dwóch wycen: FotMob ${money(p.value)} i Transfermarkt ${money(p.tmv[0])} (${mon(p.tmv[1])}).` : 'Z wyceny FotMob, bo nie mamy świeżej wyceny Transfermarkt.'} Zakres obejmuje połowę z ${th0(p.fee_n)} znanych transferów.</span></p>` : ''}</section></div>` : ''}
 ${
   p.up != null || p.move
     ? `<div class="sec" id="transfer">${
         p.up != null
           ? `<section class="w6">
             <h2>Co dalej w ciągu roku</h2>${scen(p)}${p.ek ? `<h3 style="margin-top:22px">Kontrakt do: ${p.contract ? mon(p.contract) : 'brak danych'}</h3>${m != null ? `<p>${m <= 0 ? 'Według danych już wygasł, trzeba to sprawdzić.' : m <= 6 ? `Zostało około ${m} mies., więc może negocjować odejście za darmo.` : m <= 18 ? `Zostało około ${m} mies., co zwykle osłabia pozycję klubu w rozmowach.` : `Zostało około ${dec(m / 12, 1)} roku, klub nie musi się spieszyć.`}</p>` : ''}` : ''}</section>
             <section class="w6">${
               p.u
                 ? `<h3 style="margin-top:24px">Co wpływa na szansę awansu</h3>
                   <div class="fx">${Object.entries(
                     p.u,
                   )
                     .sort((x, y) => Math.abs(y[1]) - Math.abs(x[1]))
                     .map(([k, v]) => `<span>${k}</span><b>${eff(v)}</b>`)
                     .join('')}</div>`
                 : ''
             }</section>`
           : `<section class="w12">
             <h2>Co dalej w ciągu roku</h2>
             <p class="mut">${p.was ? `Właśnie zmienił klub (wcześniej ${esc(p.was)}). Szansa na kolejny ruch policzona ze starej ligi byłaby myląca, więc jej nie podajemy.` : `Nie podajemy szansy na ruch do silniejszej ligi, bo ${esc(p.league || 'ta liga')} jest jedną z najmocniejszych i prawie nie ma dokąd awansować.`}</p></section>`
       }
 ${p.move ? moveBox(p, R.leagues) : ''}</div>`
     : ''
 }
 ${
   S.some((x) => x[0] == 'podobni')
     ? `<div class="sec" id="podobni">${
         cs
           ? `<section class="w7">
             <h2>Co stało się z podobnymi</h2>
             <p class="mut sm">${cs.n} piłkarzy z 20 lig w podobnym wieku, na podobnym poziomie, z podobną ceną i minutami, rok później.</p>
             <div class="figs" style="grid-template-columns:repeat(3,auto);margin:10px 0 18px">${[
               [pc(cs.up), 'przeszło do silniejszej ligi'],
               [pc(cs.rise), 'zdrożało o co najmniej 25%'],
               [pc(cs.ch, 1), 'typowa zmiana wartości'],
             ]
               .map(([v, l]) => `<div class="fig"><strong>${v}</strong><span>${l}</span></div>`)
               .join(
                 '',
               )}</div>
             <div class="scroll">
             <table>
             <thead>
             <tr>
             <th>Najbliższe przypadki</th>
             <th class="r">Wtedy</th>
             <th class="r">Po roku</th>
             <th>Gdzie trafił</th></tr></thead>
             <tbody>${cs.top.map((t) => `<tr${t[11] ? ` data-id="${t[9]}"` : ''}>
                 <td>
                 <div class="who">${av({ name: t[0], photo: t[10] })}
                 <div>${t[11] ? `<a href="#/p/${t[9]}">${esc(t[0])}</a>` : `<b class="nm">${esc(t[0])}</b>`}<span class="sub">${esc(t[2])}, ${t[3]}, ${yr(t[1])}</span></div></div></td>
                 <td class="r">${money(t[4])}</td>
                 <td class="r">${money(t[5])}</td>
                 <td>${t[8] && t[7] ? `${esc(t[7])}<span class="sub">${esc(t[6] || '')}</span>` : t[6] ? '<span class="mut">został</span>' : '<span class="mut">poza naszymi ligami</span>'}</td></tr>`).join('')}</tbody></table></div></section>`
           : ''
       }${p.similar.length ? `<section class="w5">
         <h2>Podobny styl gry</h2>
         <p class="mut sm">Najbliższe profile statystyczne${T.demo ? '' : ' z 26 lig'}.</p>
         <table>
         <tbody>${p.similar.map((s) => `<tr data-id="${s.id}">
         <td>${who(s, esc(s.league || ''))}</td>
         <td class="r">${Math.floor(s.age)}</td>
         <td class="r"><span class="money">${money(s.value)}</span></td></tr>`).join('')}</tbody></table></section>` : ''}</div>`
     : ''
 }
 <div class="sec" id="sezon">${p.form8.length ? `<section class="w12">
   <h2>Mecz po meczu</h2>
   <p class="mut sm">Ocena FotMob w tym sezonie, z numerem kolejki. Szary słupek to występ bez oceny.</p>
   <div id="fo"></div></section>` : ''}${
   p.seasons.length
     ? `<section class="${p.moves.length ? 'w8' : 'w12'}">
       <h2>Sezony</h2>
       <div class="scroll">
       <table>
       <thead>
       <tr>
       <th>Sezon</th>${['Mecze', 'Minuty', 'Gole', 'Asysty', 'xG', 'xA', 'Ocena'].map((x) => `<th class="r">${x}</th>`).join('')}</tr></thead>
       <tbody>${[
         ...p.seasons,
       ]
         .reverse()
         .map(
           (s) =>
             `<tr>
               <td>${s[0]}<span class="sub">${esc(s[1])}</span></td>${[2, 3, 4, 5, 6, 7, 8].map((k) => `<td class="r">${s[k] == null ? '–' : k == 3 ? th0(s[k]) : String(s[k]).replace('.', ',')}</td>`).join('')}</tr>`,
         )
         .join('')}</tbody></table></div></section>`
     : ''
 }${
   p.moves.length
     ? `<section class="w4">
       <h2>Transfery</h2>
       <table>
       <tbody>${[...p.moves]
         .reverse()
         .map(
           (t) =>
             `<tr>
               <td>${esc(t[2] || '')}<span class="sub">z ${esc(t[1] || '')}, ${mon(t[0])}</span></td>
               <td class="r">${t[4] ? money(t[4]) : { 'free transfer': 'za darmo', 'on loan': 'wypożyczenie', undisclosed: 'nieujawniona' }[t[3]] || '–'}</td></tr>`,
         )
         .join('')}</tbody></table></section>`
     : ''
 }${
   p.bio?.tro?.length
     ? `<section class="w12">
       <h2>Trofea</h2>
       <div class="scroll">
       <table>
       <thead>
       <tr>
       <th>Rozgrywki</th>
       <th>Klub lub kadra</th>
       <th>Kiedy</th></tr></thead>
       <tbody>${p.bio.tro
         .slice(0, 14)
         .map(
           (t) =>
             `<tr>
               <td>${esc(t[0])}${t[1] ? `<span class="sub">${esc(t[1])}</span>` : ''}</td>
               <td>${esc(t[2])}</td>
               <td>${esc(t[3].join(', '))}</td></tr>`,
         )
         .join('')}</tbody></table></div></section>`
     : ''
 }${
   p.injc
     ? `<section class="w12">
       <h2>Urazy od lipca 2023</h2>${
         p.injh.length
           ? `<p class="mut sm">Historia z Transfermarkt. W ostatnim roku ${p.injc.d12 ? `${p.injc.d12} dni przerwy` : 'bez dłuższej przerwy'}.</p>
             <div class="scroll">
             <table>
             <thead>
             <tr>
             <th>Uraz</th>
             <th>Od</th>
             <th>Do</th>
             <th class="r">Dni</th>
             <th class="r">Opuszczone mecze</th></tr></thead>
             <tbody>${p.injh
               .slice(0, 12)
               .map(
                 (h) =>
                   `<tr>
                     <td>${esc(h[2][0].toUpperCase() + h[2].slice(1))}</td>
                     <td>${mon(h[0])}</td>
                     <td>${h[1] ? mon(h[1]) : '<b>trwa</b>'}</td>
                     <td class="r">${h[3]}</td>
                     <td class="r">${h[4] ?? '–'}</td></tr>`,
               )
               .join('')}</tbody></table></div>`
           : '<p class="mut">Transfermarkt nie odnotował żadnego urazu.</p>'
       }</section>`
     : ''
 }</div>`;
  if ($('#pm')) mount($('#pm'), (w) => pitchMap(p.pitch, w - 28));
  if ($('#sm')) mount($('#sm'), (w) => shotMap(p.shots, w - 28));
  if ($('#vc')) mount($('#vc'), (w) => valueChart(p, D.generated, w));
  if ($('#fo')) mount($('#fo'), (w) => formChart(p.form8, w));
  $('.toc').onclick = (e) => {
    const j = e.target.dataset.j;
    if (j) {
      e.preventDefault();
      $('#' + j).scrollIntoView({ behavior: calm() ? 'auto' : 'smooth' });
    }
  };
  $('#podobni') &&
    ($('#podobni').onclick = (e) => {
      const t = e.target.closest('tr[data-id]');
      if (t && !e.target.closest('a')) location.hash = '#/p/' + t.dataset.id;
    });
  const lab = () => {
      for (const [i, k, y, n] of [
        ['#w', 'watch', 'Obserwujesz', 'Obserwuj'],
        ['#c', 'cmp', 'W porównaniu', 'Porównaj'],
      ]) {
        const h = has(k);
        $(i).textContent = h ? y : n;
        $(i).classList.toggle('on', h);
        $(i).setAttribute('aria-pressed', h);
      }
    },
    tg = (k, max) => {
      let a = LS.get(k);
      if (a.includes(p.id)) a = a.filter((x) => x != p.id);
      else {
        if (max && a.length >= max) a.shift();
        a.push(p.id);
      }
      LS.set(k, a);
      lab();
    };
  lab();
  $('#w').onclick = () => tg('watch');
  $('#c').onclick = () => tg('cmp', 3);
  $('#pr').onclick = () => print();
  if ($('#ns')) {
    const save = async () => {
        try {
          const r = await fetch('/api/notes/' + p.id, {
            method: 'POST',
            headers: { 'content-type': 'application/json' },
            body: JSON.stringify({ status: $('#ns').value, text: $('#nx').value }),
          });
          if (!r.ok) throw 0;
          NOTES = await r.json();
          if ($('#nm')) $('#nm').textContent = 'Zapisano';
          if ($('#ns')?.value && !has('watch')) tg('watch');
        } catch {
          $('#nm').textContent = 'Nie udało się zapisać. Sprawdź, czy serwer działa.';
        }
      },
      later = wait(save, 600);
    $('#ns').onchange = save;
    $('#nx').oninput = () => {
      $('#nm').textContent = 'Zapisuję…';
      later();
    };
  }
  bindMove(p, { $, api, eff, clubs: CL, tests: R.minutes });
  $$('.pager button').forEach((b) => (b.onclick = () => step(+b.dataset.k)));
  spy();
}
const seq = () => (SEQ.length ? SEQ : (SEQ = sorted(D.players).map((p) => p.id)));
const pager = (id) => {
  const s = seq(),
    i = s.indexOf(id);
  if (i < 0 || s.length < 2) return '';
  const b = (k, t) =>
    `<button data-k="${k}"${t ? ` aria-label="${k < 0 ? 'Poprzedni' : 'Następny'} zawodnik"` : ' disabled aria-label="Koniec listy"'}>${k < 0 ? '←' : '→'}</button>`;
  for (const k of [-1, 1]) if (s[i + k]) pl(s[i + k]).catch(() => {});
  return `<div class="pager">${b(-1, s[i - 1])}<span class="num">${i + 1} z ${s.length}</span>${b(1, s[i + 1])}</div>`;
};
const step = (k) => {
  const id = +location.hash.split('/')[2],
    s = seq(),
    t = s[s.indexOf(id) + k];
  if (!t || busy) return;
  const a = $('.lk .on')?.dataset.j,
    e = a && $('#' + a);
  keep = e ? [a, e.getBoundingClientRect().top] : null;
  history.replaceState(history.state, '', '#/p/' + t);
  route(k > 0 ? 'next' : 'prev');
};
const spy = () => {
  const l = $('.lk');
  if (!l) return;
  let c = null;
  for (const s of $$('.sec[id]')) if (s.getBoundingClientRect().top < 190) c = s.id;
  $$('a', l).forEach((a) => a.classList.toggle('on', a.dataset.j == c));
  slide(l, $('.on', l));
};
/* ---------- obserwowani, porownanie, badania ---------- */
function watch(ps = []) {
  const g = [...Object.entries(STAT), ['', 'Bez statusu']]
    .map(([k, l]) => [l, ps.filter((p) => (NOTES[p.id]?.status || '') == k)])
    .filter((x) => x[1].length);
  SEQ = ps.map((p) => p.id);
  app.innerHTML = `<div class="band field">
    <h1>Twoja lista</h1>
    <p class="mut" style="margin-top:12px">${ps.length ? `${ps.length} ${many(ps.length)}, od „do obejrzenia” do decyzji` : 'Na razie pusta'}</p></div>
    <div class="list" style="padding-top:26px">${ps.length ? g.map(([l, a]) => `<h2 style="margin-top:18px">${l} <span class="mut">${a.length}</span></h2>
    <table class="tb">
    <tbody>${a.map((p) => `<tr data-id="${p.id}">
    <td>${who(p, p.ek ? '' : esc(lgn(p)))}</td>
    <td class="r h1">${yr(p.age)}</td>
    <td class="h2">${form(p.form)}</td>
    <td class="r"><span class="money">${money(p.value)}</span></td>
    <td class="h1" style="width:38%">${esc(NOTES[p.id]?.text || '') || '<span class="mut">bez notatek</span>'}</td></tr>`).join('')}</tbody></table>`).join('') : '<div class="empty"><h2>Zacznij od rynku lub ligi</h2><p>W profilu wybierz „Obserwuj” albo ustaw status, a zawodnik pojawi się tutaj z Twoimi notatkami.</p><a class="btn lnk" href="#/rynek">Przejdź do rynku</a></div>'}</div>`;
  bind($('.list'), () => {});
}
const compare = compareSetup({
  app,
  $,
  $$,
  api,
  LS,
  pl,
  av,
  yr,
  th0,
  mon,
  lgn,
  posn,
  form,
  gap,
  col,
  wait,
  now: () => D.generated,
  top: () =>
    [...D.players]
      .sort((a, b) => (b.value || 0) - (a.value || 0))
      .slice(0, 8)
      .map((p) => p.id),
});
let FX, LQ;
const loadFacts = async () => {
  [FX, LQ] = await Promise.all([FX ?? api('/api/facts'), LQ ?? api('/api/leagues'), loadBase()]);
};
const s0rows = (
  R,
  M,
  L1,
  f,
) => ` <tr>
  <td><b>Jak będzie grał?</b></td>
  <td>Korelacja z oceną w kolejnym roku: ${f(L1.r_pl['+ procesy i wiek'])} w Ekstraklasie, sama ocena ${f(L1.r_pl['sama ocena'])}</td>
  <td>Umiarkowanie. Dlatego poziom ma szeroki przedział. Obejmuje ${pc(M.przedzial.pokrycie)} późniejszych wyników, przy obiecanych 80%. Dla bramkarzy to tylko ${f(L1.po_pozycjach.GK)}, dlatego ich nie oceniamy.</td></tr>
 <tr>
  <td><b>Czy przejdzie do silniejszej ligi?</b></td>
  <td>AUC ${f(M.up['+ wartosc'].auc_pl)} w Ekstraklasie, ${f(M.up['+ wartosc'].auc)} w ${th0(M.up.n)} przypadkach</td>
  <td>Dobrze. Ruchy do ${T.demo ? 'dwóch najmocniejszych lig' : 'Premier League i LaLiga'} są już uwzględnione. Gdy model dawał średnio ${pc(M.up.kwintyle[4].p)}, awansowało ${pc(M.up.kwintyle[4].obs)}.</td></tr>
 <tr>
  <td><b>Ile będzie wart?</b></td>
  <td>Korelacja zmiany ceny: ${f(M.growth['+ gra'].pl.r)} w Ekstraklasie, bez danych o grze ${f(M.growth['wiek i trend'].pl.r)}</td>
  <td>Kierunek tak, dokładna kwota nie. Przedział 80% po kalibracji objął ${pc(M.growth.po_kalibracji.cover80)}, a w Ekstraklasie ${pc(M.growth.po_kalibracji.cover80_pl)}, więc dodatkowo go poszerzyliśmy.</td></tr>
 ${testRows(R.minutes, f, th0)}
 <tr>
  <td><b>Gdzie klub kogoś ściągnie?</b></td>
  <td>AUC ${R.needs.testy.map((t) => f(t.auc)).join(' i ')} w dwóch okresach. Ręczne wagi: ${R.needs.testy.map((t) => f(t.reczne)).join(' i ')}</td>
  <td>Słaby sygnał, ale lepszy od wag ustalonych ręcznie. Traktuj jako punkt wyjścia do rozmowy, nie diagnozę.</td></tr>`;
function research() {
  const R = RS,
    M = R.market,
    F = FX,
    f = (x, d = 2) => dec(x, d),
    t = R.minutes.do_pl,
    B = R.minutes.lepszy,
    L1 = R.level[Object.keys(R.level)[0]],
    X = { av },
    S = [
      ['ranking', 'Ranking lig'],
      ...F.sec.filter(([k]) => Object.values(F.facts).some((v) => v.sec == k)),
      ['odrzucone', 'Odrzucone'],
      ['modele', 'Nasze modele'],
    ];
  app.innerHTML = `<div class="band field fxh">
    <div>
    <h1>Co naprawdę wiemy o Ekstraklasie</h1>
    <p>${Object.keys(F.facts).length} faktów policzonych z ${th0(F.mecze)} meczów ligi i ${th0(F.wszystkie)} meczów z ${F.lig} lig. Każdy ma źródło i liczbę przypadków. Te, których dane nie potwierdziły, też pokazujemy: ${F.odrzucone.length} popularnych tez odpadło.</p></div>
    <div class="qz" id="qz"></div></div>
 <div class="toc">
    <div class="lk">${S.map(([k, l]) => `<a href="#" data-j="${k}">${l}</a>`).join('')}</div></div>
 <div class="sec fxs" id="ranking">
    <h2 class="w12 fxt">Ekstraklasa jest ${LQ.miejsce}. z ${LQ.lig.length} lig</h2>
    <p class="w12" style="margin:-34px 0 -26px;max-width:80ch">Siła łączy wyceny składów z wynikami ${th0(LQ.mecze)} meczów między ligami w europejskich pucharach. Im więcej meczów, tym więcej ważą wyniki. Gdy uczyliśmy ranking na dawnych sezonach, a sprawdzaliśmy na późniejszych, takie połączenie przewidywało mecze lepiej niż same puchary i nie gorzej niż same wyceny.</p>
    <div class="w12" id="rk"></div></div>
 ${F.sec
   .map(([k, l]) => {
     const a = Object.entries(F.facts).filter(([, v]) => v.sec == k);
     return a.length
       ? `<div class="sec fxs" id="${k}">
         <h2 class="w12 fxt">${l}</h2>${a.map(([i, v]) => factCard(i, v, X)).join('')}</div>`
       : '';
   })
   .join('')}
 <div class="sec fxs" id="odrzucone">
    <h2 class="w12 fxt">Sprawdziliśmy i odrzuciliśmy</h2>
    <p class="w12 mut" style="margin:-26px 0 -18px">Te tezy brzmią rozsądnie, ale dane ich nie potwierdzają. Dlatego nie wpływają na żaden wynik w panelu.</p>
    <div class="w12 odr">${F.odrzucone.map((o) => `<div><h3>${esc(o.t)}</h3><p>${esc(o.p)}</p><small>${esc(o.n)}</small></div>`).join('')}</div></div>
 <div class="sec fxs" id="modele">
    <h2 class="w12 fxt">Czy nasze modele działają</h2>
 <section class="w6">
    <h2>Szansa, że nowy będzie lepszy</h2>
    <p class="mut sm">Tak uzasadniamy propozycje dla klubów. Ile razy model miał rację w ${th0(B.n)} dawnych porównaniach nowego gracza z obecnym.</p>${B.progi.map((k) => bar(`zapowiedź ${pc(k.p)}`, k.obs * 100, `${k.n} porównań`, { f: pc(k.obs), ref: k.p * 100 })).join('')}
    <p class="mut sm" style="margin-top:10px">Kreska to zapowiedź modelu, słupek to rzeczywistość. W samej Ekstraklasie było ${B.n_pl} takich porównań.</p></section>
    <section class="w6">
    <h2>Cena wobec gry coś mówi</h2>
    <p class="mut sm">Zmiana wartości po roku według tego, jak cena miała się do gry.</p>${M.fair.kwintyle.map((k, i) => bar(['Najdrożsi', 'Drodzy', 'Zgodna cena', 'Tani', 'Najtańsi'][i], Math.abs(k.zmiana) * 100, `${k.n} zawodników`, { max: 45, f: pc(k.zmiana, 1), c: k.zmiana < 0 ? 'var(--bad)' : 'var(--good)' })).join('')}</section>
 <section class="w12">
    <h2>Testy</h2>
    <p class="mut">Każdy model był sprawdzany na okresie późniejszym niż dane, na których się uczył.</p>
    <div class="scroll">
    <table style="min-width:680px">
    <thead>
    <tr>
    <th>Pytanie</th>
    <th>Wynik testu</th>
    <th>Jak to czytać</th></tr></thead>
    <tbody>
 <tr>
    <td><b>Czy będzie lepszy od obecnego gracza?</b></td>
    <td>AUC ${f(B.auc)} we wszystkich ligach, ${f(B.auc_pl)} w Ekstraklasie</td>
    <td>Przyzwoicie. To pierwszy wynik panelu, który dobrze działa także dla transferów do Ekstraklasy.</td></tr>
 <tr>
    <td><b>Czy transfer do Ekstraklasy się sprawdzi?</b></td>
    <td>W najlepszej trzeciej części z ${t.n} transferów ${pc(t.trafnosc[2].obs)} graczy rozegrało połowę minut, w reszcie ${pc((t.trafnosc[0].obs + t.trafnosc[1].obs) / 2)}</td>
    <td>Słabo do średnio. Skraca listę do obejrzenia, ale nie zastępuje obserwacji.</td></tr>
 <tr>
    <td><b>Czy gracz zachowa swój styl po transferze?</b></td>
    <td>Powtarzalność po zmianie klubu: ${Object.entries(
   R.style.gracz,
 )
   .slice(0, 4)
   .map(([k, v]) => `${k} ${f(v[0], 1)}`)
   .join(
     ', ',
   )}</td>
    <td>Tak, dość wiernie. Dlatego można wybrać styl w propozycjach. Zgodność stylu z klubem nie dawała jednak więcej minut, więc domyślnie nie wpływa na kolejność.</td></tr>
 <tr>
    <td><b>Ile naprawdę kosztuje gracz?</b></td>
    <td>Typowy błąd na ${th0(R.fee.n_test)} najnowszych transferach: ${f(R.fee.blad.oba)}, a z samej wyceny FotMob ${f(R.fee.blad.sama_wycena)} (w skali logarytmicznej)</td>
    <td>Dwie wyceny razem i wiek trafiają lepiej niż jedna, ale kwoty dalej potrafią różnić się dwukrotnie.</td></tr>
 <tr>
    <td><b>Jak porównać graczy z różnych lig?</b></td>
    <td>${f(R.minutes.skala.na_gola)} punktu oceny na każdą bramkę różnicy sił lig, z ${th0(R.minutes.skala.n)} zmian ligi</td>
    <td>Wynik jest prawie taki sam dla ruchów w górę i w dół, więc skala jest uczciwa. Po samym transferze zostaje jednak tylko około połowy przewagi, dlatego przy kandydatach podajemy obie liczby.</td></tr>
 <tr>
    <td><b>Czy ranking lig działa?</b></td>
    <td>Zgodność z wynikami ${th0(LQ.test.n)} późniejszych meczów między ligami: ${f(LQ.test.razem)}, z samych pucharów ${f(LQ.test.puchary)}</td>
    <td>Dobrze jak na pojedyncze mecze, w których dużo zależy od przypadku.</td></tr>
 <tr>
    <td><b>Czy gracz jest w zasięgu Ekstraklasy?</b></td>
    <td>AUC ${f(R.reach.wszyscy.pelny)} na ${th0(R.reach.wszyscy.n)} transferach. Dla graczy wartych 0,8–2,4 mln €: ${f(R.reach.strefa.pelny)}, a sama cena tylko ${f(R.reach.strefa.cena)}</td>
    <td>Lepiej niż próg ceny. Filtr „W zasięgu” odsiewa ${pc(R.reach.wyzej_odsiane)} graczy, którzy przy podobnej cenie poszli do mocniejszych lig, kosztem co piątego z tych, którzy tu przyszli. Pensji nie znamy.</td></tr>
 ${s0rows(R, M, L1, f)}</tbody></table></div></section>
 <section>
    <h2>Skąd przychodzą piłkarze</h2>
    <p class="mut sm">Transfery definitywne do klubów Ekstraklasy od połowy ${T.od3}, tylko ligi z naszych danych.</p>${Object.entries(
   M.skad.lig,
 )
   .slice(0, 10)
   .map(([k, v]) => bar(k, v, `${v} transferów`, { max: 22 }))
   .join('')}</section>
 <section>
    <h2>Czego panel nie wie</h2>
    <p>Nie ma danych o zarobkach, pressingu ani charakterze. Szybkość i bieganie znamy tylko dla graczy, którzy byli w Ekstraklasie w sezonie 2025/26. Minut z eliminacji europejskich pucharów nie ujmujemy.</p>
    <p>Wartości rynkowe to szacunki FotMob. Kwoty transferów opierają się na ${M.kwoty.sprzedaz.n} sprzedażach i ${M.kwoty.zakup.n} zakupach z ujawnioną ceną.</p>
    <p class="mut sm">${T.demo ? 'Dane wymyślone, tworzy je demo/generuj.py.' : 'Projekt prywatny, do użytku lokalnego. Dane: FotMob, Transfermarkt (otwarty zbiór), ekstraklasa.org, 90minut.pl, 365Scores, football-data.co.uk.'} Stan: ${T.dzis}.</p></section></div>`;
  mountFacts(F, $$);
  quiz(F, $, X);
  ranking(LQ, $);
  app.onclick = (e) => {
    const j = e.target.closest('[data-j]')?.dataset.j;
    if (j) {
      e.preventDefault();
      $('#' + j)?.scrollIntoView({ behavior: calm() ? 'auto' : 'smooth' });
    }
  };
}
/* Historia: numer wpisu pozwala odroznic "wstecz" i wrocic w to samo miejsce listy */
history.scrollRestoration = 'manual';
let idx = history.state?.i ?? 0,
  pos = {},
  busy = false,
  keep = null,
  now = '',
  tok = 0;
addEventListener(
  'scroll',
  () => {
    if (!busy) pos[idx] = scrollY;
    spy();
  },
  { passive: true },
);
async function route(dir = '') {
  if (typeof dir != 'string') dir = '';
  if (!busy && now) pos[idx] = scrollY;
  const [a, b] = location.hash.slice(2).split('/'),
    my = ++tok,
    page = !a ? 'list' : a,
    was = now;
  if (stale) return location.reload();
  let i = history.state?.i;
  const back = i != null && i < idx,
    again = i != null;
  if (i == null) {
    i = now ? idx + 1 : 0;
    history.replaceState({ i }, '');
  }
  busy = true;
  let draw, err;
  try {
    if (!D) {
      D = await api('/api/players');
      Object.assign(T, D.stan);
      if (T.demo)
        $('header.top').insertAdjacentHTML(
          'afterend',
          '<p class="demo" role="note"><b>Demo.</b> Kluby, gracze i wyniki są wymyślone. Nazwy źródeł mówią, skąd dane pochodzą w pełnej wersji.</p>',
        );
    }
    NOTES ??= await api('/api/notes');
    if (page == 'p') {
      const [p] = await Promise.all([pl(b), loadBase()]);
      draw = () => profile(p);
    } else if (page == 'porownanie') {
      const ps = await Promise.all(LS.get('cmp').map(pl));
      draw = () => compare(ps);
    } else if (page == 'badania') {
      await loadFacts();
      draw = research;
    } else if (page == 'kluby') {
      if (b) {
        const c = await api('/api/club/' + b);
        draw = () => clubPage(c);
      } else draw = clubsPage;
    } else if (page == 'obserwowani') {
      const ps = (
        await Promise.all(
          [...new Set([...LS.get('watch'), ...Object.keys(NOTES).map(Number)])].map((i) =>
            pl(i).catch(() => null),
          ),
        )
      ).filter(Boolean);
      draw = () => watch(ps);
    } else if (page == 'zagranica') {
      await preAbroad(api);
      draw = abroad;
    } else {
      if (page == 'rynek') await preload(api);
      draw = page == 'rynek' ? market : list;
    }
  } catch (e) {
    console.error(e);
    draw = () => {
      app.innerHTML = `<div class="list">
        <div class="empty">
        <h2>Nie udało się wczytać danych</h2>
        <p>${esc(e.message)}. Sprawdź, czy serwer działa, i odśwież stronę.</p></div></div>`;
    };
  }
  if (my != tok) return;
  if (stale) return location.reload();
  const row = (id) => $(`tr[data-id="${id}"]`),
    hero = () => {
      share($('.hero .cut'), 'face');
      share($('.hero h1'), 'pname');
    },
    pair = (id) => {
      const r = row(id);
      share(r && $('.av', r), 'face');
      share(r && $('.who a', r), 'pname');
    };
  (was ? go : (f) => f())(
    () => {
      hideTip();
      clearCharts();
      app.onclick = null;
      document.title = 'Skaut Ekstraklasy';
      $$('nav a').forEach((n) => {
        const o =
          n.dataset.n == (page == 'p' ? (D?.players.some((x) => x.id == b) ? 'list' : 'rynek') : page);
        n.classList.toggle('on', o);
        o ? n.setAttribute('aria-current', 'page') : n.removeAttribute('aria-current');
      });
      try {
        draw();
      } catch (e) {
        console.error(e);
        app.innerHTML = `<div class="list">
          <div class="empty">
          <h2>Nie udało się pokazać tej strony</h2>
          <p>Odśwież kartę. Jeśli to nie pomoże, zgłoś błąd: ${esc(e.message)}</p></div></div>`;
      }
      cnt();
      slide($('nav'), $('nav a.on'));
      idx = i;
      now = location.hash || '#/';
      const k = keep && $('#' + keep[0]);
      scrollTo(0, k ? k.getBoundingClientRect().top + scrollY - keep[1] : again && !dir ? pos[i] || 0 : 0);
      keep = null;
      busy = false;
      spy();
      cnt();
      reveal(app);
    },
    {
      dir: dir || (back ? 'back' : ''),
      before() {
        if (page == 'p' && !dir && !/^#\/p\//.test(was)) pair(b);
        else if (
          page != 'p' &&
          row(was.split('/')[2]) == null &&
          /list|obserwowani|rynek|zagranica/.test(page) &&
          /^#\/p\//.test(was)
        )
          hero();
      },
      after() {
        if (page == 'p' && !dir && !/^#\/p\//.test(was)) hero();
        else if (page != 'p' && /^#\/p\//.test(was)) pair(was.split('/')[2]);
      },
    },
  );
}
setCard((id) => {
  const p = D.players.find((x) => x.id == id);
  return (
    p &&
    `<div class="pc">${av(p)}
      <div><b>${esc(p.name)}</b><span>${esc(p.club)}, ${yr(p.age)}</span></div></div>
      <div class="pn"><span>Poziom <b>${p.lvl}</b></span><span>Forma <b>${FORM(p.form)[0]}</b></span><span>Wartość <b>${money(p.value)}</b></span><span>Ruch w górę <b>${pc(p.up)}</b></span></div>`
  );
});
addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
  if (e.key == '/' && $('#q')) {
    e.preventDefault();
    scrollTo({ top: 0, behavior: calm() ? 'auto' : 'smooth' });
    $('#q').focus({ preventScroll: true });
  } else if ($('.pager') && (e.key == 'ArrowRight' || e.key == 'ArrowLeft')) {
    e.preventDefault();
    step(e.key == 'ArrowRight' ? 1 : -1);
  }
});
addEventListener('resize', () => {
  slide($('nav'), $('nav a.on'));
  slide($('#g'), $('#g .on'));
});
addEventListener('hashchange', () => route());
route();
