# Astronomical Azimuth maintainer instructions

- Use `source_materials/` as a read-only local reference. Preserve the existing Git repository. The ignore rules exclude source archives, manuscript material in the archive and generated data and builds.
- Scientific descriptions derive from Luigi Barazzetti, *Sensors* 25(6), 1871 (2025), DOI `10.3390/s25061871`, and the supplied LaTeX. Attribute subsequent software revisions explicitly. See `docs/SCIENTIFIC_VALIDATION.md`.
- Keep `engine/azimuth.py` authoritative for browser and native numerical results. Use the same verified DE421 kernel, UTC convention, WGS84 inputs and angle formats. Update the independent comparisons and browser parity checks when changing calculations.
- Read `THIRD_PARTY_NOTICES.md` before adding code, images or data that will be redistributed. Ask the author to approve any project license. Keep deployment gated until the author authorizes it and the listed rights questions are resolved.
- Before release, prepare data, run Python tests, build Astro and run the production browser checks. `README.md` documents commands. Record changes in `CHANGELOG.md` and the current condition in `PROJECT_STATUS.md`.
