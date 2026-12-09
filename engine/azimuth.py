"""Topocentric horizontal coordinates using the method of Barazzetti (2025).

Primary reference: https://doi.org/10.3390/s25061871
See docs/SCIENTIFIC_VALIDATION.md for revisions to the original applications.
"""

from datetime import datetime
from functools import cached_property, lru_cache
import gzip
from math import asin, atan, cos, copysign, degrees, isfinite, radians
from pathlib import Path
import re

from skyfield import almanac
from skyfield.api import Star, load, load_file, wgs84

PLANETS = {'Venus': 'venus', 'Mars': 'mars', 'Jupiter': 'jupiter barycenter',
           'Saturn': 'saturn barycenter', 'Moon': 'moon'}
MOON_RADIUS_KM = 1738.1
UTC_FORMAT = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?')


def finite(value, label):
    try:
        value = float(value)
    except (ValueError, TypeError, OverflowError) as error:
        raise ValueError(f'{label} must be a finite number.') from error
    if not isfinite(value):
        raise ValueError(f'{label} must be a finite number.')
    return value


def dms_coordinate(parts, axis):
    """Convert unsigned DMS and a hemisphere into signed decimal degrees."""
    deg, minute, sec, hemisphere = parts
    limit, positive, negative = (90, 'N', 'S') if axis == 'Latitude' else (180, 'E', 'W')
    deg, minute, sec = (finite(value, axis) for value in (deg, minute, sec))
    if (hemisphere not in (positive, negative) or not deg.is_integer()
            or not minute.is_integer() or not 0 <= deg <= limit
            or not 0 <= minute < 60 or not 0 <= sec < 60
            or (deg == limit and (minute or sec))):
        raise ValueError(f'{axis} requires unsigned DMS within {limit}° and {positive}/{negative}.')
    magnitude = deg + minute / 60 + sec / 3600
    return -magnitude if hemisphere == negative else magnitude


def parse_utc(value):
    if not UTC_FORMAT.fullmatch(value):
        raise ValueError('Enter an observation date and time in UTC (00–59 seconds).')
    try:
        utc = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError('Enter a valid calendar date and UTC time (00–59 seconds).') from error
    if not 1900 <= utc.year <= 2052:
        raise ValueError('Enter a UTC date between 1900 and 2052 inclusive.')
    return utc


def angle_formats(angle, *, circular=False):
    """Format signed DMS to milliarcseconds, carrying rounding across fields."""
    total = round(abs(angle) * 3_600_000)
    gon = angle * 10 / 9
    display_degrees, display_gon = round(angle, 5), round(gon, 5)
    if circular:
        total %= 360 * 3_600_000
        display_degrees %= 360
        display_gon %= 400
    degree, remainder = divmod(total, 3_600_000)
    minute, milliseconds = divmod(remainder, 60_000)
    sign = '−' if copysign(1, angle) < 0 and total else ''
    return {'degrees': angle, 'dms': f'{sign}{degree}° {minute:02d}′ {milliseconds / 1000:06.3f}″',
            'gon': gon, 'display_degrees': f'{display_degrees:.5f}', 'display_gon': f'{display_gon:.5f}'}


def lunar_offsets(altitude, distance):
    """Return the spherical radius, legacy radius and projected offset in degrees."""
    ratio = MOON_RADIUS_KM / distance
    radius = degrees(asin(ratio))
    legacy = degrees(atan(ratio))
    if abs(altitude) >= 90 - radius:
        return radius, legacy, None
    return radius, legacy, degrees(asin(min(1.0, ratio / cos(radians(altitude)))))


def limb_azimuths(azimuth, offset):
    if offset is None:
        return None, None
    return (azimuth - offset) % 360, (azimuth + offset) % 360


def moon_limbs(azimuth, altitude, distance, model):
    radius, legacy, offset = lunar_offsets(altitude, distance)
    if model == 'legacy':
        radius = offset = legacy
    return (2 * radius, *limb_azimuths(azimuth, offset))


