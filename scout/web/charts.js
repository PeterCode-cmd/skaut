export const esc = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
export const money = (v) =>
  v == null
    ? '–'
    : v >= 1e6
      ? (v / 1e6).toLocaleString('pl-PL', { maximumFractionDigits: 1 }) + ' mln €'
      : Math.round(v / 1e3).toLocaleString('pl-PL') + ' tys. €';
export const pc = (x, s) =>
  x == null ? '–' : (s && x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(Math.round(x * 100)) + '%';
export const dec = (x, d = 2) => (x == null ? '–' : x.toFixed(d).replace('.', ',').replace('-', '−'));
const tip = document.getElementById('tip');
let last, card;
export const setCard = (f) => {
  card = f;
};
export const hideTip = () => {
  tip.classList.remove('on');
  last = null;
};
document.addEventListener('pointermove', (e) => {
  const t = e.target.closest?.('[data-tip]');
  if (!t) {
    tip.classList.remove('on');
    last = null;
    return;
  }
  if (t !== last) {
    last = t;
    const h = t.dataset.id && card?.(+t.dataset.id);
    if (h) tip.innerHTML = h;
    else tip.textContent = t.dataset.tip;
    tip.classList.toggle('cardy', !!h);
  }
  tip.classList.add('on');
  const r = tip.getBoundingClientRect();
  tip.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, e.clientX + 14)) + 'px';
  tip.style.top =
    (e.clientY + 18 + r.height > innerHeight ? e.clientY - r.height - 12 : e.clientY + 18) + 'px';
});
let obs = [];
export const clearCharts = () => {
  obs.forEach((o) => o.disconnect());
  obs = [];
};
export const mount = (el, fn) => {
  if (!el) return;
  let w = 0;
  const draw = () => {
      const n = Math.round(el.clientWidth);
      if (n && n != w) {
        w = n;
        el.innerHTML = fn(n, el.clientHeight);
      }
    },
    o = new ResizeObserver(draw);
  o.observe(el);
  obs.push(o);
  draw();
  return () => {
    w = 0;
    draw();
  };
};
const ticks = (m, n = 4) => {
  const raw = m / n,
    p = 10 ** Math.floor(Math.log10(raw)),
    s = [1, 2, 2.5, 5, 10].find((k) => k * p >= raw) * p;
  return Array.from({ length: Math.floor(m / s) + 1 }, (_, i) => i * s);
};
/* Mapa ligi: wartosc (skala log) x poziom. Podpisy tylko tam, gdzie jest miejsce. */
export function leagueMap(all, on, W, H) {
  H = Math.max(H || 0, W < 560 ? 360 : 430);
  const L = 34,
    R = 12,
    T = 16,
    B = 34,
    ps = all.filter((p) => p.lvl != null && p.value),
    lx = ps.map((p) => Math.log10(p.value)),
    a = Math.min(...lx) - 0.05,
    b = Math.max(...lx) + 0.08,
    X = (v) => L + ((Math.log10(v) - a) / (b - a)) * (W - L - R),
    Y = (v) => T + ((100 - v) / 100) * (H - T - B),
    vis = ps.filter(on);
  let g =
    [25, 50, 75, 100]
      .map(
        (v) =>
          `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--field2)"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end">${v}</text>`,
      )
      .join('') +
    [1e5, 3e5, 1e6, 3e6, 1e7]
      .filter((v) => Math.log10(v) > a && Math.log10(v) < b && (W > 520 || (v != 3e5 && v != 3e6)))
      .map(
        (v) =>
          `<text x="${X(v)}" y="${H - 8}" text-anchor="middle">${v >= 1e6 ? v / 1e6 + ' mln €' : v / 1e3 + ' tys. €'}</text>`,
      )
      .join('');
  const seen = new Set(vis.map((p) => p.id));
  g += [...ps]
    .sort((p, q) => (p.age < 24) - (q.age < 24))
    .map(
      (p) =>
        `<circle class="${seen.has(p.id) ? '' : 'off'}" style="--d:${Math.round(((X(p.value) - L) / (W - L - R)) * 420)}ms" data-id="${p.id}" cx="${X(p.value)}" cy="${Y(p.lvl)}" r="6" fill="${p.age < 24 ? 'var(--card)' : 'var(--dot)'}" stroke="var(--field)" stroke-width="1.5" data-tip="${esc(p.name)}, ${Math.floor(p.age)}\n${esc(p.club)}\nPoziom ${p.lvl} (${p.lo}–${p.hi}), ${money(p.value)}"/>`,
    )
    .join('');
  const box = [],
    hit = (q) => box.some((k) => q[0] < k[2] && q[2] > k[0] && q[1] < k[3] && q[3] > k[1]);
  vis.forEach((p) => {
    const x = X(p.value),
      y = Y(p.lvl);
    if (vis.length < 150 || p.lvl > 70) box.push([x - 5, y - 5, x + 5, y + 5]);
  });
  g += '<g class="lab">';
  let n = 0;
  for (const p of [...vis]
    .sort(
      (p, q) =>
        q.lvl -
        34 * Math.log10(q.value / 1e5) -
        1.8 * (q.age - 24) -
        (p.lvl - 34 * Math.log10(p.value / 1e5) - 1.8 * (p.age - 24)),
    )
    .slice(0, 40)
    .concat([...vis].sort((p, q) => q.value - p.value).slice(0, 5))) {
    if (n >= (W < 560 ? 6 : 13)) break;
    const s = p.name.split(' ').slice(1).join(' ') || p.name,
      w = s.length * 7 + 4,
      x = X(p.value),
      y = Y(p.lvl);
    for (const [dx, an] of [
      [10, 'start'],
      [-10, 'end'],
    ]) {
      const l = an == 'start' ? x + dx : x + dx - w,
        q = [l, y - 8, l + w, y + 8];
      if (l < L || l + w > W || hit(q)) continue;
      box.push(q);
      g += `<text class="k" x="${x + dx}" y="${y + 4.5}" text-anchor="${an}" pointer-events="none">${esc(s)}</text>`;
      n++;
      break;
    }
  }
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Mapa ligi: poziom sportowy i wartość ${ps.length} zawodników">${g}</g></svg>`;
}
/* Filtr zmienia istniejace punkty, dzieki czemu gasna i zapalaja sie plynnie */
export function filterMap(el, all, on, W, H) {
  const t = document.createElement('div');
  t.innerHTML = leagueMap(all, on, W, H);
  const off = new Set([...t.querySelectorAll('circle.off')].map((c) => c.dataset.id));
  el.querySelectorAll('circle').forEach((c) => c.classList.toggle('off', off.has(c.dataset.id)));
  el.querySelector('.lab')?.replaceWith(t.querySelector('.lab'));
}
export function valueChart(p, now, W) {
  const H = 280,
    L = 58,
    R = W < 460 ? 62 : 86,
    T = 14,
    B = 28,
    t = (d) => new Date(d).getTime(),
    h = p.values.map(([d, v]) => [t(d), v]),
    q = p.q?.map((x) => p.value * (1 + x)),
    n = t(now),
    e = n + 365 * 864e5;
  if (!h.length && !q) return '<p class="mut">Brak historii wycen.</p>';
  const x0 = Math.min(h[0]?.[0] ?? n, n - 200 * 864e5),
    mx = Math.max(...h.map((a) => a[1]), q ? q[4] : 0, p.fair || 0) * 1.06,
    X = (v) => L + ((v - x0) / (e - x0)) * (W - L - R),
    Y = (v) => H - B - (v / mx) * (H - T - B),
    y0 = new Date(x0).getFullYear(),
    ye = new Date(e).getFullYear(),
    st = Math.max(1, Math.ceil((ye - y0) / (W < 460 ? 4 : 6)));
  let g = ticks(mx)
    .map(
      (v) =>
        `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${L - 9}" y="${Y(v) + 4}" text-anchor="end">${v >= 1e6 ? (v / 1e6).toLocaleString('pl-PL') + ' mln' : v ? v / 1e3 + ' tys.' : '0'}</text>`,
    )
    .join('');
  for (let y = y0 + 1; y <= ye; y += st)
    g += `<text x="${X(t(y + '-01-01'))}" y="${H - 6}" text-anchor="middle">${y}</text>`;
  if (q) {
    const s = (a, b, o) =>
      `<path class="fan" d="M${X(n)} ${Y(p.value)}L${X(e)} ${Y(q[b])}V${Y(q[a])}Z" fill="var(--acc)" opacity="${o}"/>`;
    g +=
      s(0, 4, 0.16) +
      s(1, 3, 0.26) +
      `<path class="fan" d="M${X(n)} ${Y(p.value)}L${X(e)} ${Y(q[2])}" stroke="var(--acc)" stroke-width="3"/>` +
      [
        [4, 'góra'],
        [2, ''],
        [0, 'dół'],
      ]
        .map(
          ([i]) =>
            `<text class="${i == 2 ? 'k' : ''}" x="${X(e) + 9}" y="${Y(q[i]) + 4}">${money(q[i]).replace(' €', '')}</text>`,
        )
        .join('');
  }
  if (h.length)
    g +=
      `<path class="ln" pathLength="1" d="M${h.map((a) => X(a[0]) + ' ' + Y(a[1])).join('L')}${p.value ? `L${X(n)} ${Y(p.value)}` : ''}" fill="none" stroke="var(--ink)" stroke-width="2.5" stroke-linejoin="round"/>` +
      h
        .map(
          (a) =>
            `<circle cx="${X(a[0])}" cy="${Y(a[1])}" r="11" fill="transparent" data-tip="${new Date(a[0]).toLocaleDateString('pl-PL')}\n${money(a[1])}"/>`,
        )
        .join('');
  if (p.fair)
    g += `<line x1="${L}" x2="${X(n)}" y1="${Y(p.fair)}" y2="${Y(p.fair)}" stroke="var(--ink2)" stroke-width="1.5" stroke-dasharray="6 4"/><text x="${L + 6}" y="${Y(p.fair) - 7}">z samej gry: ${money(p.fair)}</text>`;
  if (p.value)
    g += `<circle cx="${X(n)}" cy="${Y(p.value)}" r="6" fill="var(--ink)" stroke="var(--bg)" stroke-width="2" data-tip="Dziś\n${money(p.value)}"/>`;
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Historia wartości i prognoza na 12 miesięcy">${g}</svg>`;
}
export function formChart(f, W) {
  const H = 190,
    L = 26,
    B = 26,
    T = 20,
    n = f.length,
    bw = (W - L) / Math.max(n, 10),
    Y = (v) => H - B - ((Math.min(Math.max(v, 5), 9.5) - 5) / 4.5) * (H - T - B);
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Oceny w kolejnych meczach">${[5, 6, 7, 8, 9].map((v) => `<line x1="${L}" x2="${W}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${L - 9}" y="${Y(v) + 4}" text-anchor="end">${v}</text>`).join('')}${f
    .map((m, i) => {
      const x = L + i * bw + bw / 2,
        w = Math.min(24, bw - 3),
        y = m.rating ? Y(m.rating) : H - B - 4,
        tp = `${new Date(m.date).toLocaleDateString('pl-PL')}, ${m.home ? 'dom' : 'wyjazd'}\n${m.opp} ${m.res}\nOcena ${m.rating == null ? 'brak' : dec(m.rating, 1)}, ${m.min} min${m.g ? `\nGole: ${m.g}` : ''}${m.a ? `\nAsysty: ${m.a}` : ''}`;
      return `<path class="up" style="--d:${i * 22}ms" d="M${x - w / 2} ${H - B}V${y + 3}q0-3 3-3h${w - 6}q3 0 3 3V${H - B}Z" fill="${m.rating ? 'var(--acc)' : 'var(--line)'}"/>${m.g ? `<text class="k" x="${x}" y="${y - 6}" text-anchor="middle">${m.g} G</text>` : ''}${n * 24 < W - L ? `<text x="${x}" y="${H - 7}" text-anchor="middle">${esc(m.round)}</text>` : ''}
        <rect x="${x - bw / 2}" y="0" width="${bw}" height="${H}" fill="transparent" data-tip="${esc(tp)}"/>`;
    })
    .join('')}</svg>`;
}
export function spark(path) {
  if (!path || path.length < 2) return '';
  const W = 120,
    H = 34,
    m = Math.max(...path.map((a) => a[1])),
    a = path[0][0],
    b = path.at(-1)[0],
    X = (v) => 4 + ((v - a) / (b - a || 1)) * (W - 10),
    Y = (v) => H - 4 - (v / m) * (H - 9);
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Przebieg wartości">
    <path d="M${path.map((q) => X(q[0]) + ' ' + Y(q[1])).join('L')}" fill="none" stroke="var(--ink3)" stroke-width="2"/>
    <circle cx="${X(b)}" cy="${Y(path.at(-1)[1])}" r="4.5" fill="var(--acc)" stroke="var(--bg)" stroke-width="2"/></svg>`;
}
export const bar = (l, v, t, o = {}) =>
  `<div class="row${o.dim ? ' dim' : ''}"${t ? ` data-tip="${esc(t)}"` : ''}><span>${esc(l)}</span>
    <div class="track">${v > 0 ? `<i style="width:${Math.min((v * 100) / (o.max || 100), 100)}%${o.c ? `;background:${o.c}` : ''}"></i>` : ''}${o.ref != null ? `<u style="left:${(o.ref * 100) / (o.max || 100)}%"></u>` : ''}</div><span class="r">${o.f ?? Math.round(v)}</span></div>`;
