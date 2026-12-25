/* Wyglad: motyw, barwy klubu, akcent, wzor, naglowki, ksztalt, gestosc i ruch.
   Kazdy motyw to trzy kolory (pole, akcent, wyroznik). Reszte wyliczamy i poprawiamy tak, zeby tekst zawsze byl czytelny (kontrast co najmniej 4,5). */
const root = document.documentElement,
  $ = (s, e = document) => e.querySelector(s),
  $$ = (s, e = document) => [...e.querySelectorAll(s)];
/* ---------- kolory ---------- */
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)),
  hex = (a) =>
    '#' +
    a
      .map((v) =>
        Math.round(Math.min(255, Math.max(0, v)))
          .toString(16)
          .padStart(2, '0'),
      )
      .join('');
const lin = (v) => {
    v /= 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  },
  gam = (v) => 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055);
const lum = (h) => {
  const [r, g, b] = rgb(h).map(lin);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
export const contrast = (a, b) => {
  const x = lum(a),
    y = lum(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
};
const lch = (h) => {
  const [r, g, b] = rgb(h).map(lin),
    l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b),
    m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b),
    s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b),
    A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, Math.hypot(A, B), Math.atan2(B, A)];
};
const un = ([L, C, H]) => {
  for (let c = C; ; c *= 0.92) {
    const A = c * Math.cos(H),
      B = c * Math.sin(H),
      l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3,
      m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3,
      s = (L - 0.0894841775 * A - 1.291485548 * B) ** 3,
      z = [
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
      ];
    if (c < 0.004 || z.every((v) => v >= -0.0005 && v <= 1.0005))
      return hex(z.map((v) => gam(Math.min(1, Math.max(0, v)))));
  }
};
const setL = (h, L) => {
    const c = lch(h);
    return un([L, c[1], c[2]]);
  },
  cap = (h, a, b) => {
    const L = lch(h)[0];
    return L < a ? setL(h, a) : L > b ? setL(h, b) : h;
  },
  mix = (a, b, t) => {
    const x = rgb(a),
      y = rgb(b);
    return hex(x.map((v, i) => v + (y[i] - v) * t));
  };
/* przesuwa jasnosc, az kontrast wobec wszystkich tel wystarczy */
const fit = (h, on, min = 4.5) => {
  on = [].concat(on);
  const up = lum(on[0]) < 0.2;
  let [L, C, H] = lch(h),
    o = h;
  for (let i = 0; i < 60 && on.some((b) => contrast(o, b) < min); i++) {
    L += up ? 0.015 : -0.015;
    if (L <= 0 || L >= 1) return up ? '#ffffff' : '#000000';
    o = un([L, C, H]);
  }
  return o;
};
const inkOn = (h) => (contrast('#101713', h) >= contrast('#ffffff', h) ? '#101713' : '#ffffff'),
  far = (a, b) => {
    const d = Math.abs(lch(a)[2] - lch(b)[2]);
    return Math.min(d, 2 * Math.PI - d);
  };
