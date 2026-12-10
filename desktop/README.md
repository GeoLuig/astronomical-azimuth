# Astronomical Azimuth for desktop

Run the following from the extracted archive or repository root. Use Python 3.12 with Tcl/Tk. Test Tkinter with `python -m tkinter`.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python data/prepare.py --desktop-only
.venv\Scripts\python desktop/app.py stars
```

On macOS or Linux, replace `.venv\Scripts\python` with `.venv/bin/python`. Start the other applications with `desktop/app.py planets` and `desktop/app.py moon`. Preparation downloads the required data once. The desktop applications then calculate offline.

The original software uses [MIT](../LICENSE). The Hipparcos dataset is © ESA, 1997 and uses [CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/). See the [data notices](../THIRD_PARTY_NOTICES.md#hipparcos-catalogue-license) for attribution and redistribution conditions.

Try Polaris (HIP 11767), 46° N, 9° E, 15 August 2024 at 21:00:00 UTC. Set latitude and longitude as unsigned DMS plus hemisphere. Moon accepts ellipsoidal height in metres. Stars and Planets use 0 m. The three angle columns show decimal degrees, DMS and gons. See the [validation notes](../docs/SCIENTIFIC_VALIDATION.md) for model limits.

Primary scientific reference: Barazzetti, L. (2025). Revitalizing Astronomical Azimuth Determination: Integrating Modern Computing with Traditional Techniques. *Sensors*, 25(6), 1871. [https://doi.org/10.3390/s25061871](https://doi.org/10.3390/s25061871).

The coordinate checks and spherical projection of the lunar limbs are subsequent software revisions.

For the Moon, the apparent angular semidiameter describes the size of the disk, and the azimuthal semidiameter describes the azimuth offset to each lateral tangent. At contact with the zenith or nadir, the two distinct limb azimuths and azimuthal semidiameter are undefined. The Moon output uses the airless geometry of the full disk. See the [complete scientific audit](../docs/COMPLETE_SCIENTIFIC_AUDIT.md) for survey interpretation and validation limits.
