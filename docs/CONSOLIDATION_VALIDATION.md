# Validazione del consolidamento

La baseline è `94e8c65ed9f4c90db1b6a1b8b9f186109399caf1`. I commit recepiti da GitHub sono `c8f3b53` (link al sito nel README), `5c0291a` (etichetta Azimuth nel browser e in Tkinter) e `94e8c65` (rimozione della Luna dal menu web dei pianeti). Il ramo locale `backup/pre-consolidamento-3c4abf4` conserva la posizione precedente alla sincronizzazione.

Il motore mantiene solo la proiezione sferica. Per raggio fisso `R = 1738,1 km`, distanza topocentrica `d` e altezza geometrica del centro `h`, il semidiametro angolare è `ρ = asin(R/d)`. Il semidiametro azimutale è `ΔA = asin(sin(ρ)/cos(h))` e le direzioni tangenti sono il centro ± `ΔA`, normalizzate a 360°. La condizione `abs(h) >= 90° − ρ` include il contatto con zenit o nadir e rende indefiniti gli estremi azimutali. Il disco è sferico e il calcolo dei lembi trascura la rifrazione differenziale e l’illuminazione del bordo. Il metodo del 2025 usava `atan(R/d)` direttamente come semidiametro azimutale. Il grafico e i test lo usano come riferimento storico. [Articolo e Figura 7](https://doi.org/10.3390/s25061871).

## Riproduzione

La [matrice](../tests/consolidation_cases.json) contiene 112 osservazioni, 49 stellari, 28 planetarie e 35 lunari. Copre inserimento manuale e selettore HIP, i quattro pianeti, siti e tempi distinti, rifrazione a pressione zero e non zero, Sondrio, Figura 7, attraversamento di 0° e dischi che comprendono una delle direzioni polari locali. I 48 casi geometrici separati confrontano gli estremi analitici con la ricerca numerica sul bordo cartesiano e includono quattro condizioni di contatto o inclusione per ciascuna distanza.

Esempi PowerShell dalla radice. Scegliere una cartella di risultati fuori dal sito. Usare l’ambiente di sviluppo per la baseline e il controllore, un ambiente con `requirements.txt` e `pandas==2.2.3` per l’originale, e un ambiente pulito installato dalle dipendenze dello ZIP per il software distribuito. Pandas serve solo al lettore originale Hipparcos. L’archivio privato originale resta in `source_materials/Azimuth.zip`. Procurarsi il file non compresso `hip_main.dat` dalla [copia CDS/VizieR I/239](https://vizier.cfa.harvard.edu/ftp/cats/I/239/hip_main.dat).

```powershell
python data/prepare.py
python -m unittest discover -s tests -v
python -m tests.desktop_smoke
npm --prefix website run build
python -m tests.consolidation $out prepare
& $originalPython -m tests.consolidation $out original $hipMainDat
```

Il confronto originale esegue le funzioni estratte dall’AST degli script forniti, con le risorse originali, senza avviare i GUI del 2025 o riscaricare il catalogo per ogni osservazione. L’archivio originale fornisce il suo DE421 e il catalogo ufficiale I/239 rimane separato dal ridotto HEASARC. Entrambi i calcoli usano Skyfield 1.54 e NumPy 2.0.2 per il confronto controllato. `Topos` usa IERS 2010 nell’originale e il motore corrente usa WGS84. I valori DMS firmati inviati alla funzione lunare storica rappresentano le stesse coordinate numeriche delle altre componenti. Per ripetere il controllo diagnostico con Skyfield 1.51, installare tale versione in un ambiente separato e scrivere l’output nella sottocartella `skyfield-1.51` della cartella dei risultati.

```powershell
$env:AZIMUTH_CASE_BASELINE = Join-Path $out 'browser-input.json'
$env:AZIMUTH_BROWSER_RESULTS = Join-Path $out 'web-local.json'
$env:AZIMUTH_PYTHON = (Get-Command python).Source
node tests/browser.mjs

$env:AZIMUTH_TEST_ORIGIN = 'https://geoluig.github.io'
$env:AZIMUTH_BROWSER_RESULTS = Join-Path $out 'web-public.json'
$env:AZIMUTH_SCREENSHOTS = '1'
node tests/browser.mjs
```

Scaricare lo ZIP dall’URL pubblico in una nuova directory, estrarlo, installare il suo `requirements.txt` in un ambiente dedicato ed eseguire `data/prepare.py --desktop-only` dalla radice estratta. Si possono fornire al preparatore gli stessi download sorgente verificati nella sua cache locale. L’esecuzione di confronto usa Python in modalità isolata, importa dal solo ZIP estratto e invoca il pulsante Tkinter per ciascuna configurazione.

```powershell
python -m tests.consolidation $out package $extractedDirectory $packagePython
python -m tests.consolidation $out report web-local.json web-public.json
```

Il controllore genera `consolidation_results.csv`, `consolidation_statistics.csv`, `consolidation_geometry.csv` e `consolidation_software.json`. Le differenze sono osservato meno corrente, circolari per azimut e fase. Media, RMS e massimo assoluto sono registrati per grandezza e componente. Il controllo browser confronta anche DMS e gon esatti, lo stato della risposta, la cache dopo il riavvio e il calcolo offline dopo il caricamento. La soglia tra implementazioni correnti è `10⁻⁵″` sugli angoli di posizione, `10⁻⁶ km` sulla distanza, `10⁻⁸` punti percentuali sull’illuminazione e `10⁻⁸°` sulla fase. Per il confronto con l’originale, `0,1″` è un obiettivo di indagine per gli angoli non modificati, con i casi eccedenti marcati `REVIEW`. Per i lembi si verifica separatamente l’effetto previsto del nuovo modello.
