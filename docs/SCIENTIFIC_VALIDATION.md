# Scientific validation

Primary scientific reference: Barazzetti, L. (2025). Revitalizing Astronomical Azimuth Determination: Integrating Modern Computing with Traditional Techniques. *Sensors*, 25(6), 1871. [https://doi.org/10.3390/s25061871](https://doi.org/10.3390/s25061871).

See the [complete scientific audit](COMPLETE_SCIENTIFIC_AUDIT.md), [code review](CODE_REVIEW.md) and [validation matrix](SCIENTIFIC_VALIDATION_MATRIX.md) for issue-by-issue sources, severity and status.

## Audit and software revisions

The original `Az_alt3.py`, `planet1.py`, and `Moon5.py` use Tkinter, Skyfield and DE421. Stars uses the Hipparcos main catalogue and Skyfield’s Pandas loader. Planets selects Venus, Mars, Jupiter and Saturn, with the Moon as a centre-only option. Stars and Planets use zero-altitude `Topos` observers and show apparent airless and refracted results, zenith distance and azimuth in degrees, DMS and gons. Under Skyfield 1.54, deprecated `Topos` uses the IERS 2010 ellipsoid. The revised engine explicitly uses WGS84. Moon accepts observer height and uses the airless apparent Moon centre and topocentric distance to estimate diameter and limb azimuths. Phase and illumination are geocentric, as computed by Skyfield’s almanac. The original source archives contain three application scripts. The paper’s uncertainty simulations and surveying reductions are separate from the supplied applications.

- **Observer coordinates.** Adding minutes and seconds to negative degrees in all original apps moved western and southern positions toward zero. Unsigned DMS plus hemisphere now signs the entire magnitude, including coordinates between −1° and 0°. Checks enforce coordinate limits, whole degrees and minutes, and seconds below 60. All three applications now expose WGS84 ellipsoidal height, defaulting to zero.
- **Output units.** The original signed-component DMS output could put negative signs on minutes and seconds. The revision rounds the absolute angle in integer milliarcseconds, carries overflows and emits one sign. Internally angles remain floating point. Decimal degrees, DMS and gons are presentation formats.
- **UTC and azimuth.** Inputs are already UTC. The engine validates civil calendar and ordinary seconds, then passes UTC directly to Skyfield’s timescale. Skyfield handles UT1 via its bundled data. WGS84 horizontal coordinates and clockwise azimuth from north preserve the original Skyfield convention. The exact zenith and nadir have undefined azimuth. The engine continues to use `observe().apparent().altaz()` with Skyfield’s orientation transforms. The printed spherical relation in §2.1 is contextual and was not the code path in the supplied programs.
- **Refraction.** The original Skyfield refraction call is preserved for Stars and Planets. Pressure is in hPa (numerically equal to mbar); temperature is in °C. Skyfield iterates a Bennett-type formula to estimate refracted altitude. The correction leaves azimuth unchanged. Its elementary correction is zero outside −1° to 89.9° apparent altitude. Airless altitude and refraction are shown separately. Refraction, local horizon obstructions and visibility are physical limitations. Differences near the horizon due to a real atmospheric temperature gradient, humidity, or terrain are not established by numerical tests.
- **Lunar limbs.** A new spherical projection handles the increase in azimuth span with elevation. For spherical radius \(R = 1738.1\,\mathrm{km}\), distance \(d\), and airless altitude \(h\), the angular radius is \(\rho=\arcsin(R/d)\), from the tangent ray. At extrema of azimuth the distance from the centre ray to the vertical plane through the limb is \(\arcsin(\cos h\sin|\Delta A|)\). Equating this to \(\rho\) gives \(\Delta A=\arcsin(\sin\rho/\cos h)\). When the disc reaches the zenith or nadir, two distinct azimuth extrema are undefined. The 2025 software used \(\arctan(R/d)\) as an angular radius and applied the centre ± radius offset directly in azimuth. Direction labels refer to offsets in azimuth and remain meaningful around north. The current calculation uses a full spherical disc. Lunar topography, libration-dependent apparent size, differential refraction and whether the extreme limb is illuminated require additional modelling. The spherical projection is the sole current calculation and a revision subsequent to the paper.
- **Data loading.** The original programs reopen DE421 on each calculation and reload the star table for each stellar result. The revised engine caches timescale, kernel and catalogue in a long-lived instance. The HEASARC transcription supplies ICRS J1991.25 data and uses Skyfield’s original epoch expression and units. Entries without full astrometric fields are reported explicitly. The exact NAIF DE421 segment contents were compared with the supplied SSD copy. Both UIs use the shared engine.

The consolidated calculator retains the spherical projection and the pole-contact guard `abs(h) >= 90° − ρ`. It reports the angular and azimuthal semidiameters and topocentric distance separately. The historical approximation is used only in validation and the explanatory graph. At geographic poles it identifies the chosen reference meridian. These are boundary handling and reporting changes. The WGS84 observer, stellar astrometry, DE421 targets, refraction and geocentric phase computation are preserved.

Atmospheric and surveying effects, Earth orientation model differences, local vertical deflection, target collimation and timing errors must be considered separately from implementation agreement. The 2025 article’s ±1–2″ field result describes its reported favorable conditions.

## Measured results

### Native Python and independent references

Before the consolidation, sixteen automated Python tests passed on CPython 3.12.14, Skyfield 1.54 and NumPy 2.0.2. They check N/S and E/W sign handling, DMS carry, date limits, bad inputs, the geographic poles, near- and below-horizon cases, a bracketed Bennett refraction solution, legacy and projected lunar geometry, Sondrio and independent solar-system comparisons. A separate Tkinter test invoked the Calculate button in each application and checked valid results and an invalid-coordinate message. `python -m tests.original_audit` reproduced the signed DMS mistakes and permissive original input validation from the private archive.

Eleven Horizons cases use apparent airless topocentric coordinates, observer quantity 4, with UTC and geodetic coordinates. Jupiter and Saturn use system barycenters in the main comparison. Additional matched Horizons queries quantify the differences from planetary centers. Signed residuals are Skyfield minus Horizons. Exact coordinates and query URLs are recorded in [tests/horizons.json](../tests/horizons.json), [center comparisons](../tests/horizons_centers.json) and [geocentric illumination](../tests/horizons_illumination.json). Reproduce the reference download with `python tests/horizons.py`. The routine tests use the saved fixtures offline.

| Target | UTC | Azimuth residual (arcsec) | Altitude residual (arcsec) |
| --- | --- | ---: | ---: |
| Moon | 2024-08-15 21:00 | −0.4350 | +0.0905 |
| Saturn | 2024-08-15 21:00 | −0.3956 | −0.3085 |
| Mars | 2024-12-01 04:30 | +0.0270 | −0.0298 |
| Venus | 2025-01-02 03:00 | +0.0104 | +0.0149 |
| Jupiter | 2025-02-20 05:00 | +0.0439 | −0.0966 |
| Moon | 2024-03-24 11:10 | +0.1925 | −0.1188 |
| Moon, Sondrio | 2024-08-09 19:00 | −0.4050 | +0.3090 |
| Moon, Sondrio | 2024-08-09 19:15 | −0.3943 | +0.3167 |
| Moon, Sondrio | 2024-08-09 19:30 | −0.3849 | +0.3234 |
| Moon, Sondrio | 2024-08-09 19:45 | −0.3768 | +0.3292 |
| Moon, Sondrio | 2024-08-09 20:00 | −0.3701 | +0.3342 |

Across these eleven positions, maximum absolute residuals were **0.435″ in azimuth** and **0.334″ in altitude**. The seven lunar diameters differed by **0.714–0.762″** under the two models. The two geocentric illuminated fraction comparisons differed by at most **0.00393 percentage points**. The Cartesian rim optimization confirmed both spherical azimuth extrema at altitudes between −70° and 85°, including a disk crossing north.

Three stellar reductions were compared with Astropy 7.2.0/ERFA using its offline IERS table. The comparison holds the input astrometry fixed, with independently evaluated proper motion, Earth orientation and airless horizontal transforms. Maximum absolute differences were **0.699″ in azimuth** and **0.271″ in altitude**. This compares implementations and Earth-orientation inputs. It does not measure observational uncertainty or independently certify the underlying star catalogue.

### Static site and browser parity

Before the consolidation, Edge 158 and Playwright Firefox 146 each ran 15 observations via the production forms and worker, including fractional seconds, both lunar models, Sondrio, custom HIP input and negative-altitude cases. The maximum absolute difference in an unrounded reported angle versus native Python was **3.07 × 10⁻¹⁰ arcsec**. This measures floating-point agreement under identical inputs. Tests checked phase, illumination and the additional correction, formatted angle rows, the citation and ZIP download, invalid coordinates, all internal HTML links and images and white responsive layouts at 320, 650 and 1440 px, including with a system dark preference. Each browser context made one kernel request across calculator pages and zero NASA requests during calculation.

## Sondrio reconstruction limits

At the supplied coordinates and assumed zero ellipsoidal height, the five epochs agree with the reported projection-only corrections within 0.001″. The delta from the original Python code is about 0.008″ larger because the original used `atan(R/d)` in place of the spherical `asin(R/d)`. The recovered field notes include the twelve stopwatch readings and original horizontal-circle readings. They strongly support a reconstructed start at 21:06:00 CEST. The five-epoch regression checks the geometry at selected times. The 12.42″ mean remains an estimate, and the full surveying reduction still needs reproduction and validation. Applying the estimated mean to the published −28.4″ gives approximately −16.0″ under the stated timing and limb assumptions. The published value remains −28.4″. [Case inputs and values](../website/src/content/sondrio.json).

For the chart marker, Skyfield and DE421 were evaluated at each of the twelve unshifted reconstructed epochs with WGS84 and airless topocentric geometry. The means are 9.527742° for center altitude, 403,914.26 km for distance and 12.431951″ for the spherical offset minus the original `Moon5.py` semidiameter. The mean spherical-minus-original semidiameter difference is 0.008218″. The illustrative curve uses 404,000 km at each altitude from 0° to 20° and compares both models at the same topocentric distance. The chart can be regenerated with `python -m docs.plot_lunar_limb`. An authorized holder of the private timing-scenarios CSV can add `--timing-csv PATH` to verify the marker before rendering.

Verification covers sample epochs and an airless spherical limb. Real refraction observations, high-precision lunar limb shapes, Safari and physical mobile devices remain outside this run.
