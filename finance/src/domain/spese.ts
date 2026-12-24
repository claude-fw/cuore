/**
 * I tre gruppi di spesa decisi dal titolare il 03/12: solo le spese di TUTTI I GIORNI contano nel budget e nel limite.
 *   - fissa: uscita con l'importo esatto di una spesa fissa e il nome nella descrizione (i biglietti singoli no);
 *   - grossa: voce di «Da comprare» segnata comprata con il suo movimento, da 30 € in su, oppure oltre il limite del mese;
 *   - normale: tutto il resto.
 * La stessa regola e' in `app/index.html` (`gruppoDi`): cambiarle insieme.
 */
export interface RegoleSpese {
  /** limite del mese in euro: un'uscita piu' alta e' grossa */
  tetto: number;
  /** spese fisse: nome e importo in euro; `scuola` = solo da settembre a giugno */
  fisse: { n: string; v: number; scuola: boolean }[];
}

export const REGOLE_SPESE: RegoleSpese = {
  tetto: 100,
  fisse: [],
};
export const GROSSA_DA_LISTA_MINOR = 3000;

/** Basta che una parola del nome (le prime 5 lettere, «MusicaDemo» → «music») sia nella descrizione della banca. */
const somiglia = (nome: string, testo: string) =>
  nome
    .toLowerCase()
    .split(/[^\p{L}\p{N}]+/u)
    .some((w) => w.length > 2 && testo.toLowerCase().includes(w.slice(0, 5)));

export function gruppoSpesa(
  t: { amountMinor: number; testo: string; inLista: boolean },
  regole: RegoleSpese,
): "normale" | "fissa" | "grossa" {
  const abs = Math.abs(t.amountMinor);
  if (t.amountMinor < 0 && regole.fisse.some((f) => Math.round(f.v * 100) === abs && somiglia(f.n, t.testo)))
    return "fissa";
  return abs > Math.round(regole.tetto * 100) || (t.inLista && abs >= GROSSA_DA_LISTA_MINOR)
    ? "grossa"
    : "normale";
}

/** Controllo dell'ingresso dell'app; `null` = non valido. */
export function leggiRegoleSpese(x: unknown): RegoleSpese | null {
  const r = x as Partial<RegoleSpese> | null;
  const euro = (v: unknown): v is number => typeof v === "number" && v > 0 && v <= 100_000;
  if (typeof r !== "object" || r === null || !euro(r.tetto) || !Array.isArray(r.fisse) || r.fisse.length > 30)
    return null;
  const fisse: RegoleSpese["fisse"] = [];
  for (const f of r.fisse) {
    const n = typeof f?.n === "string" ? f.n.trim() : "";
    if (!n || n.length > 60 || !euro(f.v)) return null;
    fisse.push({ n, v: f.v, scuola: f.scuola === true });
  }
  return { tetto: r.tetto, fisse };
}