class Engine:
    def __init__(self, data_directory):
        self.data_directory = Path(data_directory)

    @cached_property
    def ephemeris(self):
        return load_file(str(self.data_directory / 'de421.bsp'))

    @cached_property
    def timescale(self):
        return load.timescale(builtin=True)

    @cached_property
    def catalogue(self):
        with gzip.open(self.data_directory / 'hipparcos.bin', 'rt', encoding='ascii') as rows:
            return {hip: tuple(map(float, columns)) for hip, *columns in map(str.split, rows)}

    def calculate(self, request):
        mode = request['mode']
        if mode not in ('stars', 'planets', 'moon'):
            raise ValueError('Choose a calculator.')
        latitude = dms_coordinate(request['latitude'], 'Latitude')
        longitude = dms_coordinate(request['longitude'], 'Longitude')
        utc = parse_utc(request['utc'])
        elevation = finite(request.get('elevation', 0), 'Ellipsoidal height')
        if not -500 <= elevation <= 10000:
            raise ValueError('Ellipsoidal height must be between −500 and 10,000 m.')

        if mode == 'stars':
            hip = request.get('target', '')
            if not re.fullmatch(r'[0-9]{1,6}', hip) or not 1 <= int(hip) <= 120404:
                raise ValueError('Enter a positive Hipparcos catalogue number.')
            try:
                ra, dec, parallax, pm_ra, pm_dec = self.catalogue[str(int(hip))]
            except KeyError as error:
                raise ValueError('This Hipparcos entry has no complete astrometric solution in the catalogue.') from error
            target = Star(ra_hours=ra / 15, dec_degrees=dec, parallax_mas=parallax,
                          ra_mas_per_year=pm_ra, dec_mas_per_year=pm_dec,
                          epoch=1721045.0 + 1991.25 * 365.25)
        else:
            key = 'Moon' if mode == 'moon' else request.get('target')
            if key not in PLANETS:
                raise ValueError('Select a solar-system target.')
            target = self.ephemeris[PLANETS[key]]

        if mode == 'moon':
            model = request.get('model', 'projected')
            if model not in ('projected', 'legacy'):
                raise ValueError('Choose a lunar limb model.')
        else:
            temperature = finite(request.get('temperature', 20), 'Temperature')
            pressure = finite(request.get('pressure', 1010), 'Pressure')
            if not -100 <= temperature <= 100 or not 0 <= pressure <= 1200:
                raise ValueError('Use −100 to 100 °C and 0 to 1200 hPa.')

        t = self.timescale.utc(utc.year, utc.month, utc.day, utc.hour, utc.minute,
                               utc.second + utc.microsecond / 1e6)
        observer = self.ephemeris['earth'] + wgs84.latlon(latitude, longitude, elevation_m=elevation)
        apparent = observer.at(t).observe(target).apparent()
        alt, az, distance = apparent.altaz()
        altitude, azimuth = float(alt.degrees), float(az.degrees) % 360
        azimuth_defined = abs(cos(radians(altitude))) > 1e-12
        warnings = []
        if not azimuth_defined:
            warnings.append('Azimuth is undefined at the zenith or nadir.')
        if abs(latitude) == 90:
            warnings.append('At a geographic pole the entered longitude defines the reference meridian.')
        if altitude < 0:
            warnings.append('The airless centre is below the horizontal plane.')
        if mode != 'moon' and -1 <= altitude < 5 and pressure:
            warnings.append('Refraction near the horizon is sensitive to local atmospheric conditions.')
        if mode != 'moon' and altitude < -1 and pressure:
            warnings.append('Skyfield applies no atmospheric correction below −1°.')

        result = {'angles': {'azimuth': angle_formats(azimuth, circular=True) if azimuth_defined else None,
                             'altitude': angle_formats(altitude), 'zenith': angle_formats(90 - altitude)},
                  'warnings': warnings}
        if mode == 'moon':
            radius, legacy, projected = lunar_offsets(altitude, float(distance.km))
            selected_radius, selected_offset = (legacy, legacy) if model == 'legacy' else (radius, projected)
            lower, higher = limb_azimuths(azimuth, selected_offset)
            result['angles'].update(semidiameter=angle_formats(radius), diameter=angle_formats(2 * selected_radius),
                                    lower_limb=angle_formats(lower, circular=True) if azimuth_defined and lower is not None else None,
                                    higher_limb=angle_formats(higher, circular=True) if azimuth_defined and higher is not None else None)
            if projected is None:
                warnings.append('The lunar disc reaches the zenith or nadir. The spherical azimuth extrema are undefined.')
                if model == 'legacy' and azimuth_defined:
                    warnings.append('The legacy results are offsets from the centre for comparison only.')
            correction = None if projected is None else (projected - legacy) * 3600
            phase = float(almanac.moon_phase(self.ephemeris, t).degrees)
            result.update(illumination=float(almanac.fraction_illuminated(self.ephemeris, 'moon', t)) * 100,
                          phase=phase, phase_direction='Waxing' if phase < 180 else 'Waning', model=model,
                          additional_correction_arcsec=correction)
        else:
            corrected, _, _ = apparent.altaz(temperature_C=temperature, pressure_mbar=pressure)
            result['angles'].update(refracted_altitude=angle_formats(float(corrected.degrees)),
                                    refracted_zenith=angle_formats(90 - float(corrected.degrees)))
        return result


@lru_cache(maxsize=1)
def browser_engine():
    return Engine('/azimuth-data')
