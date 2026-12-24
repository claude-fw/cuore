# CUORE — design (valori e regole in una pagina)

Fonte dei valori: `app/index.html`, blocco `:root` (se cambiano là, aggiornare qui). Stile «Grafite»: fondo quasi nero neutro, un solo accento arancio, linee sottili al posto dei riquadri, cifre tabellari.

## Principi
- Si migliora, non si rifà. Per ogni cambio grafico: prima/dopo + alternative, si sceglie pezzo per pezzo.
- Una dashboard sola per telefono, iPad e computer. Intestazione pulita: una riga di stato e il titolo, nient'altro.
- Tutto apribile nel dettaglio; modificabile dove ha senso. Solo variabili `--*` (niente colori scritti a mano nelle pagine).

## Colori (scuro → chiaro) — stile «Grafite»
Ammessi **solo** arancio, bianco, nero, grigi, rosso e verde. Mai blu, giallo, viola. Lo controlla da solo
`test_solo_colori_ammessi` (`app/tests/test_prototype.py`), dentro `npm run verifica`.

| Uso | Variabile | Scuro | Chiaro |
|---|---|---|---|
| Sfondo · riquadro · interno | `--bg` `--surface` `--surface-2` | #0e0e0f · #161618 · #212124 | #f6f6f4 · #ffffff · #ececea |
| Linee | `--line` `--line-2` | #27272b · #36363b | #e2e2df · #d2d2ce |
| Testo / secondario / tenue | `--text` `--muted` `--faint` | #ececee · #a1a1a7 · #75757b | #151517 · #55555b · #8a8a90 |
| Accento unico | `--or` (`--accent`, `--school`, `--money`, `--warn`) | #ff7a1a | #e2600a |
| Buono / errore | `--good` `--bad` | #3ecf8e · #ff6b6b | #1e9a62 · #d93a3a |
| Serie dei grafici | `--c2`…`--c8` | grigi dal bianco allo scuro | grigi dal nero al chiaro |

**Significati fissi.** Rosso = verifica, assenza, errore, oltre il limite. Verde = entrate, tutto ok, voto buono. Arancio = ciò
che conta adesso (mese in corso, sezione aperta), impegni tuoi, ritardi, attenzione. Bianco = compiti. Grigio = confronto e il resto.

## Struttura (03/12)
- Barra in basso: Oggi · Finance · School · Cerca; rotellina in alto = Impostazioni; «+» sempre sotto il pollice.
- Sezioni in alto a gruppi (`GROUPS`): Finance 5, School 5. Le parti di un gruppo sono una riga di segmenti dentro la pagina
  (`.subseg`). Mai un elenco di sezioni in fondo. Le rotte restano quelle vecchie: una sezione nuova si aggiunge a `GROUPS`.
- Pezzi unici da riusare: `strip` (numeri in cima), `card` (pannello con linea; titolo grigio, senza tacca dalla v29), `legend`, `kv2` (tabella).
- Pannelli separati da linee sottili, niente vetro, bagliori o 3D. Titoli dei pannelli in `--mono` maiuscolo, 11px.
- Ogni grafico con più serie ha la legenda con gli stessi colori delle serie.
- Presenze: giorno pieno = giustificata, anello = da giustificare. Calendari: caselle tutte uguali.
- Pressione: ciò che si tocca si abbassa (scala .96); niente con «Riduci movimento».
- Stato dei dati (18/11): verde = tutto funziona e letto entro la soglia; arancio = una cosa precisa da guardare, detta per
  nome; rosso = qualcosa non funziona. Mai «parziale». In Oggi compare solo se non è verde.
- Mobile: skill `mobile-native` (area sicura, nessuno zoom sugli input, tocchi senza lag).

## Pagine e grafici
- **Ogni pagina ha lo stesso ordine:** simbolo e titolo, striscia orizzontale dei numeri (`strip`, con la variazione sotto), un
  grafico, il dettaglio. Niente tabelle «in breve» al posto della striscia, niente riquadri per i conti.
- **Tre disposizioni, misurate sul contenitore:** telefono (< 700 px) una colonna senza riquadri; iPad in piedi (700–899) due colonne,
  `t12` = larghezza piena; Mac e iPad steso (≥ 900) 12 colonne. Provare sempre anche l'iPad steso (1180×820).
- **Grafici:** solo `line` e `columns`. Si disegnano alla misura vera del riquadro (`draw`), quindi le scritte restano di 11 px. Assi con
  `scala()` (passi 1 · 2 · 2,5 · 5 sui valori veri); la riga del budget si vede se la spesa arriva a metà; quella rossa del limite solo se il budget è superato.
- **Categorie e composizioni:** cerchio a tacche (`ringBox`), un colore fisso per categoria (`MACRO`, `--k1`…`--k8`), mai barre orizzontali.
- **Conti e Voti, stesso schema:** tocchi una riga (`.rw`) e il grafico diventa il suo; un secondo tocco torna a tutti. Scelte con
  `data-ui` (chiavi uniche tra `SUI` e `MUI`).
- **Tre gruppi di spese (v29):** solo quelle di tutti i giorni contano in «Speso», «Restano», grafici e cerchio; fisse e grosse in una riga discreta (`treRow`) e nel Budget. Regola in `finance/src/domain/spese.ts` e `gruppoDi`.
- **Colori leggeri (v29):** `--k1`…`--k8` sono bianchi, grigi, salvia e rosa tenui. Arancio solo per linea principale, scelta attiva, azione principale e impegni; rosso e verde solo dove dicono qualcosa (verifiche, voti, assenze, oltre il budget, entrate). Le variazioni ▲▼ sono grigie.
- **Voti:** rosso sotto il 6, bianco tra 6 e 8, verde da 8. **Agenda:** la giornata prende il colore; compito spuntato = verde.
  **Presenze:** verde = giorno di scuola (`giornoDiScuola`) senza assenze sul registro.
- **Saldo nel tempo:** calcolato all'indietro dal saldo letto togliendo i movimenti (`saldi`); la pagina lo dice.

