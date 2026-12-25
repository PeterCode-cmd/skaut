/* Data i sezon, na ktore policzono silnik; wypelnia je app.js z odpowiedzi /api/players (engine/czas.py) */
export const T = {};
export const zima = (c) => /^\d{4}-(11|12|01|02)/.test(c || '');
