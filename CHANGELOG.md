# Changelog

## Calculator consolidation

- Made the existing spherical projection the sole lunar limb calculation in the web and desktop applications.
- Reported the lunar topocentric distance and angular and azimuthal semidiameters separately.
- Synchronized the GitHub edits to the README, azimuth labels and four-planet menu. The shared engine also restricts planet targets to Venus, Mars, Jupiter and Saturn.
- Rebuilt the desktop download from the current sources and added a comparative matrix of 112 observations.

## Website editorial update

- Updated the navigation brand, homepage copy, calculator terminology and credits.
- Kept the Sondrio point on the chart and moved the rounded 12.4″ estimate to the numerical summary.
- Preserved the approved desktop ZIP byte-for-byte across builds.

## Initial public release

- Added the approved MIT license for the original code and included it in the desktop ZIP.
- Stars now preloads the existing reduced Hipparcos catalogue on page open and reuses it across browser sessions with checksum-based versioning.
- Verified the reduced Hipparcos records against ESA’s I/239 source and documented redistribution under CC BY-NC 3.0 IGO.

### Website and documentation

- Updated the lunar correction chart to show 0°–20° in arcseconds per limb and added the Sondrio marker recalculated from twelve reconstructed observation times.

- Limited the ellipsoidal height field to Moon in both the online and desktop calculators. Stars and Planets use 0 m.

- Widened homepage text within the existing grid, displayed the published abstract, shortened the Figure 3 credit and kept the scientific validation link in References & Credits.
- Reduced the lunar correction explanation to four sections with native MathML, a chart of the additional offset and three principal Sondrio values. Documented the recovered field notes and the reconstructed stopwatch start.

- Applied a white theme across every page, simplified the homepage and moved the original Figure 3 to the hero with CC BY attribution.
- Added the personal introduction, concise abstract, dedicated lunar correction page and References & Credits page. Preserved the publisher link, BibTeX and desktop download.
- Published a local scientific review, code review and validation matrix with separate model and field limits.

### Scientific behavior and verification

- Kept the shared Skyfield pipeline and both Moon models. Made the spherical pole-contact guard deterministic and added a meridian notice at the geographic poles.
- Reported the apparent spherical semidiameter, clearly named azimuth tangencies and the spherical-minus-legacy correction per limb in both interfaces.
- Added a Cartesian optimization cross-check, five Sondrio regressions, expanded Horizons checks and a bracketed Bennett check. Recorded the quoted twelve-sighting estimate separately.

### Initial implementation

- Added the initial Astro research website, publication citation and references, three browser calculators and a revised desktop bundle.
- Unified calculations in a shared Skyfield engine and added validated hemispheres, strict UTC, ellipsoidal height and corrected DMS formatting.
- Introduced a projected spherical lunar limb option while retaining the legacy offset approximation.
- Verified the supplied JPL SSD kernel against the official download and verified segment equivalence with the unmodified NAIF distribution. Added SHA-256 verification and persistent browser caching for the NAIF kernel.
- Added Horizons and stellar comparisons, native unit tests, Tkinter smoke tests and native-to-browser parity tests. Prepared a gated GitHub Pages workflow.
- Recorded the project license and Hipparcos redistribution decisions pending public release.
