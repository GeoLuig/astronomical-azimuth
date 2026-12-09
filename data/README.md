# Astronomical data

Run `python data/prepare.py` from the repository root. Preparation verifies fixed SHA-256 checksums, caches the provider downloads in `.cache/astronomy/`, and prepares an ignored same-origin `website/public/runtime/` directory. `--desktop-only` prepares only the astronomical data. The browser requests the ephemeris from the site and verifies it before opening it. Cache Storage retains the verified file across visits when available. The desktop applications reuse the local files and require no network after preparation.

## NASA/JPL DE421

- Version and source: DE421 planetary and lunar ephemeris, original [NASA/JPL NAIF SPK kernel](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/a_old_versions/de421.bsp), 16,790,528 bytes.
- Served SHA-256: `08b20db2ae22488650641c5a9033e5bfda4b1c4b440cfeaf20f621cfa18ecdb3`.
- Supplied and [official JPL SSD](https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de421.bsp) SHA-256: `a20a7139da04cbc462454634918e9a9ca69127044e2cc9d4f9c16e238d2deedc`, 16,788,480 bytes. The two distributions carry identical SPK segment data. NAIF’s copy includes additional producer comments. Preparation copies the NAIF binary directly without altering it. The supplied archive is untouched.
- Coverage: JD 2414864.5 through JD 2471184.5 TDB, 1899-07-29 00:00 through 2053-10-09 00:00 in TDB. The interface accepts full UTC years 1900–2052, leaving margin for time-scale conversion and light time. Date acceptance alone does not establish arcsecond accuracy over that interval.
- Redistribution: the unmodified copy is covered by NASA/JPL’s [NAIF SPICE kernel redistribution rules](https://naif.jpl.nasa.gov/naif/rules.html), independently of any project source-code license. The separate [DE421 technical report](https://ipnpr.jpl.nasa.gov/progress_report/42-178/178C.html) provides its scientific citation.

## ESA Hipparcos

The reduced catalogue derives from © ESA, 1997, *The Hipparcos and Tycho Catalogues*, ESA SP-1200, [CDS/VizieR I/239](https://cdsarc.cds.unistra.fr/viz-bin/Cat?cat=I%2F239), through the [NASA/GSFC HEASARC transcription](https://heasarc.gsfc.nasa.gov/W3Browse/catalog/hipparcos.html#provenance). The build keeps HIP identifier, J1991.25 ICRS right ascension and declination, parallax and both proper motions for complete entries, then compresses the table. The dataset is licensed under [CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/).

Opening Stars automatically prepares the runtime and checks a small same-origin SHA-256 manifest. The browser reuses the catalogue from Cache Storage across browser sessions while that version verifies. A version change or corrupt entry requires downloading the current binary from the same site. Planets and Moon do not load Hipparcos. Once Stars reports that it is ready, calculations can run with the loaded assets after the network goes offline. The Python engine reads the same local `hipparcos.bin` format.
