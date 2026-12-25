/* Silnik panelu w osobnym watku przegladarki: Python (Pyodide) uruchamia scout/server.py z paczki silnik.zip */
import { loadPyodide } from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs';
const PY = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const gotowy = (async () => {
  const [py, paczka] = await Promise.all([
    loadPyodide({ indexURL: PY }),
    fetch('silnik.zip').then((r) => r.arrayBuffer()),
  ]);
  await py.loadPackage(['numpy', 'pandas'], { messageCallback: () => {} });
  py.unpackArchive(paczka, 'zip', { extractDir: '/skaut' });
  py.runPython(
    "import sys; sys.path.insert(0, '/skaut'); import silnik; silnik.zapytaj('GET', '/api/leagues')",
  );
  return py.globals.get('silnik');
})();
gotowy.then(
  () => postMessage({ gotowy: true }),
  (e) => postMessage({ blad: String(e) }),
);
onmessage = async ({ data: { id, metoda, adres, cialo } }) => {
  try {
    const w = (await gotowy).zapytaj(metoda, adres, cialo ?? null),
      [kod, tekst] = w.toJs();
    w.destroy();
    postMessage({ id, kod, tekst });
  } catch (e) {
    postMessage({ id, kod: 500, tekst: JSON.stringify({ detail: 'Silnik w przeglądarce: ' + e.message }) });
  }
};
