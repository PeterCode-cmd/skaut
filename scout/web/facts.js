/* Badania: fakty o lidze z data/engine/app/facts.json. Teksty i liczby liczy engine/facts.py, tutaj sa tylko wykresy i uklad. */
import { T } from './czas.js';
import { esc, money, dec, mount, bar } from './charts.js';
const PAL = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--line)'],
  num = (v) => String(v).replace('.', ','),
  grp = (v) => Number(v).toLocaleString('pl-PL');
const leg = (a) =>
  `<div class="legend">${a.map(([l, c]) => `<span><i style="background:${c}"></i>${esc(l)}</span>`).join('')}</div>`;
/* slupki sezonami, jedna lub dwie serie; ostatni sezon niepelny = kreskowany obrys */
const cols = (d) => (W) => {
  const two = !!d.b,
    H = 250,
    T = 26,
    B = 28,
    n = d.x.length,
    g = W / n,
    mx = Math.max(...d.a, ...(d.b || [0])),
    bw = Math.min(two ? g * 0.36 : g * 0.62, 46),
    Y = (v) => H - B - (v / mx) * (H - T - B),
    one = (v, x, c, t, p) =>
      `<path class="up" d="M${x} ${H - B}V${Y(v) + 3}q0-3 3-3h${bw - 6}q3 0 3 3V${H - B}Z" fill="${p ? 'transparent' : c}" ${p ? `stroke="${c}" stroke-width="1.5" stroke-dasharray="4 3"` : ''}/><text class="k" x="${x + bw / 2}" y="${Y(v) - 6}" text-anchor="middle">${v >= 1000 ? grp(Math.round(v / 100) / 10) + ' tys.' : num(two ? Math.round(v) : v)}</text>
        <rect x="${x}" y="0" width="${bw}" height="${H}" fill="transparent" data-tip="${esc(t)}"/>`;
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Wykres słupkowy według sezonów">${d.x
    .map((x, i) => {
      const p = d.part && i == n - 1,
        c = i * g + g / 2;
      return (
        (two
          ? one(d.a[i], c - bw - 1, PAL[0], `${x}: ${d.la}\n${num(d.a[i])} mln €, ${d.na[i]} transferów`, p) +
            one(d.b[i], c + 1, PAL[1], `${x}: ${d.lb}\n${num(d.b[i])} mln €, ${d.nb[i]} transferów`, p)
          : one(d.a[i], c - bw / 2, PAL[0], `${x}\n${grp(d.a[i])} widzów, ${d.n[i]} meczów`, p)) +
        `<text x="${c}" y="${H - 8}" text-anchor="middle">${W < 520 ? x.slice(2) : x}</text>`
      );
    })
    .join('')}</svg>`;
};
const lines = (d) => (W) => {
  const H = 280,
    L = 34,
    R = 8,
    T = 14,
    B = 28,
    n = d.x.length,
    X = (i) => L + (i * (W - L - R)) / (n - 1),
    lo = 20,
    hi = Math.ceil(Math.max(...d.s.flatMap((s) => s[1])) / 10) * 10,
    Y = (v) => H - B - ((v - lo) / (hi - lo)) * (H - T - B),
    st = W < 560 ? 3 : 2;
  let g = '';
  for (let v = lo; v <= hi; v += 10)
    g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v == 50 ? 'var(--ink3)' : 'var(--line)'}" ${v == 50 ? 'stroke-dasharray="5 4"' : ''}/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end">${v}</text>`;
  d.x.forEach((x, i) => {
    if ((n - 1 - i) % st == 0)
      g += `<text x="${X(i)}" y="${H - 6}" text-anchor="${i == n - 1 ? 'end' : 'middle'}">${x}</text>`;
  });
  d.s.forEach((s, k) => {
    g +=
      `<path class="ln" pathLength="1" d="M${s[1].map((v, i) => X(i) + ' ' + Y(v)).join('L')}" fill="none" stroke="${PAL[k]}" stroke-width="3" stroke-linejoin="round"/>` +
      s[1]
        .map(
          (v, i) =>
            `<circle cx="${X(i)}" cy="${Y(v)}" r="${i == n - 1 ? 5 : 3}" fill="${PAL[k]}"/>
              <circle cx="${X(i)}" cy="${Y(v)}" r="12" fill="transparent" data-tip="${esc(s[0])}, ${d.x[i]}\n${num(v)}${d.u}"/>`,
        )
        .join('');
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(d.s.map((s) => s[0]).join(' i '))} od ${d.x[0]} do ${d.x.at(-1)}">${g}</svg>`;
};
const slope = (d) => (W) => {
  const H = 300,
    L = W < 520 ? 128 : 170,
    R = 54,
    T = 34,
    B = 12,
    v = d.flatMap((r) => [r[2], r[3]]),
    a = Math.min(...v, 0) - 0.4,
    b = Math.max(...v) + 0.3,
    Y = (q) => H - B - ((q - a) / (b - a)) * (H - T - B),
    lab = d.map((r, i) => [i, Y(r[2])]).sort((p, q) => p[1] - q[1]);
  for (let i = 1; i < lab.length; i++) lab[i][1] = Math.max(lab[i][1], lab[i - 1][1] + 16);
  const ly = Object.fromEntries(lab);
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Gole ponad oczekiwania w sezonie i rok później"><text x="${L}" y="14" text-anchor="middle">sezon życia</text><text x="${W - R}" y="14" text-anchor="middle">rok później</text>
    <line x1="${L}" x2="${W - R}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--ink3)" stroke-dasharray="5 4"/><text x="${W - R + 10}" y="${Y(0) + 4}">0</text>${d.map((r, i) => `<path class="ln" pathLength="1" d="M${L} ${Y(r[2])}L${W - R} ${Y(r[3])}" stroke="${r[3] > r[2] * 0.6 ? 'var(--s1)' : 'var(--s2)'}" stroke-width="2.5" fill="none"/>
    <path d="M${L - 9} ${ly[i]}L${L - 3} ${Y(r[2])}" stroke="var(--ink3)" fill="none"/>
    <circle cx="${L}" cy="${Y(r[2])}" r="4.5" fill="var(--ink)"/>
    <circle cx="${W - R}" cy="${Y(r[3])}" r="4.5" fill="var(--ink)"/><text class="k" x="${L - 12}" y="${ly[i] + 4}" text-anchor="end">${esc(r[0])}</text>
    <rect x="${L}" y="${Math.min(Y(r[2]), Y(r[3]))}" width="${W - L - R}" height="${Math.max(6, Math.abs(Y(r[2]) - Y(r[3])))}" fill="transparent" data-tip="${esc(r[0])}, ${r[1]}\n${dec(r[2], 1)} gola ponad oczekiwania\nrok później ${dec(r[3], 1)}"/>`).join('')}</svg>`;
};
const row = (l, inner, r, t) =>
  `<div class="row"${t ? ` data-tip="${esc(t)}"` : ''}><span>${esc(l)}</span>
    <div class="track">${inner}</div><span class="r">${r}</span></div>`;
const K = {
  cols: (d) => ['m', cols(d)],
  cols2: (d) => [
    'm',
    cols(d),
    leg([
      [d.la, PAL[0]],
      [d.lb, PAL[1]],
    ]),
  ],
  lines: (d) => ['m', lines(d), leg(d.s.map((s, i) => [s[0], PAL[i]]))],
  slope: (d) => ['m', slope(d)],
  bars: (d) => {
    const m = Math.max(...d.map((r) => Math.max(r[1], r[5] || 0))),
      any = d.some((r) => r[4]);
    return d
      .map((r) =>
        row(
          r[0],
          `<i style="width:${(r[1] / m) * 100}%${any && !r[4] ? ';background:var(--mid)' : ''}"></i>${r[5] ? `<u style="left:${(r[5] / m) * 100}%"></u>` : ''}`,
          r[2],
          r[3] && `${r[0]}: ${r[2]}\n${r[3]}${r[5] ? `\npoprzedni sezon: ${grp(r[5])}` : ''}`,
        ),
      )
      .join('');
  },
  split: (d) =>
    `<div class="spl" role="img" aria-label="${esc(d.map((r) => r[0] + ' ' + r[1] + '%').join(', '))}">${d.map((r, i) => `<i style="flex:${Math.max(r[1], 1)};background:${i ? (i == d.length - 1 && i > 0 ? 'var(--line)' : PAL[i]) : PAL[0]}"></i>`).join('')}</div>
      <div class="scl">${d.map((r, i) => `<span><b>${r[1]}%</b><i style="background:${i ? (i == d.length - 1 ? 'var(--line)' : PAL[i]) : PAL[0]}"></i>${esc(r[0])}</span>`).join('')}</div>`,
  flip: (d) =>
    `<div class="legend"><span><i style="background:${PAL[0]}"></i>wygrana</span><span><i style="background:var(--line)"></i>remis</span><span><i style="background:${PAL[1]}"></i>porażka</span></div>` +
    d
      .map(
        (r) =>
          `<div class="flp"><b>${esc(r[0])}</b><small>${grp(r[4])} meczów</small>
            <div class="spl">${[
            [r[1], PAL[0], 1],
            [r[2], 'var(--line)', 0],
            [r[3], PAL[1], 1],
          ]
            .map(([v, c, k]) => `<i style="flex:${v};background:${c}">${k ? `<span>${v}%</span>` : ''}</i>`)
            .join('')}</div></div>`,
      )
      .join(''),
  two: (d) => {
    const m = Math.max(...d.map((r) => r[1]));
    return d
      .map((r, i) => row(r[0], `<i style="width:${(r[1] / m) * 100}%;background:${PAL[i]}"></i>`, num(r[1])))
      .join('');
  },
  pairs: (d) =>
    leg([
      [d.la, PAL[0]],
      [d.lb, PAL[1]],
    ]) +
    d.rows
      .map((r) => {
        const m = Math.max(...d.rows.flatMap((q) => [Math.abs(q.a), Math.abs(q.b)])),
          one = (v, c, l) =>
            `<div class="track dvt" data-tip="${esc(l)}: ${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(Math.round(v * 100))}%"><i style="${v >= 0 ? `left:50%;width:${(v / m) * 50}%` : `left:${50 + (v / m) * 50}%;width:${(-v / m) * 50}%`};background:${c}"></i><u style="left:50%"></u></div><span class="r">${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(Math.round(v * 100))}%</span>`;
        return `<div class="prs"><b>${esc(r.l)}<small>${r.n} graczy</small></b>
          <div>${one(r.a, PAL[0], d.la)}${one(r.b, PAL[1], d.lb)}</div></div>`;
      })
      .join(''),
  diverge: (d) => {
    const m = Math.max(...d.map((r) => Math.abs(r[1])));
    return d
      .map(
        (r) =>
          `<div class="row dv"><span>${esc(r[0])}</span>
            <div class="track"><i style="${r[1] >= 0 ? `left:50%;width:${(r[1] / m) * 50}%;background:var(--good)` : `left:${50 + (r[1] / m) * 50}%;width:${(-r[1] / m) * 50}%;background:var(--bad)`}"></i><u style="left:50%"></u></div><span class="r">${r[1] > 0 ? '+' : ''}${dec(r[1], 1)}</span></div>`,
      )
      .join('');
  },
  ranges: (d) => {
    const m = Math.max(...d.map((r) => r[3]));
    return d
      .map((r) =>
        row(
          r[0],
          `<i style="left:${(r[2] / m) * 100}%;width:${((r[3] - r[2]) / m) * 100}%;background:var(--mid);border-radius:4px"></i><u style="left:${(r[1] / m) * 100}%;background:var(--ink)"></u>`,
          r[1],
          `${r[0]}\nzwykle ${r[1]} dni\npołowa przypadków: ${r[2]}–${r[3]} dni\n${r[4]} urazów`,
        ),
      )
      .join('');
  },
  gap: (d) => {
    const m = 3;
    return `<div class="gapw">
      <div class="gax"><span>ostatnia</span><span>pierwsza drużyna</span></div>${d
      .map(
        (r, i) =>
          `<div class="row${r[0] == 'Ekstraklasa' ? ' me' : ''}" data-tip="${i + 1}. ${esc(r[0])}\nostatnia: ${dec(r[1])} pkt na mecz\npierwsza: ${dec(r[2])} pkt na mecz"><span>${esc(r[0])}</span>
            <div class="track"><i style="left:${(r[1] / m) * 100}%;width:${((r[2] - r[1]) / m) * 100}%;background:${r[0] == 'Ekstraklasa' ? 'var(--hot)' : 'var(--mid)'};border-radius:4px"></i></div><span class="r">${dec(r[2] - r[1], 1)}</span></div>`,
      )
      .slice(0, 12)
      .join('')}${
      d.length > 12
        ? `<details>
          <summary>Pozostałe ligi</summary>${d
            .slice(12)
            .map(
              (r) =>
                `<div class="row"><span>${esc(r[0])}</span>
                  <div class="track"><i style="left:${(r[1] / m) * 100}%;width:${((r[2] - r[1]) / m) * 100}%;background:var(--mid);border-radius:4px"></i></div><span class="r">${dec(r[2] - r[1], 1)}</span></div>`,
            )
            .join('')}</details>`
        : ''
    }</div>`;
  },
  people: (d, x) =>
    `<ol class="ppl">${d.map((r, i) => `<li>${x.av(r[4])}<span><a href="#/p/${r[0]}">${esc(r[1])}</a><small>${esc(r[4].club || '')}</small></span><b>${esc(r[3])}</b></li>`).join('')}</ol>`,
  deals: (d, x) =>
    `<div class="scroll">
      <table>
      <thead>
      <tr>
      <th>Zawodnik</th>
      <th class="r">Kupiony</th>
      <th class="r">Sprzedany</th>
      <th class="r">Różnica</th></tr></thead>
      <tbody>${d.map((r) => `<tr>
      <td>
      <div class="who">${x.av({ name: r[0], photo: r[9][0], club: r[2] })}
      <div>${r[9][1] ? `<a href="#/p/${r[1]}">${esc(r[0])}</a>` : `<b class="nm">${esc(r[0])}</b>`}<span class="sub">${esc(r[2])}, ${r[7]} mies.</span></div></div></td>
      <td class="r">${r[4] ? money(r[4]) : 'za darmo'}<span class="sub">${esc(r[3] || '')}</span></td>
      <td class="r">${money(r[6])}<span class="sub">${esc(r[5] || '')}</span></td>
      <td class="r"><b class="money plus">+${money(r[6] - r[4])}</b></td></tr>`).join('')}</tbody></table></div>`,
  xmas: (d) =>
    `<div class="xm">${d.map((r) => `<div class="${r[4] == 1 ? 'hit' : ''}"><small>${r[0]}</small><span>na święta</span><b>${esc(r[1])}</b><span>mistrz</span><b>${esc(r[3])}</b><em>${r[4] == 1 ? '✓ dowiózł' : `awans z ${r[4]}. miejsca`}</em></div>`).join('')}</div>`,
};
export function factCard(k, f, x, big) {
  const c = K[f.kind](f.d, x),
    a = Array.isArray(c);
  return `<section class="fact w${f.w}" id="f-${k}">
    <h2>${esc(f.t)}</h2>
    <p>${esc(f.p)}</p>${a ? (c[2] || '') + `<div class="fch" data-f="${k}"></div>` : c}
    <p class="src">${esc(f.src)}, liczba przypadków: ${grp(f.n)}.${f.uw ? ' ' + esc(f.uw) : ''}</p></section>`;
}
export function mountFacts(F, $$) {
  $$('.fch').forEach((e) => {
    const f = F.facts[e.dataset.f];
    mount(e, K[f.kind](f.d)[1]);
  });
}
/* Prawda czy mit: najpierw typujesz, potem widzisz dane */
export function quiz(F, $, x) {
  const Q = F.quiz,
    box = $('#qz');
  let i = 0,
    ok = 0,
    done = false;
  const show = () => {
    const q = Q[i];
    if (!q) {
      box.innerHTML = `<div class="qzn">Koniec</div>
        <p class="qq">${ok} z ${Q.length} trafionych</p>
        <p class="qa">${ok == Q.length ? 'Komplet. Niewiele osób zna tę ligę tak dobrze.' : ok >= Q.length * 0.6 ? 'Dobry wynik. Reszta odpowiedzi czeka niżej, z wykresami.' : 'Te liczby zaskakują też ludzi z branży. Wszystkie wyjaśnienia są niżej.'}</p><button class="btn" data-z="again">Jeszcze raz</button>`;
      return;
    }
    box.innerHTML = `<div class="qzn">${i + 1} z ${Q.length}</div>
      <p class="qq">${esc(q.q)}</p>
      <div class="qzb"><button class="btn" data-z="1">Prawda</button><button class="btn" data-z="0">Mit</button></div>`;
  };
  box.onclick = (e) => {
    const z = e.target.dataset?.z;
    if (z == null) return;
    if (z == 'again') {
      i = ok = 0;
      done = false;
      return show();
    }
    if (z == 'next') {
      i++;
      done = false;
      return show();
    }
    if (done) return;
    done = true;
    const q = Q[i],
      hit = (z == '1') == q.a;
    ok += hit;
    const f = F.facts[q.f];
    box.innerHTML = `<div class="qzn">${i + 1} z ${Q.length}</div>
      <p class="qq">${esc(q.q)}</p>
      <p class="qv ${hit ? 'y' : 'n'}">${hit ? 'Dobrze' : 'Nie tym razem'}. To ${q.a ? 'prawda' : 'mit'}.</p>
      <p class="qa">${esc(f.p)}</p>
      <div class="qzb"><button class="btn" data-z="next">${i + 1 < Q.length ? 'Następne' : 'Wynik'}</button><a class="btn lnk" href="#f-${q.f}" data-j="f-${q.f}">Zobacz dane</a></div>`;
    box.querySelector('[data-z=next]').focus();
  };
  show();
}

/* Ranking lig: sila (wyceny + puchary) z marginesem bledu, obok charakter gry, ktory sily nie zmienia */
export function ranking(Q, $) {
  const box = $('#rk'),
    P = Q.lig,
    mx = Math.max(...P.map((l) => Math.max(Math.abs(l.lo), Math.abs(l.hi)))),
    X = (v) => 50 + (v / mx) * 50,
    sg = (v) => (v > 0 ? '+' : '') + dec(v, 2);
  let v = 'sila',
    srt = null;
  const wal = (l) => l.lo < 0 && l.hi > 0,
    sila = () =>
      `<div class="scroll">
        <table class="tb rkt">
        <thead>
        <tr>
        <th class="r">#</th>
        <th>Liga</th>
        <th style="width:34%">Siła wobec Ekstraklasy, w golach na mecz</th>
        <th>Szansa przeciętnej drużyny z Ekstraklasy</th>
        <th class="r">Typowy gracz składu</th>
        <th class="r">Bilans Polaków</th></tr></thead>
        <tbody>${P.map((l, i) => `<tr class="${l.id == 196 ? 'me' : ''}">
        <td class="r">${i + 1}</td>
        <td><b class="nm">${esc(l.name)}</b><span class="sub">${l.id == 196 ? 'punkt odniesienia' : l.n >= 20 ? `${l.n} meczów w pucharach` : 'bez pucharów, szacunek z wycen'}</span></td>
        <td>
        <div class="rkb" data-tip="${esc(l.name)}: ${sg(l.L)} gola\nz 80% pewnością od ${sg(l.lo)} do ${sg(l.hi)}"><u></u>${l.id == 196 ? '' : `<s style="left:${X(l.lo)}%;width:${X(l.hi) - X(l.lo)}%"></s>`}<i style="left:${X(l.L)}%"></i><b>${l.id == 196 ? '0' : sg(l.L)}</b></div></td>
        <td>${l.odds ? `<div class="spl mini" data-tip="Neutralne boisko, dwie przeciętne drużyny\nwygrana ${l.odds[0]}%, remis ${l.odds[1]}%, porażka ${l.odds[2]}%"><i style="flex:${l.odds[0]};background:${PAL[0]}"></i><i style="flex:${l.odds[1]};background:var(--line)"></i><i style="flex:${l.odds[2]};background:${PAL[1]}"></i></div><span class="sub">wygrywa ${l.odds[0]}%, przegrywa ${l.odds[2]}%</span>` : '–'}</td>
        <td class="r">${money(l.mv)}</td>
        <td class="r">${l.pl ? l.pl.join('–') : '–'}</td></tr>`).join('')}</tbody></table></div>
        <p class="src">Bilans: wygrane, remisy i porażki polskich klubów z tą ligą w Europie od sezonu 2022/23, także z eliminacji. Typowy gracz składu to średnia wycena zawodników zaczynających mecze.</p>`,
    char = () => {
      const R = P.filter((l) => l.ch.some((c) => c != null)),
        rg = Q.kol.map((_, k) => {
          const a = R.map((l) => l.ch[k]).filter((c) => c != null);
          return [Math.min(...a), Math.max(...a)];
        }),
        S =
          srt == null
            ? R
            : [...R].sort((a, b) => (b.ch[Math.abs(srt) - 1] - a.ch[Math.abs(srt) - 1]) * Math.sign(srt));
      return `<div class="scroll">
        <table class="tb rkt chr">
        <thead>
        <tr>
        <th>Liga</th>${Q.kol.map((k, i) => `<th class="r"${Math.abs(srt) == i + 1 ? ` aria-sort="${srt > 0 ? 'descending' : 'ascending'}"` : ''}><button data-k="${i + 1}">${esc(k)}${srt == i + 1 ? ' ↓' : srt == -i - 1 ? ' ↑' : ''}</button></th>`).join('')}</tr></thead>
        <tbody>${S.map((l) => `<tr class="${l.id == 196 ? 'me' : ''}">
        <td><b class="nm">${esc(l.name)}</b></td>${l.ch.map((c, k) => (c == null ? '<td class="r">–</td>' : `<td class="r" style="--h:${Math.round(((k == 2 ? rg[k][1] - c : c - rg[k][0]) / (rg[k][1] - rg[k][0])) * 55)}%"><span>${num(c)}</span></td>`)).join('')}</tr>`).join('')}</tbody></table></div>
        <p class="src">Mecze od lipca ${T.y1}, FotMob. Mocniejsze tło to wyższa wartość, tylko w pressingu na odwrót: im mniej podań rywala, tym ostrzejszy pressing. Kliknij kolumnę, żeby posortować. Kilometrów i sprintów nie ma: poza Ekstraklasą znamy je tylko z Ligi Mistrzów i Premier League, z innego pomiaru.</p>`;
    };
  const draw = () => {
    const t = P.filter((l) => l.id != 196 && wal(l)),
      b = P.filter((l) => l.lo > 0).length;
    $('#rk .seg')
      .querySelectorAll('button')
      .forEach((q) => q.classList.toggle('on', q.dataset.v == v));
    $('#rkc').innerHTML = v == 'sila' ? sila() : char();
    $('#rkt').textContent =
      v == 'sila'
        ? `Na pewno mocniejszych jest ${b} lig. Z kolejnymi ${t.length} różnica mieści się w granicy błędu, więc kolejność w środku tabeli traktuj luźno.`
        : 'Tak się gra w poszczególnych ligach. Sprawdziliśmy, czy tempo, pressing, pojedynki, celność podań albo wiek pomagają przewidzieć mecze między ligami. Nie pomagają, więc nie wpływają na siłę.';
  };
  box.innerHTML =
    '<div class="seg" style="width:max-content"><button data-v="sila">Siła ligi</button><button data-v="char">Charakter gry</button></div><p id="rkt" class="mut" style="margin:14px 0 4px;max-width:80ch"></p><div id="rkc"></div>';
  box.onclick = (e) => {
    const q = e.target.closest('[data-v]'),
      k = e.target.closest('[data-k]');
    if (q) v = q.dataset.v;
    else if (k) srt = srt == +k.dataset.k ? -k.dataset.k : +k.dataset.k;
    else return;
    draw();
  };
  draw();
}
