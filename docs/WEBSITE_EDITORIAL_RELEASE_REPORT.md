# Rapporto della revisione editoriale

**PUBLISHED**

- **Repository e ramo** [GeoLuig/astronomical-azimuth, main](https://github.com/GeoLuig/astronomical-azimuth/tree/main).
- **Versione precedente** `f437999b9b70d619deed4d245c78e032dfe0efda`.
- **Commit editoriale** `e599ecc13114a16f2a6685f14bda0f2f72e79433`.
- **Commit di pubblicazione** `637a0b3ce39429b31919975e0a7453fee9b21143`.
- **Sito e workflow** [Astronomical Azimuth Determination](https://geoluig.github.io/astronomical-azimuth/) · [GitHub Actions](https://github.com/GeoLuig/astronomical-azimuth/actions/runs/48385089478).

## Checklist

| Controllo | Esito | Evidenza |
| --- | --- | --- |
| Istruzioni, stato, sorgenti e test | PASS | Letti i tre documenti approvati dall’archivio allegato, le istruzioni del repository, lo stato e i comandi di verifica. |
| Repository, ramo e modifiche locali | PASS | `origin` corrisponde a GeoLuig/astronomical-azimuth. Il ramo era allineato prima delle modifiche e l’invio ha mantenuto la cronologia. Le bozze locali di homepage e grafico sono state sostituite dalle versioni approvate. |
| Motore, dati, cache e tolleranze | PASS | Il diff esclude il motore, il worker, il workflow, i dati sorgente, le fixture scientifiche e le tolleranze. Gli SHA-256 di Hipparcos e DE421 coincidono con la versione precedente. |
| Perimetro e asset | PASS | Includono i soli interventi editoriali, gli aggiornamenti di verifica e la copia dello ZIP già distribuito. |
| Marchio, titolo e Figura 3 | PASS | Marchio completo in navigazione e footer. Il titolo e la figura coincidono con la versione precedente. |
| About this project | PASS | Tre paragrafi confrontati letteralmente con il pacchetto. Il collegamento alla correzione lunare rispetta il percorso base. |
| Schede Stars, Planets e Moon | PASS | Descrizioni confrontate letteralmente e destinazioni verificate. |
| Abstract, attribuzione e DOI | PASS | Titolo e premessa approvati. Corpo dell’abstract e attribuzione coincidono con il sito precedente. Il DOI risolve alla pagina dell’articolo. |
| Python Applications | PASS | Introduzione approvata. Il pulsante mantiene il percorso e il nome dello ZIP. |
| How to Cite | PASS | Premessa verificata. Bibliografia, DOI e BibTeX coincidono con la versione precedente. Copia negli appunti verificata in Chromium. |
| Calcolo lunare originale e punteggiatura | PASS | Testo letterale con la distanza topocentrica osservatore–Luna, senza punteggiatura isolata a 390 px. |
| Calcolo lunare rivisto e formule | PASS | Testo letterale e struttura MathML verificata. Il test controlla numeratore `sin ρ` e denominatore `cos h`. |
| Tangenza, rifrazione e lembo illuminato | PASS | Paragrafo confrontato letteralmente con il pacchetto. |
| Grafico, punto e annotazione | PASS | Il confronto pixel con il grafico precedente mostra differenze limitate alla vecchia scritta. Il grafico mantiene il punto, la curva, l’intervallo 0°–20° e l’asse in arcsec. |
| Didascalia e grafico a dimensione intera | PASS | Testo approvato con 404.000 km e tempi ricostruiti. Collegamento all’immagine verificato. |
| Titolo, indicatori e fine della sezione Sondrio | PASS | Titolo approvato, tre etichette con ≈ +12.4″, −28.4″ e ≈ −16.0″. Dopo gli indicatori compare il collegamento al calcolatore Moon. |
| Stars | PASS | Premessa, etichetta HIP e spiegazione della pressione verificate. La frase ridondante sull’ora UTC è stata rimossa. |
| Planets | PASS | Premessa, etichetta del selettore, rifrazione e nota sui baricentri di Giove e Saturno verificate. La frase ridondante sull’ora UTC è stata rimossa. |
| Moon | PASS | Premessa, spiegazione dei lembi, link e nota WGS84 verificati. La frase ridondante sull’ora UTC è stata rimossa. |
| Terminologia e risultati dei calcolatori | PASS | I risultati, compresi gli avvisi sotto l’orizzonte, usano le diciture sulla rifrazione approvate. Verificati anche semidiametro, diametro e nota Moon. |
| Righe, numeri e unità | PASS | Ordine e identificatori delle righe, DMS, gons, fase, illuminazione e correzione lunare confrontati nei 15 casi. |
| Attribuzione Hipparcos | PASS | Due paragrafi approvati. URL di fonte, licenza e avvisi preservati. |
| Design, figure e licenze | PASS | Paragrafo approvato e collegamenti originali preservati. Sezione Software and licensing identica alla precedente. |
| GitHub About | PASS | Descrizione, indirizzo pubblico e argomenti confermati via API e conservati. |
| Test Python e desktop | PASS | `python -m unittest discover -s tests -v` ha superato 16 test. Passati anche `python -m tests.desktop_smoke` e `python -m tests.stellar_reference`. |
| Build Astro | PASS | `npm run --prefix website build` ha generato sei pagine al sottopercorso previsto. |
| Browser locale e navigazione | PASS | Edge e Firefox hanno verificato 15 calcoli e 27 collegamenti o asset ciascuno, controllando console e rete. Controllo letterale dei testi a 1440 e 390 px. Test responsivi anche a 320, 650 e 1440 px. |
| Regressioni numeriche e riferimenti indipendenti | PASS | Confronto con i risultati registrati prima dell’aggiornamento. Scarto browser–Python massimo 3,07 × 10⁻¹⁰ arcsec. Scarto massimo rispetto a Horizons o Astropy/ERFA sui valori visualizzati di 0,72″. |
| Disponibilità e cache Hipparcos | PASS | Caricamento automatico, riuso dopo il riavvio, calcolo offline dopo il caricamento e recupero dopo la corruzione verificati in anteprima. |
| Commit e invio su main | PASS | Commit verificati e inviati con avanzamento lineare. La correzione mobile ha richiesto una sola modifica CSS. |
| Workflow e GitHub Pages | PASS | I job `verify` e `deploy` hanno entrambi esito positivo. Il deployment GitHub Pages `8420339920` identifica il commit di pubblicazione. |
| Riscontro del sito live | PASS | In HTTPS, le sei pagine coincidono con la build locale. Confronto letterale dei testi e dei crediti a 1440 e 390 px. Verificati anche checksum di grafico, Figura 3, motore servito, DE421, Hipparcos, licenze e avvisi. |
| Calcoli e cache sul sito live | PASS | Edge e Firefox hanno verificato 15 casi e 27 collegamenti o asset ciascuno, senza errori della console o di rete diversi dalle normali cancellazioni durante la navigazione. Dopo aver riaperto entrambi i browser, Stars ha riutilizzato il catalogo senza riscaricarlo e ha calcolato anche offline dopo il caricamento. |
| ZIP pubblico invariato | PASS | Scaricato prima e dopo l’aggiornamento. I due file coincidono byte per byte. |

## Limiti della verifica

- **NOT EXECUTED** Safari e dispositivi mobili fisici. Le verifiche mobile sono state eseguite in emulazione.
- La stima relativa alle osservazioni lunari di Sondrio rimane basata su tempi ricostruiti. La verifica riguarda la presentazione del dato e la riproducibilità dei calcoli, mentre la validazione della riduzione topografica completa resta aperta.

## File del commit editoriale

- Testi e interfaccia Web: `website/src/components/Shell.astro`, `website/src/content/site.js`, `website/src/pages/index.astro`, `website/src/pages/calculators/[mode].astro`, `website/src/pages/lunar-limb-correction/index.astro`, `website/src/pages/references/index.astro`, `website/src/scripts/calculator.js`.
- Grafico: `docs/plot_lunar_limb.py` e `website/public/figures/lunar-limb-offset.png`.
- Distribuzione desktop: `data/prepare.py` verifica e copia `desktop/astronomical-azimuth-desktop.zip`, la copia esatta del download precedente. Lo SHA-256 approvato è `87a38bdbfd23b94c09023fee93bb68ead5f0214f603485280d9f5eb04d644c62`.
- Verifiche e documentazione: `tests/browser.mjs`, `PROJECT_STATUS.md`, `CHANGELOG.md` e questo rapporto.
- Correzione del primo deploy: `website/src/styles/site.css` permette al marchio di andare a capo su schermi stretti. Con il font di fallback, il problema rilevato dalla CI portava la pagina a 351 px in un viewport di 320 px. La correzione la riporta a 320 px. [Prima verifica CI](https://github.com/GeoLuig/astronomical-azimuth/actions/runs/48384617049).
