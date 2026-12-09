# Architecture

## Published methodology and computational scope

Barazzetti (2025) uses astronomical observations with modern computation to determine survey orientation. The project computes topocentric positions for those observations. Total-station reduction, uncertainty simulation and local vertical deflection are discussed in the paper. These steps remain outside the calculator interfaces. [Primary paper](https://doi.org/10.3390/s25061871) · [Validation and revisions](SCIENTIFIC_VALIDATION.md).

## Components

| Directory | Responsibility |
| --- | --- |
| `website/` | Astro static pages, paper presentation, web forms, worker adapter, download and citation links. |
| `engine/` | Input validation, Skyfield calls, format conversion and lunar geometry. Independent of Tk or the browser. |
| `desktop/` | One Tkinter frontend with three application modes. It calls the engine directly. |
| `data/` | Pinned provider URLs and hashes, ignored cache, compact catalogue extraction, static inputs and desktop ZIP. |
| `tests/` | Native regressions, independent reference fixtures, desktop GUI smoke test and browser parity. |
| `source_materials/` | Original ZIPs for private local reference. |

Astro exposes a static page per tool. A form starts a module worker when submitting the first request. The worker loads Pyodide, NumPy and unmodified Skyfield-related wheels, copies the versioned inputs to Python's virtual filesystem and calls the same engine used by Tkinter. It computes locally without transmitting observation coordinates, time or target to an astronomy provider. The site uses the Pages repository base for every internal asset and route. No external fonts are loaded.

## Decisions

**Academic design.** The preferred Astro template was assessed at commit `0e90d4f36bad6ee0af330964bdf0002fe451283d`. Its static academic structure and Astro approach work well. Its README declares CC BY-SA 4.0, and the checkout includes Tailwind, React, Three.js, media, PDF and comparison demo features outside this site's scope. The project uses an original, responsive layout and credits the inspiration. MathML renders the methodological equation without a math library.

**Browser engine.** The initial minimal test loaded Pyodide 0.27.7, NumPy 2.0.2 and pure-Python Skyfield/jplephem/sgp4 wheels in Edge, then loaded authentic DE421 and calculated the airless topocentric Moon centre. At 46° N, 9° E, zero height, on 2024-08-15 at 21:00:00 UTC, the browser gave azimuth 195.12702621386626° and altitude 12.972673969505776°. Native Python agreed in azimuth, and its altitude was 12.97267396950578°. To reproduce against the production adapter, use the default Moon inputs and `python -m tests.cases` or the automated browser parity test. The browser stack reuses the native algorithm instead of maintaining a scientific JavaScript port. A JavaScript ephemeris could reduce startup size, but would require independently replacing and validating its kernels, transform, stellar catalogue handling and almanac. A remote compute API would add a service to operate and send observer data off the device. Both remain unnecessary for this prototype.

**Network and caching.** `data/prepare.py` acquires checksummed downloads and keeps them in an ignored cache. At runtime the browser verifies the same-origin NAIF kernel (~16 MiB) and reduced Hipparcos catalogue (~2.6 MiB) and retains them by SHA-256 in Cache Storage when permitted. Only Stars loads Hipparcos. Opening the page prepares the worker, checks the same-origin version manifest and reuses matching verified catalogue bytes across browser sessions. A failed storage operation still allows in-memory calculation if the network response succeeds. Stars can run offline once the page reports readiness. The Pyodide distribution still comes from a versioned CDN during initialization. The Tkinter suite works locally after preparation.

**Release.** GitHub Actions verifies changes and builds `website/dist`. The `main` deployment job requires explicit authorization through `PAGES_RELEASE_APPROVED` and the Pages environment. Deployment also relies on the documented rights decisions. The original source archives and generated datasets are ignored by Git. The project code and third-party material have distinct rights records.
