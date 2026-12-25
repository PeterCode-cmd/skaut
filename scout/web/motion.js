/* Ruch w panelu. Wszystko wylacza sie przy "ogranicz ruch" i w druku. */
export const calm = () =>
  document.documentElement.hasAttribute('data-calm') || matchMedia('(prefers-reduced-motion:reduce)').matches;
/* Pelne przejscie wymaga zdjecia calego ekranu. Gdy trwalo ponad 130 ms, przez tydzien uzywamy lekkiego, ktore zmienia strone od razu */
const slow = () => {
  try {
    return Date.now() - (+localStorage.lite || 0) < 6048e5;
  } catch {
    return false;
  }
};
/* Przejscie strony: render() musi byc synchroniczny */
export function go(render, { dir = '', before, after } = {}) {
  const root = document.documentElement;
  if (!document.startViewTransition || calm() || document.visibilityState != 'visible') {
    render();
    return;
  }
  if (slow() && dir != 'theme') {
    render();
    document.querySelector('#app')?.animate(
      [
        {
          opacity: 0.35,
          transform: `translateX(${dir == 'next' ? 14 : dir == 'prev' || dir == 'back' ? -14 : 0}px)`,
        },
        { opacity: 1, transform: 'none' },
      ],
      { duration: 150, easing: 'ease-out' },
    );
    return;
  }
  const t0 = performance.now();
  before?.();
  root.dataset.dir = dir;
  const t = document.startViewTransition(() => {
    if (performance.now() - t0 > 130)
      try {
        localStorage.lite = Date.now();
      } catch {}
    render();
    after?.();
  });
  t.ready.catch(() => {});
  t.updateCallbackDone.catch((e) => console.error(e));
  t.finished
    .catch(() => {})
    .finally(() => {
      delete root.dataset.dir;
      document.querySelectorAll('[data-vt]').forEach((e) => {
        e.style.viewTransitionName = '';
        delete e.dataset.vt;
      });
    });
}
export const share = (el, name) => {
  if (!el) return;
  const r = el.getBoundingClientRect();
  if (r.bottom < 56 || r.top > innerHeight) return;
  el.style.viewTransitionName = name;
  el.dataset.vt = 1;
};
/* Podswietlenie, ktore przesuwa sie miedzy zakladkami */
export function slide(box, on) {
  if (!box) return;
  let i = box.querySelector(':scope>.ind');
  const first = !i;
  if (first) {
    i = document.createElement('i');
    i.className = 'ind';
    box.prepend(i);
  }
  if (!on) {
    i.style.opacity = 0;
    return;
  }
  if (first || i.style.opacity === '0') i.style.transition = 'none';
  i.style.opacity = 1;
  i.style.width = on.offsetWidth + 'px';
  i.style.transform = `translateX(${on.offsetLeft}px)`;
  if (i.style.transition) {
    i.offsetWidth;
    i.style.transition = '';
  }
}
/* Liczba dobiega do wartosci; tekst koncowy jest zawsze oryginalny */
export function count(el) {
  const s = el.textContent,
    m = s.match(/^(\D*)(\d[\d\s\u00a0]*)(?:,(\d+))?/);
  if (calm() || !m || el.children.length) return;
  const v = parseFloat(m[2].replace(/\s/g, '') + '.' + (m[3] || 0)),
    d = (m[3] || '').length;
  if (!v) return;
  let end = false;
  setTimeout(() => {
    end = true;
    el.textContent = s;
  }, 720);
  const t0 = performance.now();
  (function f(t) {
    if (end) return;
    const k = Math.min(1, (t - t0) / 650),
      e = 1 - (1 - k) ** 3;
    if (k < 1 && el.isConnected) {
      el.textContent =
        m[1] +
        (v * e).toLocaleString('pl-PL', { minimumFractionDigits: d, maximumFractionDigits: d }) +
        s.slice(m[0].length);
      requestAnimationFrame(f);
    } else el.textContent = s;
  })(t0);
}
/* Sekcje ozywaja raz, gdy wchodza na ekran */
let io;
export function reveal(root) {
  io?.disconnect();
  if (calm()) return;
  io = new IntersectionObserver(
    (es) =>
      es.forEach((e) => {
        if (!e.isIntersecting) return;
        io.unobserve(e.target);
        e.target.classList.add('seen');
        e.target.querySelectorAll('.fig strong,.big[data-n]').forEach(count);
        setTimeout(() => e.target.classList.remove('anim', 'seen'), 1500);
      }),
    { rootMargin: '0px 0px -8% 0px' },
  );
  root.querySelectorAll('.sec section,.sumy').forEach((s) => {
    s.classList.add('anim');
    io.observe(s);
  });
}
/* Wiersze przesuwaja sie na nowe miejsca zamiast przeskakiwac */
export function flip(box, render) {
  const pos = new Map();
  if (!calm())
    for (const r of box.querySelectorAll('tr[data-id]')) {
      const b = r.getBoundingClientRect();
      if (b.top > innerHeight) break;
      if (b.bottom > 0) pos.set(r.dataset.id, b.top);
    }
  render();
  if (calm() || !pos.size) return;
  for (const r of box.querySelectorAll('tr[data-id]')) {
    const b = r.getBoundingClientRect();
    if (b.top > innerHeight) break;
    const o = pos.get(r.dataset.id),
      e = 'cubic-bezier(.2,.8,.2,1)';
    if (o == null)
      r.animate(
        [
          { opacity: 0, transform: 'translateY(10px)' },
          { opacity: 1, transform: 'none' },
        ],
        { duration: 240, easing: e },
      );
    else if (Math.abs(o - b.top) > 1)
      r.animate([{ transform: `translateY(${o - b.top}px)` }, { transform: 'none' }], {
        duration: 340,
        easing: e,
      });
  }
}
