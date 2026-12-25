/* "Za granica": kto odszedl z Ekstraklasy i co robi dzis, oraz Polacy w ligach zagranicznych */
import { esc, money, pc } from './charts.js';
import { slide, flip, calm } from './motion.js';
import { T } from './czas.js';
let X, O;
const REACH = 2.4e6,
  SOON = () => T.kon;
export const abroadSetup = (x) => {
    X = x;
  },
  preAbroad = async (api) => {
    O ??= await api('/api/abroad');
  };
const st = {
  v: 'ex',
  q: '',
  lig: '',
  g: '',
  a: '',
  pre: { ex: '', pl: '' },
  n: 50,
  s: { ex: ['value', -1], pl: ['value', -1] },
};
const G = { GK: 'Bramkarze', CB: 'Stoperzy', FB: 'Boczni', CM: 'Środek', AM: 'Ofensywni', ST: 'Napastnicy' };
const G1 = {
  GK: 'bramkarz',
  CB: 'stoper',
  FB: 'boczny obrońca',
  CM: 'środkowy pomocnik',
  AM: 'skrzydłowy / ofensywny',
  ST: 'napastnik',
};
const known = (p) => p.st == 'gra' || p.st == 'malo';
/* Polacy wracaja chetniej niz przychodza obcokrajowcy, stad nizszy prog; bez oceny (malo minut) zostaje sama cena */
const near = (p) => (p.zas != null ? p.zas >= 10 : p.value != null && p.value <= REACH);
const back = (p) =>
  near(p) &&
  (p.age ?? 99) < 32 &&
  (p.st == 'wolny' || p.st == 'malo' || (p.contract && p.contract <= SOON() && known(p)));
const PRE = {
  ex: {
    urosli: ['Urośli po odejściu', 'Wartość wyższa o co najmniej 50%', (p) => p.ch >= 0.5 && p.value >= 5e5],
    wyzej: ['Grają regularnie wyżej', 'Podstawowi w silniejszej lidze', (p) => p.st == 'gra' && p.L > 0],
    powrot: ['Możliwy powrót', 'Do 31 lat, w zasięgu ligi, mało grają albo kończy im się kontrakt', back],
    liga1: ['Wciąż w Polsce', 'Dziś w I lidze', (p) => p.lig == 197],
  },
  pl: {
    gra: ['Grają regularnie', 'Co najmniej połowa minut w ostatnich 4 miesiącach', (p) => p.st == 'gra'],
    zasieg: ['W zasięgu Ekstraklasy', 'Według ligi, poziomu, wieku i ceny', near],
    mlodzi: ['Do 21 lat', 'Młodzi w zagranicznych klubach', (p) => p.age < 22],
    get kontrakt() {
      return ['Kończą się kontrakty', `Do końca ${T.kont}`, (p) => p.contract && p.contract <= SOON()];
    },
  },
};
const COL = {
  ex: [
    ['name', 'Zawodnik'],
    ['age', 'Wiek', 1, 'h1'],
    ['left', 'Odszedł'],
    ['ekm', 'Minuty w Ekstraklasie', 1, 'h2'],
    ['share', 'Minuty dziś', 1],
    ['v0', 'Wartość przy odejściu', 1, 'h2'],
    ['value', 'Wartość dziś', 1],
    ['ch', 'Zmiana', 1, 'h1'],
  ],
  pl: [
    ['name', 'Zawodnik'],
    ['age', 'Wiek', 1],
    ['g', 'Pozycja', 0, 'h2'],
    ['share', 'Minuty dziś', 1],
    ['own', 'Poziom w lidze', 1, 'h1'],
    ['form', 'Forma', 0, 'h2'],
    ['value', 'Wartość', 1],
    ['contract', 'Kontrakt', 1, 'h1'],
    ['ekm', 'Minuty w Ekstraklasie', 1, 'h2'],
  ],
};
const play = (p) =>
  p.st == 'wolny'
    ? '<b>bez klubu</b>'
    : p.st == 'poza'
      ? `<span class="mut">brak danych</span>`
      : p.share == null || !p.share
        ? '<span class="mut">bez minut</span>'
        : `<b>${pc(p.share)}</b>`;