/* ---------- motywy ---------- */
const BASE = {
  light: {
    '--bg': '#ffffff',
    '--soft': '#f1f4f1',
    '--line': '#dde3de',
    '--ink': '#101713',
    '--ink2': '#526058',
    '--ink3': '#66736b',
    '--acc': '#0f7f57',
    '--mid': '#8ccbb0',
    '--field': '#123829',
    '--field2': '#1b4a37',
    '--chalk': '#eef5ef',
    '--chalk2': '#b4cabd',
    '--card': '#ffd02e',
    '--s1': '#0f7f57',
    '--s2': '#f47230',
    '--s3': '#257de0',
    '--dot': '#7fb59b',
  },
  dark: {
    '--bg': '#101713',
    '--soft': '#19221d',
    '--line': '#2a352f',
    '--ink': '#edf3ee',
    '--ink2': '#a6b4ab',
    '--ink3': '#8e9d94',
    '--acc': '#1fa877',
    '--mid': '#1d5f47',
    '--field': '#0b2a1e',
    '--field2': '#154331',
    '--chalk': '#eef5ef',
    '--chalk2': '#b4cabd',
    '--card': '#ffd02e',
    '--s1': '#1fa877',
    '--s2': '#e76624',
    '--s3': '#338ced',
    '--dot': '#7fb59b',
  },
};
/* f pole, a akcent, k wyroznik, p papier, w wzor, h naglowki, r ksztalt */
export const THEMES = [
  {
    id: 'murawa',
    n: 'Murawa',
    d: 'Zieleń boiska i żółta kartka',
    f: '#123829',
    a: '#0f7f57',
    k: '#ffd02e',
    w: 'brak',
    h: 'waskie',
    r: 1,
    base: 1,
  },
  {
    id: 'jupitery',
    n: 'Jupitery',
    d: 'Wieczorny mecz pod światłami',
    f: '#16245c',
    a: '#2b5fd9',
    k: '#c9f24b',
    w: 'jupitery',
    h: 'waskie',
    r: 1,
  },
  {
    id: 'gazeta',
    n: 'Gazeta',
    d: 'Poniedziałkowy dodatek sportowy',
    f: '#23211e',
    a: '#b0281f',
    k: '#f1dfa8',
    p: '#fdfbf4',
    w: 'brak',
    h: 'gazeta',
    r: 0,
  },
  {
    id: 'retro',
    n: 'Mundial 74',
    d: 'Pomarańcz, turkus i miękkie fale',
    f: '#0c5a5c',
    a: '#c94a17',
    k: '#ffb950',
    p: '#fffaf0',
    w: 'fale',
    h: 'geo',
    r: 2,
  },
  {
    id: 'taktyka',
    n: 'Tablica trenera',
    d: 'Kreda i kratka taktyczna',
    f: '#1c4f8f',
    a: '#1767ad',
    k: '#ff8f6b',
    w: 'kratka',
    h: 'nowe',
    r: 0,
  },
  {
    id: 'cegla',
    n: 'Stara trybuna',
    d: 'Cegła, stal i rząd krzesełek',
    f: '#6b2318',
    a: '#a83a24',
    k: '#f3c14b',
    w: 'trybuny',
    h: 'plakat',
    r: 1,
  },
  {
    id: 'grafit',
    n: 'Grafit',
    d: 'Spokojny, prawie bez koloru',
    f: '#24272b',
    a: '#46505c',
    k: '#ff6b42',
    w: 'brak',
    h: 'nowe',
    r: 1,
  },
  {
    id: 'wrzos',
    n: 'Wrzos',
    d: 'Fiolet z różowym akcentem',
    f: '#42205c',
    a: '#8340b5',
    k: '#ff9fc4',
    w: 'siatka',
    h: 'waskie',
    r: 2,
  },
  {
    id: 'zima',
    n: 'Runda zimowa',
    d: 'Lód, granat i ciepła piłka',
    f: '#174a5e',
    a: '#0b7390',
    k: '#ff9a4d',
    p: '#fbfdfe',
    w: 'murawa',
    h: 'waskie',
    r: 1,
  },
];
const CLUBS = {
  Cracovia: ['#8a0d21', '#b5102a', '#f4f1ea'],
  'GKS Katowice': ['#26240f', '#8a6a00', '#f5c518'],
  'Górnik Zabrze': ['#143a7c', '#1c4a9b', '#f0525a'],
  'Jagiellonia Białystok': ['#7a1119', '#b3141f', '#f4c300'],
  'Korona Kielce': ['#8c1511', '#c9221c', '#f7c600'],
  'Lech Poznań': ['#0f3a80', '#14489e', '#ffffff'],
  'Legia Warszawa': ['#0a4429', '#0e6a3f', '#ff6a5c'],
  'Motor Lublin': ['#153a86', '#1c54a5', '#f7d117'],
  'Piast Gliwice': ['#14448a', '#1c54a5', '#ff6660'],
  'Pogoń Szczecin': ['#4d1530', '#8c1d3f', '#8fc0ef'],
  'Radomiak Radom': ['#0d5a2e', '#12713a', '#ffffff'],
  'Raków Częstochowa': ['#8e0e16', '#b5121b', '#8db8f5'],
  'Śląsk Wrocław': ['#0a5a31', '#0d7a44', '#ff7a7d'],
  'Widzew Łódź': ['#9c0b16', '#c70f1c', '#ffffff'],
  'Wieczysta Kraków': ['#26230f', '#806400', '#f0c419'],
  'Wisła Kraków': ['#9a1016', '#c4161c', '#a9c6fa'],
  'Wisła Płock': ['#114d8a', '#1763b0', '#ffffff'],
  'Zagłębie Lubin': ['#8a3c08', '#b5520d', '#8fdba5'],
};
export function tokens(t, dark) {
  if (t.base && !t.over)
    return {
      ...BASE[dark ? 'dark' : 'light'],
      '--cardink': '#101713',
      '--good': dark ? '#1fa877' : '#0f7f57',
      '--bad': dark ? '#e76624' : '#f47230',
      '--hot': '#ffd02e',
      '--hotink': '#101713',
      '--ring': dark ? '#ffd02e' : '#0f7f57',
      '--accink': dark ? '#101713' : '#ffffff',
    };
  const f0 = cap(t.f, 0.2, 0.42),
    f = dark ? setL(f0, Math.max(0.17, lch(f0)[0] * 0.8)) : f0,
    L = lch(f)[0],
    f2 = setL(f, L + 0.075),
    fh = lch(f),
    tint = un([0.6, Math.min(fh[1], 0.06), fh[2]]);
  const chalk = mix('#ffffff', f, 0.06),
    chalk2 = fit(mix('#ffffff', f, 0.3), [f2, f], 4.6),
    bg = dark ? un([0.185, Math.min(fh[1], 0.018), fh[2]]) : t.p || '#ffffff',
    soft = dark ? un([0.235, Math.min(fh[1], 0.022), fh[2]]) : mix(bg, tint, 0.09),
    line = dark ? un([0.32, Math.min(fh[1], 0.026), fh[2]]) : mix(bg, tint, 0.26);
  const ink = dark ? mix('#ffffff', tint, 0.1) : un([0.19, Math.min(fh[1], 0.02), fh[2]]),
    ink2 = fit(mix(ink, bg, 0.36), [soft, bg], 5),
    ink3 = fit(mix(ink, bg, 0.46), [soft, bg], 4.5),
    acc = fit(dark ? setL(t.a, Math.max(0.62, lch(t.a)[0])) : t.a, [soft, bg], 4.5),
    mid = mix(acc, bg, dark ? 0.55 : 0.5);
  const card = fit(t.k, f, 4.5),
    see = contrast(card, bg) >= 1.35 && contrast(card, soft) >= 1.25,
    hot = see ? card : acc,
    pool = (
      dark
        ? ['#e8702f', '#4a9bf0', '#27b0a0', '#c77ae0', '#d9a820']
        : ['#d9591a', '#257de0', '#0f8f84', '#9a45b8', '#a87a00']
    )
      .filter((c) => far(c, acc) > 0.75)
      .sort((a, b) => far(b, acc) - far(a, acc)),
    s2 = pool.find((c) => /^#(e8|d9)/.test(c)) || pool[0],
    s3 = pool
      .filter((c) => c != s2)
      .sort((a, b) => Math.min(far(b, s2), far(b, acc)) - Math.min(far(a, s2), far(a, acc)))[0];
  return {
    '--bg': bg,
    '--soft': soft,
    '--line': line,
    '--ink': ink,
    '--ink2': ink2,
    '--ink3': ink3,
    '--acc': acc,
    '--mid': mid,
    '--field': f,
    '--field2': f2,
    '--chalk': chalk,
    '--chalk2': chalk2,
    '--card': card,
    '--s1': acc,
    '--s2': s2,
    '--s3': s3,
    '--dot': mix(chalk, f, 0.42),
    '--good': fit(dark ? '#2fae7c' : '#0f7f57', [soft, bg], 4.5),
    '--bad': dark ? '#ee7a3a' : '#d9591a',
    '--cardink': inkOn(card),
    '--hot': hot,
    '--hotink': inkOn(hot),
    '--ring': contrast(card, bg) >= 3 ? card : acc,
    '--accink': inkOn(acc),
  };
}
/* ---------- wzory: rysowane kolorem kredy, sila w procentach ---------- */
const svg = (w, h, c, o, b) =>
  `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='${w}' height='${h}' viewBox='0 0 ${w} ${h}'>
    <g fill='none' stroke='${c}' stroke-opacity='${o}' stroke-width='1.5'>${b}</g></svg>`)}")`;
