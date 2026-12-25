/* Demo bez serwera: zapytania /api/... trafiaja do gotowych plikow albo do silnika w przegladarce (watek.js). Panel o tym nie wie. */
(() => {
  const siec = window.fetch.bind(window),
    json = (t, status = 200) => new Response(t, { status, headers: { 'content-type': 'application/json' } }),
    nazwa = (u) => 'api/' + u.replace('/api/', '').replace(/[^\w.-]+/g, '_') + '.json',
    spis = siec('api/spis.json').then(async (r) => new Set(await r.json())),
    start = siec('api/start_zapytanie.json').then(
      (r) => (r.ok ? r.text() : ''),
      () => '',
    ),
    NOTATKI = 'skaut-demo-notatki';
  let watek,
    nr = 0,
    pasek;
  const czeka = new Map();
  const informuj = (t) => {
    if (!pasek) {
      pasek = document.createElement('p');
      pasek.setAttribute('role', 'status');
      pasek.style.cssText =
        'position:fixed;left:50%;bottom:20px;transform:translateX(-50%);margin:0;padding:12px 18px;max-width:min(560px,92vw);background:#ffd02e;color:#1b1b12;font-size:15px;line-height:1.4;border-radius:8px;z-index:50;box-shadow:0 6px 24px #0006';
      document.body.append(pasek);
    }
    pasek.textContent = t;
    pasek.hidden = !t;
  };
  const uruchom = () => {
    if (watek) return;
    watek = new Worker('watek.js', { type: 'module' });
    informuj(
      'Uruchamiam silnik wyszukiwania w Twojej przeglądarce. Za pierwszym razem trwa to kilka–kilkanaście sekund.',
    );
    watek.onerror = () => padl('nie udało się wczytać silnika');
    watek.onmessage = ({ data: d }) => {
      if (d.gotowy) return informuj('');
      if (d.blad) return padl(d.blad);
      czeka.get(d.id)?.(json(d.tekst.replaceAll('"/photos/', '"photos/'), d.kod));
      czeka.delete(d.id);
    };
  };
  const padl = (t) => {
    console.error(t);
    informuj(
      'Wyszukiwarka nie uruchomiła się w tej przeglądarce. Profile, kluby i badania działają normalnie.',
    );
    for (const f of czeka.values()) f(json('{"detail":"Silnik nie działa w tej przeglądarce"}', 503));
    czeka.clear();
    watek = null;
  };
  const silnik = (metoda, adres, cialo) => {
    uruchom();
    return new Promise((ok) => {
      czeka.set(++nr, ok);
      watek.postMessage({ id: nr, metoda, adres, cialo });
    });
  };
  const notatki = () => JSON.parse(localStorage[NOTATKI] || '{}');
  window.fetch = async (u, o = {}) => {
    if (typeof u != 'string' || !u.startsWith('/api/')) return siec(u, o);
    const metoda = o.method || 'GET';
    if (u.startsWith('/api/notes')) {
      const n = notatki(),
        i = u.split('/')[3];
      if (metoda == 'POST') {
        const v = JSON.parse(o.body);
        if (v.status || v.text) n[i] = v;
        else delete n[i];
        localStorage[NOTATKI] = JSON.stringify(n);
      }
      return json(JSON.stringify(n));
    }
    if (metoda == 'GET' && (/^\/api\/players\/\d+$/.test(u) || (await spis).has(nazwa(u).slice(4)))) {
      const r = await siec(nazwa(u));
      return r.ok ? r : json('{"detail":"Nie ma takiego zawodnika"}', 404);
    }
    if (u == '/api/find' && o.body == (await start)) {
      uruchom(); // zaraz bedzie potrzebny
      return siec('api/start.json');
    }
    return silnik(metoda, u, o.body);
  };
})();
