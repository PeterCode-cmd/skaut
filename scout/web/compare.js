/* Porownanie: podpowiedzi, kogo zestawic, kto w czym wygrywa, profile i ceny obok siebie */
import { esc, money, pc, dec, mount, clearCharts } from './charts.js';
import { go, reveal } from './motion.js';
import { T } from './czas.js';
const C = ['var(--s1)', 'var(--s2)', 'var(--s3)'];
export function compareSetup(x) {
  const { app, $, $$, api, LS, pl, av, yr, th0, mon, lgn, posn, form, gap, col, wait } = x;
  const show = async (ids) => {
    LS.set('cmp', ids);
    const n = await Promise.all(ids.map(pl));
    go(() => {
      clearCharts();
      app.onclick = null;
      compare(n);
      reveal(app);
    });
  };
  const last = (p) => p.name.split(' ').slice(-1)[0];
  const picker = (ps) => {
    const i = $('#pk'),
      b = $('#pl');
    if (!i) return;
    let my = 0;
    i.oninput = wait(async () => {
      const q = i.value.trim().toLowerCase(),
        t = ++my;
      if (q.length < 2) return (b.hidden = true);
      const r = await fetch('/api/find', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({
          conds: [
            {
              f: 'txt',
              q: q
                .normalize('NFD')
                .replace(/[\u0300-\u036f]/g, '')
                .replace(/ł/g, 'l')
                .replace(/ø/g, 'o')
                .replace(/đ/g, 'd'),
            },
          ],
          sort: 'value',
          limit: 8,
        }),
      }).then((r) => r.json());
      if (t != my || !$('#pl')) return;
      b.hidden = false;
      b.innerHTML =
        r.rows
          .map(
            (p) =>
              `<button data-add="${p.id}">${av(p)}<span><b>${esc(p.name)}</b><small>${esc(p.club || '')}, ${esc(lgn(p))}, ${yr(p.age)}</small></span></button>`,
          )
          .join('') || '<p class="mut">Nie ma takiego zawodnika w bazie.</p>';
    }, 160);
    b.onclick = (e) => {
      const t = e.target.closest('[data-add]');
      if (t) {
        const id = +t.dataset.add;
        if (!ps.some((p) => p.id == id)) show([...ps.map((p) => p.id), id].slice(-3));
      }
    };
  };
  const box = (n) =>
    n < 3
      ? `<div class="pk"><input type="search" id="pk" aria-label="Dodaj zawodnika do porównania" placeholder="${n ? 'Dodaj dowolnego zawodnika po nazwisku' : 'Wpisz nazwisko'}" autocomplete="off">
        <div id="pl" hidden></div></div>`
      : '';
  /* podpowiedzi: kazda ma inny powod, wiec widac po co kogo zestawic */
  const tips = async (ps) => {
    const b = $('#sg');
    if (!b) return;
    const p = ps[0];
    try {
      const r = await api(
        `/api/suggest/${p.id}?skip=${ps
          .slice(1)
          .map((q) => q.id)
          .join(',')}`,
      );
      if (!$('#sg') || $('#sg') != b) return;
      b.innerHTML = r.length
        ? `<h2>${ps.length > 1 ? 'Kto jeszcze pasuje do zestawienia' : `Z kim zestawić: ${esc(p.name)}`}</h2>
          <p class="mut sm">Dobrani według pozycji, stylu gry, poziomu i ceny. Kliknij, żeby dodać.</p>
          <div class="sgg">${r.map((s) => `<button data-add="${s.id}"><em>${esc(s.t)}</em><span class="sgw">${av(s.p)}<span><b>${esc(s.p.name)}</b><small>${esc(s.p.club || '')}, ${esc(lgn(s.p))}</small></span></span><span class="sgy">${esc(s.why)}.</span><small>${yr(s.p.age)}, ${money(s.p.value)}</small></button>`).join('')}</div>`
        : '<p class="mut">Za mało minut, żeby dobrać podobnych. Dodaj kogoś po nazwisku.</p>';
      b.onclick = (e) => {
        const t = e.target.closest('[data-add]');
        if (t) show([...ps.map((q) => q.id), +t.dataset.add].slice(0, 3));
      };
    } catch {
      b.innerHTML = '';
    }
  };
  /* kto w czym wygrywa; gdy roznica miesci sie w bledzie, mowimy to wprost */
  const verdict = (ps) => {
    const o = [],
      best = (f, d = 1) => {
        const a = ps.filter((p) => f(p) != null);
        return a.length < ps.length ? null : [...a].sort((p, q) => (f(q) - f(p)) * d);
      },
      add = (l, w, t) => o.push([l, w, t]),
      same = new Set(ps.map((p) => p.g)).size == 1;
    if (same && ps[0].g != 'GK') {
      const a = best((p) => p.mkt);
      if (a) {
        const d = a[0].mkt - a[1].mkt;
        add(
          'Lepiej gra dziś',
          d < 8 ? null : a[0],
          d < 8
            ? `Różnica (${Math.round(a[0].mkt)} i ${Math.round(a[1].mkt)}) mieści się w granicy błędu.`
            : `Poziom ${Math.round(a[0].mkt)}, a ${a
                .slice(1)
                .map((p) => last(p) + ' ' + Math.round(p.mkt))
                .join(', ')}. Miejsce na 100 wśród graczy Ekstraklasy, po uwzględnieniu siły ligi.`,
        );
      }
    }
    {
      const a = best((p) => p.gap);
      if (a && a[0].gap >= 0.15 && a[0].gap - a[1].gap >= 0.15)
        add(
          'Lepsza okazja cenowa',
          a[0],
          `Kosztuje o ${pc(1 - 1 / (1 + a[0].gap))} mniej, niż wynika z gry, wieku i ligi.`,
        );
      else if (a) add('Lepsza okazja cenowa', null, 'Żaden nie jest wyraźnie tańszy, niż wynika z jego gry.');
    }
    {
      const a = best((p) => p.q?.[2]);
      if (a) {
        const d = a[0].q[2] - a[1].q[2];
        add(
          'Szansa na wzrost ceny',
          d < 0.1 ? null : a[0],
          d < 0.1
            ? 'Prognozy na rok są prawie takie same.'
            : `Prognoza na rok: ${pc(a[0].q[2], 1)}, a ${a
                .slice(1)
                .map((p) => last(p) + ' ' + pc(p.q[2], 1))
                .join(', ')}. Przedziały są szerokie.`,
        );
      }
    }
    {
      const a = best((p) => p.last?.injd, -1);
      if (a) {
        const d = a[1].last.injd - a[0].last.injd;
        add(
          'Zdrowie',
          d < 21 ? null : a[0],
          d < 21
            ? 'W ostatnim roku podobnie długo pauzowali.'
            : `${a[0].last.injd ? Math.round(a[0].last.injd) + ' dni' : 'Bez'} przerwy przez urazy w ostatnim roku, a ${a
                .slice(1)
                .map((p) => last(p) + ' ' + Math.round(p.last.injd) + ' dni')
                .join(', ')}.`,
        );
      }
    }
    {
      const a = best((p) => p.share);
      if (a) {
        const d = a[0].share - a[1].share;
        add(
          'Regularność',
          d < 0.12 ? null : a[0],
          d < 0.12
            ? 'Grają podobną część meczów swoich drużyn.'
            : `Gra ${pc(a[0].share)} minut drużyny, a ${a
                .slice(1)
                .map((p) => last(p) + ' ' + pc(p.share))
                .join(', ')}.`,
        );
      }
    }
    {
      const f = ps.filter((p) => p.contract && p.contract <= T.kon);
      if (f.length && f.length < ps.length)
        add(
          'Łatwiej dostępny',
          f[0],
          `Kontrakt do: ${mon(f[0].contract)}, więc klub ma słabszą pozycję w rozmowach.`,
        );
    }
    if (same) {
      const k = Object.keys(ps[0].areas || {})
        .filter((a) => ps.every((p) => p.areas?.[a] != null))
        .map((a) => {
          const s = [...ps].sort((p, q) => q.areas[a] - p.areas[a]);
          return [a, s[0], s.at(-1), s[0].areas[a] - s.at(-1).areas[a]];
        })
        .sort((p, q) => q[3] - p[3])[0];
      if (k && k[3] >= 20)
        add(
          'Największa różnica w stylu',
          k[1],
          `${k[0]}: ${Math.min(99, k[1].areas[k[0]])} wobec ${Math.min(99, k[2].areas[k[0]])} (${last(k[2])}). Każdy na tle swojej ligi.`,
        );
    }
    return o;
  };
  const dots = (l, vs, ps, f = (v) => v) => {
    const a = vs.map((v, i) => [v, i]).filter((t) => t[0] != null);
    if (!a.length) return '';
    const lo = Math.min(...a.map((t) => t[0])),
      hi = Math.max(...a.map((t) => t[0]));
    return `<div class="dt"><span>${esc(l)}</span>
      <div class="dtr"><u style="left:${lo}%;width:${hi - lo}%"></u>${a.map(([v, i]) => `<i style="left:${v}%;background:${C[i]}" data-tip="${esc(ps[i].name)}\n${esc(l)}: ${Math.min(99, Math.round(v))}"></i>`).join('')}</div></div>`;
  };
  const values = (ps) => (W) => {
    const H = 270,
      L = 58,
      R = 12,
      T = 12,
      B = 26,
      S = ps.map((p) =>
        [
          ...p.values.map(([d, v]) => [+new Date(d), v]),
          ...(p.value ? [[+new Date(x.now()), p.value]] : []),
        ].filter((a) => a[1] > 0),
      ),
      al = S.flat();
    if (!al.length) return '<p class="mut">Brak historii wycen.</p>';
    const x0 = Math.max(Math.min(...al.map((a) => a[0])), +new Date('2021-01-01')),
      x1 = Math.max(...al.map((a) => a[0])),
      mx = Math.max(...al.map((a) => a[1])),
      mn = Math.min(...al.filter((a) => a[0] >= x0).map((a) => a[1])),
      log = mx / mn > 12,
      X = (v) => L + ((v - x0) / (x1 - x0 || 1)) * (W - L - R),
      Y = log
        ? (v) => H - B - ((Math.log(v) - Math.log(mn)) / (Math.log(mx) - Math.log(mn))) * (H - T - B)
        : (v) => H - B - (v / mx) * (H - T - B),
      tk = log
        ? [5e4, 1e5, 2.5e5, 5e5, 1e6, 2.5e6, 5e6, 1e7, 2.5e7, 5e7, 1e8, 2e8].filter((v) => v >= mn && v <= mx)
        : [0, 0.25, 0.5, 0.75, 1].map((k) => k * mx);
    let g = tk
      .map(
        (v) =>
          `<line x1="${L}" x2="${W - R}" y1="${Y(v || 1)}" y2="${Y(v || 1)}" stroke="var(--line)"/><text x="${L - 8}" y="${Y(v || 1) + 4}" text-anchor="end">${v >= 1e6 ? (v / 1e6).toLocaleString('pl-PL', { maximumFractionDigits: 1 }) + ' mln' : Math.round(v / 1e3) + ' tys.'}</text>`,
      )
      .join('');
    for (let y = new Date(x0).getFullYear() + 1; y <= new Date(x1).getFullYear(); y++)
      g += `<text x="${X(+new Date(y + '-01-01'))}" y="${H - 6}" text-anchor="middle">${y}</text>`;
    S.forEach((s, i) => {
      const a = s.filter((t) => t[0] >= x0);
      if (a.length)
        g +=
          `<path class="ln" pathLength="1" d="M${a.map((t) => X(t[0]) + ' ' + Y(t[1])).join('L')}" fill="none" stroke="${C[i]}" stroke-width="2.5" stroke-linejoin="round"/>` +
          a
            .map(
              (t) =>
                `<circle cx="${X(t[0])}" cy="${Y(t[1])}" r="9" fill="transparent" data-tip="${esc(ps[i].name)}, ${new Date(t[0]).toLocaleDateString('pl-PL')}\n${money(t[1])}"/>`,
            )
            .join('') +
          `<circle cx="${X(a.at(-1)[0])}" cy="${Y(a.at(-1)[1])}" r="5" fill="${C[i]}" stroke="var(--bg)" stroke-width="2"/>`;
    });
    return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Historia wartości porównywanych graczy">${g}</svg>${log ? '<p class="mut sm">Skala rośnie skokami, bo ceny różnią się wielokrotnie.</p>' : ''}`;
  };
  function compare(ps = []) {
    if (!ps.length) {
      app.innerHTML = `<div class="band field">
        <h1>Porównanie</h1>
        <p class="mut" style="margin:10px 0 16px">Wybierz jednego zawodnika, a panel podpowie, z kim go zestawić: podobnych, tańszych, młodszych, lepszych i grających w innym stylu.</p>${box(0)}</div>
        <div class="list">
        <div class="empty">
        <p id="fl"></p>
        <div class="rx" id="fw"></div></div></div>`;
      picker(ps);
      const w = LS.get('watch').slice(-8),
        ids = w.length ? w : x.top();
      Promise.all(ids.map((i) => pl(i).catch(() => null))).then((a) => {
        const e = $('#fw');
        if (!e) return;
        $('#fl').textContent = w.length
          ? 'Albo zacznij od swojej listy:'
          : 'Albo zacznij od najdroższych w lidze:';
        e.innerHTML = a
          .filter(Boolean)
          .map((p) => `<button class="btn" data-i="${p.id}">${esc(p.name)}</button>`)
          .join('');
        e.onclick = (e) => {
          const i = +e.target.dataset?.i;
          if (i) show([i]);
        };
      });
      return;
    }
    const n = ps.length,
      key = ps.map((p, i) => `<span><i style="background:${C[i]}"></i>${esc(p.name)}</span>`).join(''),
      same = new Set(ps.map((p) => p.g)).size == 1,
      one = new Set(ps.map((p) => p.lig)).size == 1,
      ar = [...new Set(ps.flatMap((p) => Object.keys(p.areas || {})))],
      rw = (l, f) => `<tr><td class="mut">${l}</td>${ps.map((p) => `<td>${f(p)}</td>`).join('')}</tr>`,
      big = (v) => `<b class="money">${v}</b>`,
      V = n > 1 ? verdict(ps) : [],
      sk = same ? Object.keys(ps[0].st || {}).filter((k) => ps.every((p) => p.st?.[k])) : [],
      PH = [
        ['Prędkość maksymalna', 0, ' km/h'],
        ['Sprinty na mecz', 1, ''],
        ['Kilometry na mecz', 2, ' km'],
      ];
    app.innerHTML = `<div class="cmp" style="grid-template-columns:repeat(${n},minmax(0,1fr))">${ps.map((p, i) => `<div class="cc" style="${col(p) || '--c:var(--field2);--k:#fff'}">${p.photo || p.crest ? `<img class="f" src="${esc(p.photo || p.crest)}" alt="">` : ''}
      <h2><a href="#/p/${p.id}" style="text-decoration:none">${esc(p.name)}</a></h2><span>${esc(p.club || '')}<br>${esc(posn(p))}</span><button data-x="${p.id}" aria-label="Usuń ${esc(p.name)}">Usuń</button></div>`).join('')}</div>${n < 3 ? `<div class="pkw">${box(n)}</div>` : ''}
      <div class="sec">
 ${n == 1 ? '<section class="w12" id="sg"><p class="mut">Szukam graczy do zestawienia…</p></section>' : ''}
 ${V.length ? `<section class="w12">
   <h2>Kto w czym wygrywa</h2>${same ? '' : '<p class="mut sm">Grają na różnych pozycjach, więc nie porównujemy poziomu ani stylu.</p>'}
   <div class="vg">${V.map(([l, w, t]) => `<div class="${w ? '' : 'tie'}"><span>${l}</span><strong>${w ? `<i style="background:${C[ps.indexOf(w)]}"></i>${esc(w.name)}` : 'Bez wyraźnej różnicy'}</strong>
   <p>${esc(t)}</p></div>`).join('')}</div></section>` : ''}
 ${
   ar.length && (same || n == 1)
     ? `<section class="${n == 1 ? 'w12' : 'w6'}">
       <h2>Profil gry</h2>
       <p class="mut sm">Miejsce na 100 wobec graczy na tej pozycji${one ? ` w lidze: ${esc(ps[0].league || '')}` : ', każdy w swojej lidze'}.</p>
       <div class="legend">${key}</div>${ar
         .map((a) =>
           dots(
             a,
             ps.map((p) => p.areas?.[a]),
             ps,
           ),
         )
         .join('')}${
         ps[0].roles && same
           ? `<h3 style="margin-top:22px">Rola na boisku</h3>${Object.keys(ps[0].roles)
               .map((r) =>
                 dots(
                   r,
                   ps.map((p) => p.roles?.[r]),
                   ps,
                 ),
               )
               .join('')}`
           : ''
       }</section>`
     : ''
 }
 ${n > 1 ? `<section class="w6"><h2>Historia wartości</h2><div class="legend">${key}</div><div id="vv"></div></section>` : ''}
 <section class="w12 scroll">
      <h2>Obok siebie</h2>
      <table style="table-layout:fixed;min-width:560px">
      <thead>
      <tr>
      <th style="width:21%"></th>${ps.map((p, i) => `<th><i class="sw" style="background:${C[i]}"></i>${esc(p.name)}</th>`).join('')}</tr></thead>
      <tbody>${rw('Liga', (p) => esc(p.league || '')) + rw('Narodowość', (p) => (p.bio?.kraj ? `${p.bio.fl ? `<i class="fl">${p.bio.fl}</i> ` : ''}${esc(p.bio.kraj)}` : '–')) + rw('Wiek', (p) => yr(p.age)) + rw('Wzrost i noga', (p) => [p.height ? Math.round(p.height) + ' cm' : '', { left: 'lewonożny', right: 'prawonożny', both: 'obunożny' }[p.foot] || ''].filter(Boolean).join(', ') || '–') + rw('Minuty w roku', (p) => th0(p.mins) + (p.cup ? `<span class="sub">i ${th0(p.cup.m + (p.cup.pp || 0))} w pucharach</span>` : '')) + rw('Poziom, wspólna skala', (p) => (p.g == 'GK' ? 'nie oceniamy' : p.mkt != null ? big(Math.round(p.mkt)) + (p.po != null ? `<span class="sub">po przejściu do nowej ligi zwykle ok. ${p.po}</span>` : '') : 'za mało minut')) + rw('Ostatnie 8 meczów', (p) => form(p.form)) + rw('Gole i asysty w 12 miesięcy', (p) => (p.last?.g12 == null ? '–' : `${Math.round(p.last.g12)} i ${Math.round(p.last.a12 || 0)}`)) + rw('Wartość', (p) => big(money(p.value))) + rw('Spodziewana kwota transferu', (p) => (p.fee ? `${money(p.fee[0])} – ${money(p.fee[2])}` : '–')) + rw('Cena wobec gry', (p) => gap(p.gap)) + rw('Prognoza na rok', (p) => (p.q ? `${big(pc(p.q[2], 1))}<span class="sub">${pc(p.q[0], 1)} do ${pc(p.q[4], 1)}</span>` : '–')) + rw('Szansa na ruch w górę', (p) => (p.up == null ? '–' : big(pc(p.up)))) + rw('Kontrakt do', (p) => mon(p.contract)) + rw('Przerwa przez urazy, 12 miesięcy', (p) => (p.last?.injd == null ? 'brak danych' : Math.round(p.last.injd) + ' dni')) + (ps.some((p) => p.phys) ? PH.map(([l, k, u]) => rw(l, (p) => (p.phys?.[k] != null ? dec(p.phys[k], 1) + u : '<span class="mut">brak danych</span>'))).join('') : '')}</tbody></table>${ps.some((p) => p.phys) ? '<p class="mut sm">Prędkość i bieganie: oficjalne dane Ekstraklasy z sezonu 2025/26.</p>' : ''}</section>
 ${
   n > 1 && sk.length
     ? `<section class="w12 scroll">
       <h2>Statystyka po statystyce</h2>
       <p class="mut sm">Na 90 minut albo skuteczność. Mniejsza liczba to miejsce na 100 w swojej lidze, wyróżniony najlepszy.</p>
       <table style="min-width:560px">
       <thead>
       <tr>
       <th>Statystyka</th>${ps.map((p, i) => `<th class="r"><i class="sw" style="background:${C[i]}"></i>${esc(last(p))}</th>`).join('')}</tr></thead>
       <tbody>${sk
         .map((k) => {
           const m = Math.max(...ps.map((p) => p.st[k][1]));
           return `<tr>
             <td>${esc(ps[0].labels[k] || k)}</td>${ps
             .map((p) => {
               const [v, q] = p.st[k];
               return `<td class="r${q == m ? ' win' : ''}">${/^(pass_acc|longp|duel|aer|drib|savep)$/.test(k) ? pc(v) : dec(v)}<span class="sub">${q}</span></td>`;
             })
             .join('')}</tr>`;
         })
         .join('')}</tbody></table></section>`
     : ''
 }
 ${n == 2 ? '<section class="w12" id="sg"></section>' : ''}</div>`;
    if ($('#vv')) mount($('#vv'), values(ps));
    picker(ps);
    tips(ps);
    app.onclick = (e) => {
      const b = e.target.closest('[data-x]');
      if (b) show(ps.map((p) => p.id).filter((i) => i != b.dataset.x));
    };
  }
  return compare;
}