const mon = (d) => (d ? new Date(d).toLocaleDateString('pl-PL', { month: 'short', year: 'numeric' }) : '–');
const cell = (p, k) => {
  const v = p[k];
  if (k == 'share') return play(p);
  if (v == null) return '<span class="mut">–</span>';
  if (k == 'age') return Math.floor(v);
  if (k == 'g') return G1[v];
  if (k == 'left')
    return `${esc(p.from_ || '')}<span class="sub">${p.from_id == p.team ? 'spadł z klubem, ' : ''}${mon(v)}${p.fee ? ', ' + money(p.fee) : p.how == 'free transfer' ? ', za darmo' : p.how == 'on loan' ? ', wypożyczenie' : ''}</span>`;
  if (k == 'value' || k == 'v0') return `<span class="money">${money(v)}</span>`;
  if (k == 'ch')
    return v >= 9
      ? `<b class="money">${Math.round(v + 1)}×</b>`
      : `<b class="money"${v < 0 ? ' style="color:var(--ink2)"' : ''}>${pc(v, 1)}</b>`;
  if (k == 'form') return X.form(v);
  if (k == 'contract') return mon(v);
  if (k == 'ekm') return v ? X.th0(v) : '<span class="mut">nie grał</span>';
  if (k == 'own') return Math.min(99, v);
  return v;
};
const med = (a) => {
  a = a.filter((v) => v != null).sort((x, y) => x - y);
  return a.length ? a[a.length >> 1] : null;
};
export function abroad() {
  const { app, $, $$, who, many, setSeq } = X;
  app.innerHTML = `<div class="band field abr">
    <div>
    <h1>Za granicą</h1>
    <div class="seg" id="av" style="margin-top:16px"><button data-v="ex">Byli w Ekstraklasie</button><button data-v="pl">Polacy za granicą</button></div>
    <p class="mut" id="at"></p></div>
    <div class="pre" id="ap"></div></div>
 <div class="bar"><input type="search" id="aq" class="oq" aria-label="Szukaj zawodnika lub klubu" placeholder="Nazwisko lub klub"><select id="ag" aria-label="Pozycja"></select><select id="al" aria-label="Obecna liga"></select><label class="fld">Wiek do <input id="aa" type="number" min="15" max="45"></label><span class="count" id="an"></span></div>
    <div class="list" id="ab"></div>`;
  $('#aq').value = st.q;
  $('#aa').value = st.a;
  const re = () => {
    const v = st.v,
      L = O[v],
      [k, d] = st.s[v],
      q = X.norm(st.q),
      C = COL[v],
      pre = PRE[v][st.pre[v]]?.[2];
    $$('#av button').forEach((b) => {
      b.classList.toggle('on', b.dataset.v == v);
      b.setAttribute('aria-pressed', b.dataset.v == v);
    });
    slide($('#av'), $('#av .on'));
    const kn = L.filter(known),
      m = med(L.map((p) => p.ch));
    $('#at').textContent =
      v == 'ex'
        ? `${L.length} graczy, którzy od sezonu 2022/23 zagrali w Ekstraklasie co najmniej 270 minut i są dziś w innym klubie. ${kn.length} z nich gra w ligach, które śledzimy. Typowa zmiana wartości od odejścia: ${pc(m, 1)}, częściowo dlatego, że są starsi. Minuty dziś to udział w minutach klubu w ostatnich 4 miesiącach.`
        : `${L.length} Polaków z kadr meczowych tej jesieni lub z naszego Rynku. Nie ma tu graczy z lig, których nie śledzimy. Minuty dziś to udział w minutach klubu w ostatnich 4 miesiącach.`;
    $('#ap').innerHTML = Object.entries(PRE[v])
      .map(
        ([i, [l, t, f]]) =>
          `<button data-p="${i}" class="${st.pre[v] == i ? 'on' : ''}" aria-pressed="${st.pre[v] == i}"><strong>${l}</strong><span>${t}</span><em>${L.filter(f).length}</em></button>`,
      )
      .join('');
    $('#ag').innerHTML =
      '<option value="">Wszystkie pozycje</option>' +
      Object.entries(G)
        .map(([i, l]) => `<option value="${i}"${st.g == i ? ' selected' : ''}>${l}</option>`)
        .join('');
    const lg = new Map();
    L.forEach((p) => {
      if (p.lig) lg.set(p.lig, p.league);
    });
    if (st.lig && st.lig != '0' && !lg.has(+st.lig)) st.lig = '';
    $('#al').innerHTML =
      '<option value="">Każda liga</option>' +
      [...lg]
        .sort((a, b) => a[1].localeCompare(b[1], 'pl'))
        .map(([i, l]) => `<option value="${i}"${st.lig == i ? ' selected' : ''}>${esc(l)}</option>`)
        .join('') +
      `<option value="0"${st.lig == '0' ? ' selected' : ''}>Inne lub nieznane</option>`;
    const R = L.filter(
      (p) =>
        (!q || X.norm([p.name, p.club, p.from_].join(' ')).includes(q)) &&
        (!st.g || p.g == st.g) &&
        (!st.lig || (st.lig == '0' ? !p.lig : p.lig == st.lig)) &&
        (!st.a || (p.age != null && p.age < +st.a + 1)) &&
        (!pre || pre(p)),
    );
    R.sort((a, b) => {
      const x = a[k],
        y = b[k];
      if (x == null || y == null) return (x == null) - (y == null);
      return (typeof x == 'string' ? x.localeCompare(y, 'pl') : x - y) * d || (b.value || 0) - (a.value || 0);
    });
    setSeq(R.filter((p) => p.panel).map((p) => p.id));
    $('#an').innerHTML = `${R.length} <small>${many(R.length)}</small>`;
    const name = (p) =>
      p.panel
        ? who(p, esc(p.league || 'poza naszymi ligami'))
        : `<div class="who">${X.av(p)}
          <div><b class="nm">${esc(p.name)}</b><span class="sub">${p.crest ? `<img class="crest" src="${esc(p.crest)}" alt="" loading="lazy">` : ''}${esc(p.club || 'klub nieznany')}${p.league ? `<span class="h3">, ${esc(p.league)}</span>` : ''}</span></div></div>`;
    flip(
      $('#ab'),
      () =>
        ($('#ab').innerHTML = R.length
          ? `<table class="tb abt">
            <thead>
            <tr>${C.map(([c, l, r, h]) => `<th class="${r ? 'r ' : ''}${h || ''}"${k == c ? ` aria-sort="${d < 0 ? 'descending' : 'ascending'}"` : ''}><button data-s="${c}">${l}${k == c ? (d < 0 ? ' ↓' : ' ↑') : ''}</button></th>`).join('')}</tr></thead>
            <tbody>${R.slice(
              0,
              st.n,
            )
              .map(
                (p) =>
                  `<tr data-id="${p.id}"${p.panel ? '' : ' class="np0"'}>
                    <td>${name(p)}</td>${C.slice(1)
                    .map(([c, , r, h]) => `<td class="${r ? 'r ' : ''}${h || ''}">${cell(p, c)}</td>`)
                    .join('')}</tr>`,
              )
              .join(
                '',
              )}</tbody></table>${R.length > st.n ? `<button class="btn more" id="ao">Pokaż kolejnych ${Math.min(50, R.length - st.n)}</button>` : ''}`
          : '<div class="empty"><h2>Nikt nie pasuje</h2><p>Usuń jeden z filtrów albo wybierz inną listę.</p></div>'),
    );
  };
  const set = (k, v) => {
    st[k] = v;
    st.n = 50;
    re();
  };
  $('#av').onclick = (e) => {
    const v = e.target.dataset.v;
    if (v) set('v', v);
  };
  $('#ap').onclick = (e) => {
    const b = e.target.closest('[data-p]');
    if (b) {
      st.pre[st.v] = st.pre[st.v] == b.dataset.p ? '' : b.dataset.p;
      st.n = 50;
      re();
    }
  };
  $('#aq').oninput = (e) => set('q', e.target.value);
  $('#aa').oninput = (e) => set('a', e.target.value);
  $('#ag').onchange = (e) => set('g', e.target.value);
  $('#al').onchange = (e) => set('lig', e.target.value);
  $('#ab').onclick = (e) => {
    if (e.target.closest('a')) return;
    const s = e.target.closest('[data-s]');
    if (s) {
      const k = s.dataset.s,
        c = st.s[st.v];
      st.s[st.v] = [k, c[0] == k ? -c[1] : /^(name|age|contract|g)$/.test(k) ? 1 : -1];
      return re();
    }
    if (e.target.id == 'ao') {
      st.n += 50;
      return re();
    }
    const r = e.target.closest('tr[data-id]');
    if (r && !r.classList.contains('np0')) location.hash = '#/p/' + r.dataset.id;
  };
  re();
}
