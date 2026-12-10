# Astronomical Azimuth

🌐 **[Launch the Online Astronomical Azimuth Calculators](https://geoluig.github.io/astronomical-azimuth/)**

Research website and three calculators for the topocentric azimuth and altitude of stars, selected planets and the Moon. The browser and Tkinter applications share a Python/Skyfield engine.

[Stars](https://geoluig.github.io/astronomical-azimuth/calculators/stars/) · [Planets](https://geoluig.github.io/astronomical-azimuth/calculators/planets/) · [Moon](https://geoluig.github.io/astronomical-azimuth/calculators/moon/) · [Download the Python applications](https://geoluig.github.io/astronomical-azimuth/downloads/astronomical-azimuth-desktop.zip)

## Primary scientific reference

Barazzetti, L. (2025). Revitalizing Astronomical Azimuth Determination: Integrating Modern Computing with Traditional Techniques. *Sensors*, 25(6), 1871. [https://doi.org/10.3390/s25061871](https://doi.org/10.3390/s25061871).

Cite the paper when using the scientific methodology or calculators. Record the software commit and settings when reporting results. [Copyable BibTeX](website/src/content/paper.bib). The revised input handling, browser implementation and projected lunar limb model followed the publication. [Lunar Limb Correction](https://geoluig.github.io/astronomical-azimuth/lunar-limb-correction/) · [References & Credits](https://geoluig.github.io/astronomical-azimuth/references/).

## Preview locally

Use Python 3.12 and Node.js 22.23.4 or newer with npm. From the repository root in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python data/prepare.py
npm --prefix website ci
npm --prefix website run dev
```

On macOS or Linux, use `.venv/bin/python` in the same commands. Open [http://localhost:4321/astronomical-azimuth/](http://localhost:4321/astronomical-azimuth/). First calculation needs access to the Pyodide CDN. The astronomical data are prepared and served locally. Localhost or HTTPS is required for browser checksum verification and caching.

To inspect the production output, run `npm --prefix website run build` and `npm --prefix website run preview`. Open the subpath printed by Astro. The project is configured for `/astronomical-azimuth/` on GitHub Pages.

## Use the calculators

- **Stars:** choose a suggested star or a numeric HIP identifier. Try HIP 11767 (Polaris), 46° N, 9° E, 15 August 2024 at 21:00:00 UTC. At zero ellipsoidal height, the airless altitude is about 45.71° and the azimuth about 0.81°.
- **Planets:** choose Venus, Mars, Jupiter or Saturn. The Jupiter and Saturn options use system barycentres. Try Saturn at the same time and site, with an azimuth of about 116.44°.
- **Moon:** use the same site and time to get a center azimuth of about 195.13°. The results include the topocentric distance, apparent angular semidiameter and azimuthal semidiameter, as well as both limb azimuths. The spherical projection is the single model used for the limbs. Read the lunar correction page before applying the values to instrument observations.

Enter unsigned geodetic DMS plus hemisphere and UTC date and time. Moon accepts WGS84 ellipsoidal height in both the online and desktop calculators. Stars and Planets use a height of 0 m and accept temperature and pressure. With 0 hPa, the two altitude rows coincide. The engine uses the ellipsoid normal as vertical. [Desktop installation](desktop/README.md).

## Verification

After preparing data:

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python -m tests.desktop_smoke
npm --prefix website run build
```

For browser parity, install Chromium with `npx playwright install chromium` from `website/`. Set `AZIMUTH_PYTHON` to the absolute path to the project's Python interpreter and run `npm --prefix website run test:browser` from the repository root. Set `AZIMUTH_BROWSER_CHANNEL=msedge` to use an installed Edge. Set `AZIMUTH_BROWSER=firefox` after `npx playwright install firefox` to check Firefox. The test starts its own production preview server.

The optional independent stellar check requires `astropy==7.2.0`. Install it in the same environment and run `python -m tests.stellar_reference` with that interpreter. The test uses its bundled IERS data offline. [Validation results and physical limits](docs/SCIENTIFIC_VALIDATION.md).

Run `python -m tests.original_audit` to reproduce input defects from the private original ZIP. The saved JPL Horizons fixtures can be refreshed with `python tests/horizons.py`. The five Sondrio samples reproduce the projection and code-to-code corrections. The recovered notes support a reconstructed stopwatch start at 21:06:00 CEST. The twelve-observation mean remains conditional and the full surveying reduction still needs validation.

The [complete scientific audit](docs/COMPLETE_SCIENTIFIC_AUDIT.md), [code review](docs/CODE_REVIEW.md) and [validation matrix](docs/SCIENTIFIC_VALIDATION_MATRIX.md) record findings, tests and open limits. To regenerate the chart of additional offset per limb, use `python -m docs.plot_lunar_limb` with optional Matplotlib installed. The website build uses the generated chart without an additional dependency.

The [consolidation validation](docs/CONSOLIDATION_VALIDATION.md) documents how to reproduce the 112-case comparison with the historical software, the synchronized baseline, the desktop ZIP and the browser.

## Source and release status

`source_materials/` holds the original local archives. `website/`, `engine/`, `desktop/`, `data/` and `tests/` contain the site, shared Python, desktop frontend, data preparation and validation. [Architecture](docs/ARCHITECTURE.md) · [Project status](PROJECT_STATUS.md) · [Third-party notices](THIRD_PARTY_NOTICES.md).

The original project code is licensed under [MIT](LICENSE). The desktop ZIP includes the license, source code and supporting documentation. ESA’s Hipparcos dataset uses [CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/). See the [third-party notices](THIRD_PARTY_NOTICES.md) for attribution and the terms for the ephemeris, figures and dependencies.

The Pages workflow verifies changes before deployment from `main`. Deployment uses GitHub Actions as the Pages source and the repository variable `PAGES_RELEASE_APPROVED=true`.
