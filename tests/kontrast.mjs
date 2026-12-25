globalThis.document = {
  documentElement: {},
  querySelector() {},
  querySelectorAll() {
    return [];
  },
};
globalThis.matchMedia = () => ({ matches: false, addEventListener() {} });
globalThis.localStorage = {};
const { LOOK: K } = await import(new URL('../scout/web/look.js', import.meta.url));
const c = K.contrast;
let bad = [],
  n = 0,
  rows = [];
const T = [
  ...K.THEMES,
  ...Object.entries(K.CLUBS).map(([n, q]) => ({ id: n, n, f: q[0], a: q[1], k: q[2] })),
];
const A = [
  null,
  '#0f7f57',
  '#1767ad',
  '#2b5fd9',
  '#6a4fd0',
  '#a03a9c',
  '#c2264b',
  '#c94a17',
  '#8a6a00',
  '#46505c',
  '#ffff00',
  '#ffffff',
  '#000000',
  '#00ff88',
];
for (const t of T)
  for (const d of [false, true])
    for (const a of A) {
      const v = K.tokens(a ? { ...t, a, over: 1 } : t, d);
      n++;
      const P = [
        ['ink', 'bg', 7],
        ['ink', 'soft', 7],
        ['ink2', 'bg', 4.5],
        ['ink2', 'soft', 4.5],
        ['ink3', 'bg', 4.5],
        ['acc', 'bg', 4.5],
        ['acc', 'soft', 4.4],
        ['chalk', 'field', 7],
        ['chalk', 'field2', 5],
        ['chalk2', 'field', 4.5],
        ['chalk2', 'field2', 4.4],
        ['card', 'field', 3],
        ['cardink', 'card', 4.5],
        ['hotink', 'hot', 4.5],
        ['accink', 'acc', 4],
        ['s2', 'bg', 2.6],
        ['s3', 'bg', 2.6],
        ['dot', 'field', 2.4],
        ['ring', 'bg', 2.9],
        ['good', 'bg', 4.4],
        ['good', 'soft', 4.3],
        ['bad', 'bg', 2.6],
      ];
      for (const [x, y, m] of P) {
        const k = c(v['--' + x], v['--' + y]);
        if (!(k >= m)) bad.push([t.id, d ? 'ciemny' : 'jasny', a || '-', x + '/' + y, +k.toFixed(2)]);
      }
      if (!a)
        rows.push(
          [t.id, d ? 'c' : 'j', v['--field'], v['--acc'], v['--card'], v['--bg'], v['--s2'], v['--s3']].join(
            ' ',
          ),
        );
    }
console.log(n, 'wariantow, za slabych', bad.length);
const g = {};
for (const b of bad) {
  const k = b[3] + ' ' + b[1];
  (g[k] ??= []).push(b[0] + b[2] + ':' + b[4]);
}
for (const k in g) console.log(k, g[k].length, g[k].slice(0, 5).join(' | '));
process.exit(bad.length ? 1 : 0);
