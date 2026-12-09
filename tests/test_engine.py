import math
import json
from pathlib import Path
import unittest

from engine.azimuth import PLANETS, angle_formats, dms_coordinate, moon_limbs, parse_utc
from tests.cases import ENGINE, HORIZONS, STARS, horizon_observation, observation


def residual(actual, reference):
    return ((actual - reference + 180) % 360 - 180) * 3600


class ScientificTests(unittest.TestCase):
    def test_hemispheres_and_boundaries(self):
        self.assertAlmostEqual(dms_coordinate([0, 30, 0, 'W'], 'Longitude'), -0.5)
        self.assertAlmostEqual(dms_coordinate([33, 30, 30, 'S'], 'Latitude'), -33.5083333333)
        self.assertEqual(dms_coordinate([180, 0, 0, 'E'], 'Longitude'), 180)
        self.assertEqual(dms_coordinate([90, 0, 0, 'S'], 'Latitude'), -90)
        for value in ([90, 0, 1, 'N'], [1, 60, 0, 'S'], [-1, 1, 0, 'N'], [1.5, 0, 0, 'S'],
                      [1, 0, float('nan'), 'N'], [1, 0, 60, 'N'], [1, 0, 0, 'E']):
            with self.subTest(value=value), self.assertRaises(ValueError):
                dms_coordinate(value, 'Latitude')

    def test_signed_dms_rounding(self):
        self.assertEqual(angle_formats(-0.5)['dms'], '−0° 30′ 00.000″')
        self.assertEqual(angle_formats(2 - 1e-10)['dms'], '2° 00′ 00.000″')
        self.assertEqual(angle_formats(180)['gon'], 200)
        wrapped = angle_formats(360 - 1e-10, circular=True)
        self.assertEqual(wrapped['dms'], '0° 00′ 00.000″')
        self.assertEqual(wrapped['display_degrees'], '0.00000')
        self.assertEqual(wrapped['display_gon'], '0.00000')

    def test_utc_and_kernel_boundaries(self):
        for value in ('2025-02-29T12:00', '2024-01-01T24:00', '2024-01-01T00:00+01:00',
                      '2016-12-31T23:59:60', '1899-12-31T23:59', '2053-01-01T00:00'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_utc(value)
        self.assertEqual(parse_utc('2024-02-29T03:00:00.250').microsecond, 250000)
        for date in ('1900-01-01T00:00', '2052-12-31T23:59:59'):
            self.assertIsNotNone(ENGINE.calculate({**STARS[0], 'utc': date})['angles']['azimuth'])

    def test_bad_values_and_unknown_targets(self):
        for value in ({'temperature': -273}, {'pressure': -1}, {'elevation': float('inf')},
                      {'target': '1000000'}, {'target': '421'}, {'mode': 'sun'},
                      {'mode': 'planets', 'target': 'Earth'}, {'mode': 'moon', 'model': 'other'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ENGINE.calculate({**STARS[0], **value})

    def test_refraction_and_below_horizon(self):
        above = ENGINE.calculate(STARS[0])['angles']
        self.assertGreater(above['refracted_altitude']['degrees'], above['altitude']['degrees'])
        below = ENGINE.calculate({**STARS[2], 'pressure': 1010})
        self.assertLess(below['angles']['altitude']['degrees'], -1)
        self.assertEqual(below['angles']['altitude'], below['angles']['refracted_altitude'])
        self.assertGreaterEqual(len(below['warnings']), 2)
        near = observation('stars', '11767', 0, 0, '2024-08-15T21:00:00')
        horizon = ENGINE.calculate(near)
        self.assertLess(abs(horizon['angles']['altitude']['degrees']), 1)
        self.assertTrue(any('near the horizon' in warning for warning in horizon['warnings']))
        self.assertEqual(ENGINE.calculate({**near, 'pressure': 0})['angles']['azimuth'], horizon['angles']['azimuth'])

    def test_projected_and_legacy_limb(self):
        diameter, lower, higher = moon_limbs(0, 60, 384400, 'projected')
        offset = higher
        self.assertGreater(offset, diameter / 2)
        self.assertAlmostEqual(lower + higher, 360)
        # The distance from the centre ray to the vertical plane at the extremum equals the angular radius.
        self.assertAlmostEqual(math.cos(math.radians(60)) * math.sin(math.radians(offset)),
                               math.sin(math.radians(diameter / 2)), places=14)
        self.assertEqual(moon_limbs(0, 89.99, 384400, 'projected')[1:], (None, None))
        self.assertEqual(moon_limbs(0, -89.99, 384400, 'projected')[1:], (None, None))
        legacy_diameter, legacy_lower, legacy_higher = moon_limbs(0, 60, 384400, 'legacy')
        self.assertAlmostEqual(legacy_higher, legacy_diameter / 2)
        self.assertAlmostEqual(legacy_lower + legacy_higher, 360)

    def test_independent_horizons(self):
        for case in HORIZONS:
            with self.subTest(target=case['target'], utc=case['utc']):
                result = ENGINE.calculate(horizon_observation(case))['angles']
                for angle in ('azimuth', 'altitude'):
                    error = residual(result[angle]['degrees'], case[angle])
                    self.assertLess(abs(error), 1.5, f'{angle} residual {error:.6f} arcsec')

    def test_geographic_pole_reference_meridian(self):
        north = ENGINE.calculate(observation('stars', '11767', 90, 0, '2024-08-15T21:00:00'))
        turned = ENGINE.calculate(observation('stars', '11767', 90, 30, '2024-08-15T21:00:00'))
        self.assertAlmostEqual(north['angles']['altitude']['degrees'], turned['angles']['altitude']['degrees'])
        self.assertAlmostEqual(abs(residual(north['angles']['azimuth']['degrees'], turned['angles']['azimuth']['degrees'])), 108000)
        self.assertTrue(any('reference meridian' in warning for warning in north['warnings']))

    def test_refraction_against_bracketed_bennett_solution(self):
        # Solve the apparent-altitude equation independently by bisection above the cutoff.
        cases = (STARS[0], observation('stars', '11767', 0, 0, '2024-08-15T21:00:00'),
                 observation('planets', 'Mars', -33.5, -70.75, '2024-12-01T04:30:00', temperature=5, pressure=850))
        for request in cases:
            angles = ENGINE.calculate(request)['angles']
            airless = angles['altitude']['degrees']
            low, high = max(-1, airless), airless + 1
            for _ in range(55):
                mid = (low + high) / 2
                refraction = .016667 * .28 * request['pressure'] / (request['temperature'] + 273)
                refraction /= math.tan(math.radians(mid + 7.31 / (mid + 4.4)))
                if mid - refraction < airless:
                    low = mid
                else:
                    high = mid
            self.assertAlmostEqual(angles['refracted_altitude']['degrees'], (low + high) / 2, delta=3e-5)

    def test_giant_planet_target_selection(self):
        centers = json.loads(Path(__file__).with_name('horizons_centers.json').read_text(encoding='utf-8'))
        for center in centers:
            barycenter = next(record for record in HORIZONS if record['target'] == center['target'])
            target = ENGINE.ephemeris[PLANETS[center['target']]]
            self.assertEqual(target.target, {'Jupiter': 5, 'Saturn': 6}[center['target']])
            self.assertNotEqual(center['azimuth'], barycenter['azimuth'])
            self.assertLess(abs(residual(center['azimuth'], barycenter['azimuth'])), .1)


if __name__ == '__main__':
    unittest.main()
