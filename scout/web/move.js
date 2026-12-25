/* "Gdyby zmienil klub": trzy odpowiedzi dla ligi (poziom, cena, losy podobnych) i minuty dopiero dla konkretnego klubu */
import { esc, money, pc, bar, dec } from './charts.js';
import { calm } from './motion.js';
const fig = (v, l) => `<div class="big">${v}</div><p>${l}</p>`,
  note = (t) => `<p class="mut sm">${t}</p>`,
  none = (t) => `<p class="mut">${t}</p>`;
const range = (x) =>
  `<div class="lv lvw">
    <div class="rng"><u style="left:${x.lo}%;right:${100 - x.hi}%"></u><i style="left:${x.p}%"></i></div></div>`;
/* p: gracz, leagues: lista lig z silnika */
export const moveBox = (
  p,
  leagues,
) => `<section class="w12">
  <div class="mvh">
  <h2>Gdyby zmienił klub</h2><label class="fld">Liga <select id="ml">${leagues
  .filter((l) => l.id != 136 && l.id != 197)
  .map((l) => `<option value="${l.id}"${l.id == p.dst ? ' selected' : ''}>${esc(l.name)}</option>`)
  .join('')}</select></label></div>
  <div class="mv3" id="mv" aria-live="polite"></div></section>
 <section class="w12 np">
  <div class="simb">
  <h2>Ile by grał w konkretnym klubie</h2><select id="cl" aria-label="Klub"></select>
  <div id="so" aria-live="polite"></div></div></section>`;
const grade = (v) => (v >= 60 ? 'Powyżej średniej' : v <= 40 ? 'Poniżej średniej' : 'Około średniej');
const level = (x, v, T) =>
  x?.gk
    ? none('Bramkarzy nie oceniamy: ich oceny z danych prawie nie powtarzają się rok do roku.')
    : v
      ? (x.own
          ? fig(
              Math.min(99, Math.round(v.p)) + '%',
              `graczy na jego pozycji w lidze ${esc(x.league)} gra słabiej. Z 80% pewnością między ${Math.round(v.lo)} a ${Math.round(v.hi)}%.`,
            )
          : fig(
              grade(v.p),
              `Prawdopodobnie grałby lepiej niż ${Math.round(v.p)}% graczy na jego pozycji w lidze ${esc(x.league)}, ale z 80% pewnością wiemy tylko, że między ${Math.round(v.lo)} a ${Math.round(v.hi)}%.`,
            )) +
        range(v) +
        (!x.own && x.lig == 196
          ? note(
              `Przy transferach do Ekstraklasy ta prognoza sprawdzała się słabo (korelacja ${dec(T.poziom['do Ekstraklasy'].r)}).`,
            )
          : '') +
        (x.own
          ? note('To liga, z której pochodzą jego statystyki.')
          : v.hi - v.lo > 60
            ? note('Szeroki przedział: ocena z innej ligi przenosi się tylko częściowo.')
            : '')
      : none('Nie mamy statystyk graczy z tej ligi, więc nie porównamy poziomu.');
const ZONE = { in: 'Typowa cena', over: 'Droższy niż prawie wszyscy', under: 'Tańszy niż prawie wszyscy' };
const price = (p, x, c) =>
  x?.own
    ? none('Tu porównujemy tylko graczy przychodzących z innych lig.')
    : c
      ? fig(
          ZONE[c.zone],
          `Jest droższy niż ${Math.round(c.pct)}% z ${c.n} graczy, którzy weszli do tej ligi w ostatnich 2 latach. Większość była warta od ${money(c.lo)} do ${money(c.hi)}.`,
        ) +
        (c.zone == 'over'
          ? note('Tak drogich graczy ta liga bierze rzadko.')
          : c.zone == 'under'
            ? note('Tak tanich graczy ta liga bierze rzadko.')
            : '')
      : none(p.value ? 'Za mało transferów do tej ligi, żeby porównać cenę.' : 'Nie znamy jego wyceny.');
const peers = (p, T) => {
  const k = p.cases,
    y = T.podobni['do 21'];
  return k
    ? fig(
        pc(k.rise),
        `z ${k.n} podobnych graczy zdrożało przez rok o co najmniej 25%, a ${pc(k.up)} przeszło do silniejszej ligi.`,
      ) +
        (p.age < 21
          ? note(
              `Do 21 lat to ostrożny szacunek. W testach zdrożało ${pc(y.rise_obs)}, a podobni wskazywali ${pc(y.rise)}.`,
            )
          : '')
    : none('Nie ma dość podobnych graczy.');
};
const TH = ['co najmniej 30%', 'co najmniej połowa', 'co najmniej 70%'];
const rival = (q) =>
  `<tr>
    <td>${q.link ? `<a href="#/p/${q.id}">${esc(q.name)}</a>` : esc(q.name)}<span class="sub">${q.share == null ? '' : pc(q.share) + ' minut w ostatnich 4 miesiącach'}</span></td>
    <td class="r">${q.value == null ? '<span class="mut">brak wyceny</span>' : money(q.value)}</td></tr>`;