const al = (c, o) => `rgba(${rgb(c).join(',')},${o.toFixed(3)})`;
export const PATS = {
  brak: ['Bez wzoru', () => ['none', 'auto']],
  murawa: [
    'Pasy murawy',
    (c, o) => [`repeating-linear-gradient(90deg,${al(c, o * 0.55)} 0 88px,transparent 88px 176px)`, 'auto'],
  ],
  linie: [
    'Linie boiska',
    (c, o) => [
      svg(
        760,
        440,
        c,
        o * 1.5,
        `<path d='M380 0V440M0 60H120V380H0M0 150H46V290H0M760 60H640V380H760M760 150H714V290H760'/>
          <circle cx='380' cy='220' r='74'/>
          <path d='M120 165a70 70 0 0 1 0 110M640 165a70 70 0 0 0 0 110'/>
          <circle cx='380' cy='220' r='3' fill='${c}' fill-opacity='${o * 1.5}'/>`,
      ),
      '760px 440px',
    ],
  ],
  siatka: [
    'Siatka bramki',
    (c, o) => [
      svg(36, 62, c, o * 1.1, `<path d='M18 0V10L0 21V41L18 52V62M18 10L36 21V41L18 52'/>`),
      '36px 62px',
    ],
  ],
  kratka: [
    'Kratka taktyczna',
    (c, o) => [
      `linear-gradient(${al(c, o)} 1px,transparent 1px),linear-gradient(90deg,${al(c, o)} 1px,transparent 1px),linear-gradient(${al(c, o * 0.45)} 1px,transparent 1px),linear-gradient(90deg,${al(c, o * 0.45)} 1px,transparent 1px)`,
      '120px 120px,120px 120px,24px 24px,24px 24px',
    ],
  ],
  trybuny: [
    'Trybuny',
    (c, o) => [
      svg(
        28,
        28,
        c,
        0,
        `<path d='M4 11V6a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v5zM18 25V20a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v5z' fill='${c}' fill-opacity='${(o * 0.9).toFixed(3)}'/>`,
      ),
      '28px 28px',
    ],
  ],
  szalik: [
    'Szalik',
    (c, o, k) => [
      `repeating-linear-gradient(115deg,${al(k, o * 0.75)} 0 34px,transparent 34px 72px,${al(c, o * 0.45)} 72px 80px,transparent 80px 150px)`,
      'auto',
    ],
  ],
  fale: [
    'Fale',
    (c, o) => [
      svg(168, 96, c, o * 0.75, `<path stroke-width='13' d='M0 24q42 -34 84 0t84 0M0 72q42 -34 84 0t84 0'/>`),
      '168px 96px',
    ],
  ],
  jupitery: [
    'Jupitery',
    (c, o) => [
      `radial-gradient(ellipse 46% 130% at 8% -12%,${al(c, o * 2.6)},transparent 72%),radial-gradient(ellipse 46% 130% at 92% -12%,${al(c, o * 2.6)},transparent 72%),radial-gradient(ellipse 30% 80% at 50% -20%,${al(c, o * 1.2)},transparent 75%)`,
      'auto',
    ],
  ],
};
const HEADS = {
  waskie: ['Wąskie', '"Avenir Next Condensed","Roboto Condensed","Arial Narrow",sans-serif'],
  gazeta: ['Gazetowe', '"Skaut Gazeta",Georgia,serif'],
  geo: ['Geometryczne', '"Skaut Geo",Futura,"Century Gothic",sans-serif'],
  plakat: ['Plakatowe', '"Skaut Plakat","DIN Condensed","Arial Narrow",sans-serif'],
  nowe: ['Nowoczesne', '"Skaut Nowe","Avenir Next","Segoe UI",sans-serif'],
};
const RAD = [
    ['Ostre', '0px'],
    ['Lekkie', '6px'],
    ['Miękkie', '13px'],
  ],
  DEN = [
    ['Zwarty', '.8'],
    ['Zwykły', '1'],
    ['Luźny', '1.16'],
  ],
  ACC = ['#0f7f57', '#1767ad', '#2b5fd9', '#6a4fd0', '#a03a9c', '#c2264b', '#c94a17', '#8a6a00', '#46505c'];
