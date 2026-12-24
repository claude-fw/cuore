/** I tre gruppi di spesa (domain/spese.ts) e il controllo delle regole che arrivano dall'app. */
import assert from "node:assert/strict";
import { it } from "node:test";
import { gruppoSpesa, leggiRegoleSpese } from "../src/domain/spese.ts";

it("una spesa fissa vuole importo esatto e nome simile a quello della banca", () => {
  const regole = {
    tetto: 100,
    fisse: [
      { n: "Bus di prova", v: 30, scuola: true },
      { n: "MusicaDemo", v: 4, scuola: false },
    ],
  };
  const g = (amountMinor: number, testo: string) =>
    gruppoSpesa({ amountMinor, testo, inLista: false }, regole);
  assert.equal(g(-3000, "BUS - Azienda DEMO"), "fissa");
  assert.equal(g(-3000, "Scarpe DEMO"), "normale");
  assert.equal(g(-400, "MUSICADEMO.COM/BILL"), "fissa");
  assert.equal(g(3000, "BUS rimborso"), "normale");
  assert.equal(g(12000, "Rimborso DEMO"), "grossa");
});

it("regole non valide rifiutate, campi in piu' tolti", () => {
  const ok = { tetto: 80, fisse: [{ n: " Musica ", v: 5, scuola: false }] };
  assert.deepEqual(leggiRegoleSpese({ ...ok, altro: 1 }), {
    tetto: 80,
    fisse: [{ n: "Musica", v: 5, scuola: false }],
  });
  for (const x of [
    null,
    {},
    { ...ok, tetto: 0 },
    { ...ok, fisse: [{ n: "", v: 5 }] },
    { ...ok, fisse: [{ n: "x", v: -1 }] },
  ])
    assert.equal(leggiRegoleSpese(x), null);
});