const result = (
  p,
  r,
  eff,
) => `<div class="res3">
  <div>
  <h3>Szansa na minuty w pierwszym roku</h3>${TH.map((n, i) => bar(n, r.p[i] * 100, `${n} minut klubu\nŚrednio po zmianie ligi: ${pc(r.base[i])}`, { ref: r.base[i] * 100, f: pc(r.p[i]) })).join('')}${note(`Jeśli klub już go kupi. Kreska to średnia transferów. Mecze opuszczone przez zgłoszony uraz nie obniżają wyniku.${r.near.n >= 25 ? ` Z ${r.near.n} najbardziej podobnych transferów połowę minut dało ${pc(r.near.obs)}.` : ''}`)}${r.warn.map((w) => `<p class="wrn">${esc(w)}</p>`).join('')}</div>
 <div>
  <h3>Konkurencja na pozycji</h3>${r.rivals.length ? `<table><tbody>${r.rivals.map(rival).join('')}</tbody></table>${note(`Jego wartość: ${money(p.value)}.`)}` : none('Nie znamy obecnych graczy klubu na tej pozycji.')}</div>
 <div>
  <h3>Co na to wpływa</h3>
  <div class="fx">${r.factors.map((f) => `<span>${f.name}</span><b>${eff(f.effect)}</b>`).join('')}</div>${note('Wobec przeciętnego transferu.')}</div></div>`;
export function bindMove(p, { $, api, eff, clubs, tests }) {
  const ml = $('#ml');
  if (!ml) return;
  let my = 0;
  const draw = async () => {
    const t = ++my,
      l = +ml.value,
      x = await api(`/api/move/${p.id}?league=${l}`).catch(() => null);
    if (t != my || !$('#mv')) return;
    $('#mv').innerHTML =
      `<div>
        <h3>Poziom dziś</h3>${level(x, x?.level, tests)}</div>
        <div>
        <h3>Czy taki ruch jest realny</h3>${price(p, x, x?.price)}</div>
        <div>
        <h3>Jak rozwijali się podobni</h3>${peers(p, tests)}</div>`;
    $('#cl').innerHTML =
      '<option value="">Wybierz klub</option>' +
      clubs
        .filter((z) => z.lig == l && z.id != p.team)
        .map((z) => `<option value="${z.id}">${esc(z.name)}</option>`)
        .join('');
    empty();
  };
  const empty = () => {
    if ($('#cl').options.length < 2)
      return ($('#so').innerHTML =
        '<p class="mut" style="margin-top:14px">Nie mamy danych o klubach tej ligi.</p>');
    $('#so').innerHTML =
      '<p class="mut" style="margin-top:14px">Minuty zależą od klubu, a nie od samej ligi. Wybierz klub, żeby zobaczyć konkurencję na pozycji i szansę na grę.</p>';
  };
  ml.onchange = draw;
  draw();
  $('#cl').onchange = async (e) => {
    const id = e.target.value,
      t = ++my;
    if (!id) return empty();
    try {
      const r = await api(`/api/simulate?player=${p.id}&club=${id}`);
      if (t != my || !$('#so')) return;
      $('#so').closest('section').classList.remove('anim');
      $('#so').innerHTML = result(p, r, eff);
      if (!calm())
        $('#so').animate(
          [
            { opacity: 0, transform: 'translateY(8px)' },
            { opacity: 1, transform: 'none' },
          ],
          { duration: 280, easing: 'ease-out' },
        );
    } catch (x) {
      if ($('#so')) $('#so').textContent = x.message;
    }
  };
}
/* wiersze tabeli "Czy te modele dzialaja" */
export const testRows = (N, f, n0) => {
  const w = N.minuty['zmiana ligi'],
    y = N.minuty['do 21']['50'],
    t = N.do_pl,
    l = N.poziom,
    k = N.podobni,
    row = (a, b, c) => `<tr><td><b>${a}</b></td><td>${b}</td><td>${c}</td></tr>`;
  return (
    row(
      'Ile będzie grał w nowym klubie?',
      `AUC ${f(w['30'].auc)}, ${f(w['50'].auc)} i ${f(w['70'].auc)} dla progów 30%, 50% i 70% minut (${n0(w['50'].n)} transferów). Do Polski ${f(t.auc)}, sama cena ${f(t.auc_wartosc)}`,
      `Średnio trafnie, ale słabo odróżnia pojedynczych graczy. Model dawał połowę minut ${pc(w['50'].p)} graczy, a miało ją ${pc(w['50'].obs)}. Do 21 lat: ${pc(y.p)} i ${pc(y.obs)}.`,
    ) +
    row(
      'Jaki poziom pokaże w innej lidze?',
      `Korelacja z oceną po transferze: ${f(l.wszyscy.r)}. Przedział objął ${pc(l.wszyscy.pokrycie)} wyników, przy obiecanych 80%`,
      `Orientacyjnie, dlatego przedział jest szeroki. Do 21 lat wynik bywa zawyżony: model dawał średnio ${Math.round(l['do 21'].p)}, a wyszło ${Math.round(l['do 21'].obs)}.`,
    ) +
    row(
      'Czy liga bierze tak drogich graczy?',
      `Widełki z poprzednich 2 lat objęły ${pc(N.ceny.pokrycie)} z ${n0(N.ceny.n)} kolejnych transferów, przy obiecanych 80%`,
      `Dobrze. Ceny rosną, więc ${pc(N.ceny.powyzej)} nowych graczy było droższych, niż wskazywał górny próg.`,
    ) +
    row(
      'Czy losy podobnych coś mówią?',
      `AUC ${f(k.wszyscy.auc_rise)} dla wzrostu ceny o 25%, w Ekstraklasie ${f(k.Ekstraklasa.auc_rise)}`,
      `Tak, poza najmłodszymi. Do 21 lat zdrożało ${pc(k['do 21'].rise_obs)}, a podobni wskazywali ${pc(k['do 21'].rise)}.`,
    )
  );
};