const lines = 'fill="none" stroke="#fff" stroke-opacity=".38" stroke-width="1.5"';
/* Boisko poziomo, atak w prawo: pole = minuty na danej pozycji */
export function pitchMap(pos, W) {
  W = Math.min(W, 560);
  const H = W * 0.62,
    k = W / 105,
    t = pos.reduce((s, p) => s + p[2], 0),
    mx = Math.max(...pos.map((p) => p[2]));
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Pozycje w tym sezonie">
    <rect x="1" y="1" width="${W - 2}" height="${H - 2}" rx="2" ${lines}/>
    <path d="M${W / 2} 0V${H}M0 ${H * 0.2}H${16.5 * k}V${H * 0.8}H0M${W} ${H * 0.2}H${W - 16.5 * k}V${H * 0.8}H${W}M0 ${H * 0.36}H${5.5 * k}V${H * 0.64}H0M${W} ${H * 0.36}H${W - 5.5 * k}V${H * 0.64}H${W}" ${lines}/>
    <circle cx="${W / 2}" cy="${H / 2}" r="${9 * k}" ${lines}/>${pos
    .map(([r, c, m]) => {
      const x = W * (0.05 + (r - 1) * 0.087),
        y = H * (1 - c / 10),
        q = 8 + Math.sqrt(m / mx) * W * 0.034;
      return `<circle class="pop" cx="${x}" cy="${y}" r="${q}" fill="${m == mx ? 'var(--card)' : 'var(--dot)'}" fill-opacity="${m == mx ? 1 : 0.75}" data-tip="${m} minut na tej pozycji (${Math.round((m / t) * 100)}%)"/>${m / t >= 0.12 ? `<text class="pop" x="${x}" y="${y + 5}" text-anchor="middle" pointer-events="none" style="fill:var(--cardink)">${Math.round((m / t) * 100)}%</text>` : ''}`;
    })
    .join('')}</svg>`;
}
export function shotMap(s, W) {
  W = Math.min(W, 640);
  const k = W / 68,
    H = 42 * k,
    X = (y) => (68 - y) * k,
    Y = (x) => (105 - x) * k,
    ord = { Miss: 0, AttemptSaved: 0, Post: 1, Goal: 2 },
    pl = {
      Goal: 'gol',
      Miss: 'niecelny',
      AttemptSaved: 'obroniony lub zablokowany',
      Post: 'słupek lub poprzeczka',
    };
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Mapa ${s.length} strzałów">
    <path d="M1 ${H}V1H${W - 1}V${H}M${13.8 * k} 1V${16.5 * k}H${54.2 * k}V1M${24.8 * k} 1V${5.5 * k}H${43.2 * k}V1" ${lines}/>
    <path d="M${26.7 * k} ${16.5 * k}a${9.15 * k} ${9.15 * k} 0 0 0 ${14.6 * k} 0" ${lines}/>
    <path d="M${30.3 * k} 1.5H${37.7 * k}" stroke="#fff" stroke-width="4"/>${[
    ...s,
  ]
    .filter((a) => a[0] > 62)
    .sort((a, b) => ord[a[3]] - ord[b[3]])
    .map(
      (a, i) =>
        `<circle class="pop" style="--d:${Math.min(i * 18, 700)}ms" cx="${X(a[1])}" cy="${Y(a[0])}" r="${4 + Math.sqrt(a[2] || 0.02) * W * 0.028}" fill="${a[3] == 'Goal' ? 'var(--card)' : 'var(--dot)'}" fill-opacity="${a[3] == 'Goal' ? 1 : 0.5}" stroke="${a[3] == 'Goal' ? '#101713' : '#cfe6da'}" stroke-width="1.2" data-tip="${a[5]}. minuta: ${pl[a[3]] || a[3]}\nxG ${dec(a[2])}${a[4] == 'Penalty' ? ', rzut karny' : ''}"/>`,
    )
    .join('')}</svg>`;
}
