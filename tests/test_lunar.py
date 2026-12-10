import json
from datetime import datetime, timedelta
from math import asin, atan, atan2, cos, degrees, pi, radians, sin
from pathlib import Path
import unittest

from skyfield.api import Topos, iers2010, wgs84

from engine.azimuth import MOON_RADIUS_KM, dms_coordinate, limb_azimuths, lunar_offsets
from tests.cases import ENGINE, HORIZONS, horizon_observation
from tests.test_engine import residual

ROOT = Path(__file__).resolve().parents[1]
SONDRIO = json.loads((ROOT / 'website/src/content/sondrio.json').read_text(encoding='utf-8'))


def azimuth_by_disk_search(altitude, distance):
    """Numerically maximize azimuth on the small circle in a local Cartesian frame."""
    h = radians(altitude)
    rho = asin(MOON_RADIUS_KM / distance)

    def azimuth(parameter):
        # Center vector points north. The two basis vectors point east and up the center meridian.
        east = sin(rho) * sin(parameter)
        north = cos(rho) * cos(h) - sin(rho) * sin(h) * cos(parameter)
        return atan2(east, north)

    left, right = 0, pi
    for _ in range(90):
        a = (2 * left + right) / 3
        b = (left + 2 * right) / 3
        if azimuth(a) < azimuth(b):
            left = a
        else:
            right = b
    return degrees(azimuth((left + right) / 2))


class LunarAuditTests(unittest.TestCase):
    def test_sondrio_legacy_ellipsoid_difference(self):
        latitude = dms_coordinate(SONDRIO['latitude'], 'Latitude')
        longitude = dms_coordinate(SONDRIO['longitude'], 'Longitude')
        legacy = Topos(latitude_degrees=latitude, longitude_degrees=longitude)
        current = wgs84.latlon(latitude, longitude)
        self.assertIs(legacy.model, iers2010)
        ephemeris = ENGINE.ephemeris
        t = ENGINE.timescale.utc(2024, 8, 9, 19, 30)
        alt_legacy, az_legacy, _ = (ephemeris['earth'] + legacy).at(t).observe(ephemeris['moon']).apparent().altaz()
        alt_current, az_current, _ = (ephemeris['earth'] + current).at(t).observe(ephemeris['moon']).apparent().altaz()
        self.assertAlmostEqual(residual(az_current.degrees, az_legacy.degrees), -0.000026911, places=7)
        self.assertAlmostEqual(residual(alt_current.degrees, alt_legacy.degrees), -0.000217886, places=7)

    def test_cartesian_tangency_and_north_wrap(self):
        for distance in (356500, 384400, 406700):
            for altitude in (0, 5, 10, 20, 30, 45, 60, 75, 85, 89.7, -70, -89.7):
                with self.subTest(altitude=altitude, distance=distance):
                    _, offset = lunar_offsets(altitude, distance)
                    lower, higher = limb_azimuths(359.99, offset)
                    independent = azimuth_by_disk_search(altitude, distance)
                    self.assertAlmostEqual(independent, (higher - 359.99) % 360, places=10)
                    self.assertAlmostEqual(independent, (359.99 - lower) % 360, places=10)

    def test_pole_contact_and_horizon(self):
        distance = 384400
        radius, projected = lunar_offsets(0, distance)
        self.assertAlmostEqual(radius, projected, places=14)
        for pole in (-1, 1):
            self.assertIsNone(lunar_offsets(pole * (90 - radius), distance)[1])
            self.assertIsNotNone(lunar_offsets(pole * (90 - radius - 1e-8), distance)[1])
            self.assertIsNone(lunar_offsets(pole * (90 - radius + 1e-8), distance)[1])
            self.assertIsNone(lunar_offsets(pole * 90, distance)[1])

    def test_sondrio_five_epochs_and_legacy_comparison(self):
        for row in SONDRIO['samples']:
            local = datetime.fromisoformat(f"{SONDRIO['date']}T{row['local']}")
            utc = (local - timedelta(hours=SONDRIO['utc_offset_hours'])).isoformat()
            with self.subTest(utc=utc):
                request = {'mode': 'moon', 'latitude': SONDRIO['latitude'], 'longitude': SONDRIO['longitude'],
                           'utc': utc, 'elevation': SONDRIO['height_m']}
                result = ENGINE.calculate(request)
                angles = result['angles']
                original_radius = degrees(atan(MOON_RADIUS_KM / result['distance_km']))
                offset = angles['azimuthal_semidiameter']['degrees']
                self.assertAlmostEqual((offset - original_radius) * 3600, row['legacy_delta_arcsec'], places=5)
                self.assertAlmostEqual(angles['semidiameter']['degrees'] * 2, angles['diameter']['degrees'])
                geometric_delta = residual(angles['higher_limb']['degrees'], angles['azimuth']['degrees'])
                geometric_delta -= angles['semidiameter']['degrees'] * 3600
                self.assertAlmostEqual(geometric_delta, row['reported_arcsec'], delta=0.001)
                self.assertAlmostEqual(residual(angles['higher_limb']['degrees'], angles['azimuth']['degrees']),
                                       offset * 3600, places=8)

    def test_horizons_lunar_size(self):
        for case in HORIZONS:
            if case['target'] == 'Moon':
                with self.subTest(utc=case['utc']):
                    result = ENGINE.calculate(horizon_observation(case))
                    difference = result['angles']['diameter']['degrees'] * 3600 - case['diameter_arcsec']
                    # Horizons' full equatorial width and the fixed spherical radius are different models.
                    self.assertLess(abs(difference), 2)

    def test_horizons_geocentric_illumination(self):
        references = json.loads(Path(__file__).with_name('horizons_illumination.json').read_text(encoding='utf-8'))
        for row, direction in zip(references, ('Waxing', 'Waning'), strict=True):
            request = {'mode': 'moon', 'latitude': [46, 0, 0, 'N'], 'longitude': [9, 0, 0, 'E'], 'utc': row['utc']}
            result = ENGINE.calculate(request)
            self.assertEqual(result['phase_direction'], direction)
            self.assertAlmostEqual(result['illumination'], row['illumination_percent'], delta=.02)
            self.assertEqual(ENGINE.calculate({**request, 'latitude': [46, 0, 0, 'S']})['illumination'], result['illumination'])


if __name__ == '__main__':
    unittest.main()