/* ---------- stan ---------- */
const DEF = {
    t: 'murawa',
    club: null,
    acc: null,
    pat: null,
    po: 9,
    head: null,
    r: null,
    den: 1,
    calm: false,
    mode: null,
  },
  read = () => {
    try {
      return { ...DEF, ...JSON.parse(localStorage.look || '{}') };
    } catch {
      return { ...DEF };
    }
  };
let L = read(),
  own = (() => {
    try {
      return JSON.parse(localStorage.looks || '[]');
    } catch {
      return [];
    }
  })(),
  open = false,
  X;
const sys = () => (matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light'),
  mode = () => (L.mode == null ? localStorage.theme || sys() : L.mode == 'auto' ? sys() : L.mode);
const theme = (l = L) => {
  const b =
    l.club && CLUBS[l.club]
      ? {
          id: 'klub',
          n: l.club,
          f: CLUBS[l.club][0],
          a: CLUBS[l.club][1],
          k: CLUBS[l.club][2],
          w: 'szalik',
          h: 'waskie',
          r: 1,
        }
      : THEMES.find((t) => t.id == l.t) || THEMES[0];
  return l.acc ? { ...b, a: l.acc, over: 1 } : b;
};
const vars = (t, l, dark) => {
  const v = tokens(t, dark),
    p = PATS[l.pat || t.w] || PATS.brak,
    [i, s] = p[1](v['--chalk'], l.po / 100, v['--card']);
  return {
    ...v,
    '--pat': i,
    '--pats': s,
    '--head': HEADS[l.head || t.h][1],
    '--r': RAD[l.r ?? t.r][1],
    '--den': DEN[l.den][1],
  };
};
const css = (o) =>
  Object.entries(o)
    .map(([k, v]) => `${k}:${v}`)
    .join(';');
export function applyLook(save = true) {
  const t = theme(),
    m = mode();
  let s = $('#look');
  if (!s) {
    s = document.createElement('style');
    s.id = 'look';
    document.head.append(s);
  }
  const txt = `:root[data-theme]{${css(vars(t, L, false))}}:root[data-theme=dark]{${css(vars(t, L, true))}}`;
  s.textContent = txt;
  root.dataset.theme = m;
  root.toggleAttribute('data-calm', L.calm);
  if (save)
    try {
      localStorage.look = JSON.stringify(L);
      localStorage.lookcss = txt;
      localStorage.theme = m;
    } catch {}
}
matchMedia('(prefers-color-scheme:dark)').addEventListener('change', () => {
  if (L.mode == 'auto') applyLook();
});
/* ---------- panel ---------- */
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`),
  same = (a, b) => JSON.stringify(a) == JSON.stringify(b);
const mini = (t, l) => {
  const v = vars(
    t,
    { ...DEF, po: l?.po ?? 11, pat: l?.pat || null, head: l?.head || null, r: l?.r ?? null, den: 1 },
    mode() == 'dark',
  );
  return `<span class="lkm" style="${esc(css(v))}"><i class="a"><b>${esc('Aa')}</b><u></u></i><i class="b"><s></s><s></s><em></em></i></span>`;
};
const seg = (k, a, cur) =>
  `<div class="seg lks" data-k="${k}">${a.map(([v, l]) => `<button data-v="${v}" class="${String(cur) == String(v) ? 'on' : ''}" aria-pressed="${String(cur) == String(v)}">${l}</button>`).join('')}</div>`;
function draw() {
  const p = $('#lk'),
    t = theme(),
    b = $('.lkb', p),
    top = b?.scrollTop || 0,
    f = document.activeElement,
    key = p.contains(f) && f.dataset.f,
    cur = L.club ? null : L.t,
    m = mode(),
    v = tokens(t, m == 'dark'),
    pat = L.pat || t.w;
  p.innerHTML = `<header>
    <h2>Wygląd</h2><button class="lkx" data-f="x" aria-label="Zamknij panel wyglądu">×</button></header>
    <div class="lkb">
 ${seg(
   'mode',
   [
     ['light', 'Jasny'],
     ['dark', 'Ciemny'],
     ['auto', 'Jak w systemie'],
   ],
   L.mode ?? m,
 )}
 <h3>Motyw</h3>
    <div class="lkg">${THEMES.map((x) => `<button data-t="${x.id}" data-f="t${x.id}" class="${cur == x.id ? 'on' : ''}" aria-pressed="${cur == x.id}">${mini(x)}<strong>${x.n}</strong><small>${x.d}</small></button>`).join('')}</div>
 ${own.length ? `<h3>Twoje zestawy</h3>
   <div class="lkg">${own.map((o, i) => `<div class="lko"><button data-o="${i}" data-f="o${i}" class="${same({ ...o.l, mode: 0 }, { ...L, mode: 0 }) ? 'on' : ''}">${mini(theme(o.l), o.l)}<strong>${esc(o.n)}</strong></button><button class="lkd" data-d="${i}" aria-label="Usuń zestaw ${esc(o.n)}">×</button></div>`).join('')}</div>` : ''}
 <h3>Barwy klubu</h3>
    <div class="lkc">${X.clubs
   .filter((c) => CLUBS[c.name])
   .map((c) => {
     const q = CLUBS[c.name];
     return `<button data-c="${esc(c.name)}" data-f="c${esc(c.name)}" class="${L.club == c.name ? 'on' : ''}" aria-pressed="${L.club == c.name}" title="${esc(c.name)}" aria-label="${esc(c.name)}" style="background:linear-gradient(135deg,${q[0]} 62%,${q[2]} 62%)">${c.crest ? `<img src="${esc(c.crest)}" alt="">` : esc(c.name.slice(0, 2))}</button>`;
   })
   .join('')}</div>
 <h3>Kolor akcentu</h3>
    <div class="lka"><button data-a="" data-f="a" class="${L.acc ? '' : 'on'}">Z motywu</button>${ACC.map((a) => `<button data-a="${a}" data-f="a${a}" class="${L.acc == a ? 'on' : ''}" aria-pressed="${L.acc == a}" aria-label="Akcent ${a}" style="background:${a}"></button>`).join('')}<label class="lkp" title="Własny kolor"><input type="color" data-f="ac" value="${L.acc || v['--acc']}" aria-label="Własny kolor akcentu"></label></div>
 <h3>Wzór tła</h3>
    <div class="lkw">${Object.entries(PATS)
   .map(([k, [n, g]]) => {
     const [i, s] = g(v['--chalk'], 0.2, v['--card']);
     return `<button data-w="${k}" data-f="w${k}" class="${pat == k ? 'on' : ''}" aria-pressed="${pat == k}"><span style="${esc(`background-color:${v['--field']};background-image:${i};background-size:${k == 'linie' ? '152px 88px' : s}`)}"></span>${n}</button>`;
   })
   .join('')}</div>
 <label class="lkr${pat == 'brak' ? ' off' : ''}">Siła wzoru <input type="range" min="3" max="20" value="${L.po}" data-f="po"${pat == 'brak' ? ' disabled' : ''}></label>
 <h3>Nagłówki</h3>
    <div class="lkh">${Object.entries(HEADS)
   .map(
     ([k, [n, ff]]) =>
       `<button data-h="${k}" data-f="h${k}" class="${(L.head || t.h) == k ? 'on' : ''}" aria-pressed="${(L.head || t.h) == k}"><b style="font-family:${esc(ff)}">Święto goli 82</b><small>${n}</small></button>`,
   )
   .join('')}</div>
 <h3>Kształt</h3>${seg(
   'r',
   RAD.map((r, i) => [i, r[0]]),
   L.r ?? t.r,
 )}
    <h3>Odstępy w tabelach</h3>${seg(
   'den',
   DEN.map((r, i) => [i, r[0]]),
   L.den,
 )}
    <h3>Animacje</h3>${seg(
   'calm',
   [
     [false, 'Włączone'],
     [true, 'Wyłączone'],
   ],
   L.calm,
 )}</div>
 <footer><button class="btn" data-f="sv" id="lkv"${own.length >= 6 ? ' disabled title="Masz już 6 zestawów. Usuń jeden, żeby zapisać kolejny"' : ''}>Zapisz</button><button class="btn" data-f="rn" id="lkn">Wylosuj</button><button class="btn" data-f="rs" id="lkz">Domyślny</button></footer>`;
  $('.lkb', p).scrollTop = top;
  if (key)
    $$('[data-f]', p)
      .find((e) => e.dataset.f == key)
      ?.focus({ preventScroll: true });
}
const set = (o) => {
  Object.assign(L, o);
  applyLook();
  draw();
};
const close = () => {
  open = false;
  $('#lk').classList.remove('on');
  $('#theme').setAttribute('aria-expanded', 'false');
  setTimeout(() => {
    if (!open) $('#lk').hidden = true;
  }, 220);
  $('#theme').focus({ preventScroll: true });
};
export function setupLook(x) {
  X = x;
  const b = $('#theme'),
    p = document.createElement('aside');
  p.id = 'lk';
  p.hidden = true;
  p.setAttribute('role', 'dialog');
  p.setAttribute('aria-label', 'Wygląd');
  document.body.append(p);
  b.innerHTML = '<i></i><span>Wygląd</span>';
  b.setAttribute('aria-expanded', 'false');
  b.setAttribute('aria-controls', 'lk');
  applyLook(!!localStorage.look);
  b.onclick = async () => {
    if (open) return close();
    open = true;
    X.clubs ??= await X.load().catch(() => []);
    if (!open) return;
    draw();
    p.hidden = false;
    p.offsetWidth;
    p.classList.add('on');
    b.setAttribute('aria-expanded', 'true');
    $('.lkx', p).focus({ preventScroll: true });
  };
  p.onclick = (e) => {
    const q = e.target.closest('button');
    if (!q) return;
    const d = q.dataset,
      s = q.closest('[data-k]');
    if (q.classList.contains('lkx')) return close();
    if (s) {
      const k = s.dataset.k,
        v = d.v;
      return set({ [k]: k == 'mode' ? v : k == 'calm' ? v == 'true' : +v });
    }
    if (d.t) return set({ t: d.t, club: null, acc: null, pat: null, head: null, r: null });
    if (d.c)
      return set(L.club == d.c ? { club: null } : { club: d.c, acc: null, pat: null, head: null, r: null });
    if (d.a != null) return set({ acc: d.a || null });
    if (d.w) return set({ pat: d.w });
    if (d.h) return set({ head: d.h });
    if (d.d != null) {
      own.splice(+d.d, 1);
      localStorage.looks = JSON.stringify(own);
      return draw();
    }
    if (d.o != null) return set({ ...own[+d.o].l, mode: L.mode });
    if (q.id == 'lkz') return set({ ...DEF, mode: L.mode });
    if (q.id == 'lkn') {
      const r = (a) => a[Math.floor(Math.random() * a.length)],
        k = Object.keys(CLUBS);
      return set({
        ...DEF,
        mode: L.mode,
        den: L.den,
        calm: L.calm,
        ...(Math.random() < 0.35 ? { club: r(k) } : { t: r(THEMES).id }),
        acc: Math.random() < 0.35 ? r(ACC) : null,
        pat: r(Object.keys(PATS)),
        head: r(Object.keys(HEADS)),
        r: r([0, 1, 2]),
      });
    }
    if (q.id == 'lkv' && own.length < 6) {
      const t = theme();
      let n = t.n,
        i = 2;
      while (own.some((o) => o.n == n)) n = `${t.n} ${i++}`;
      own.push({ n, l: { ...L } });
      localStorage.looks = JSON.stringify(own);
      draw();
    }
  };
  let tm;
  p.oninput = (e) => {
    if (e.target.type == 'range') {
      L.po = +e.target.value;
      applyLook();
    } else if (e.target.type == 'color') {
      L.acc = e.target.value;
      applyLook();
      clearTimeout(tm);
      tm = setTimeout(draw, 400);
    }
  };
  document.addEventListener('keydown', (e) => {
    if (e.key == 'Escape' && open) close();
  });
  document.addEventListener('pointerdown', (e) => {
    if (open && innerWidth <= 640 && !p.contains(e.target) && !b.contains(e.target)) close();
  });
}
export const LOOK = { THEMES, CLUBS, PATS, HEADS, tokens, contrast };
