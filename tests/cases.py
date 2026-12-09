import json
import sys
from pathlib import Path

from engine.azimuth import Engine

DATA = Path(__file__).resolve().parents[1] / 'website/public/runtime'
ENGINE = Engine(DATA)
HORIZONS = json.loads(Path(__file__).with_name('horizons.json').read_text(encoding='utf-8'))


def dms(value, positive, negative):
    degrees, remainder = divmod(round(abs(value) * 3600, 7), 3600)
    minutes, seconds = divmod(remainder, 60)
    return [degrees, minutes, seconds, positive if value >= 0 else negative]


def observation(mode, target, lat, lon, utc, **options):
    return {'mode': mode, 'target': target, 'latitude': dms(lat, 'N', 'S'), 'longitude': dms(lon, 'E', 'W'),
            'utc': utc, 'elevation': 0, 'temperature': 20, 'pressure': 1010, **options}


def horizon_observation(record):
    target = record['target']
    mode = 'moon' if target == 'Moon' else 'planets'
    return observation(mode, target, record['latitude'], record['longitude'], record['utc'],
                       elevation=1000 * record['height_km'])


STARS = (
    observation('stars', '11767', 46, 9, '2024-08-15T21:00:00'),
    observation('stars', '30438', -33.5, -70.75, '2024-12-01T04:30:00.250', elevation=500),
    observation('stars', '11767', -33.5, 151.25, '2025-01-02T03:00:00', pressure=0),
)


if __name__ == '__main__':
    references = [None] * len(STARS)
    browser_stars = [{**case, 'elevation': 0} for case in STARS]
    if '--independent-stars' in sys.argv:
        from tests.stellar_reference import reference_angles

        references = [reference_angles(case) for case in browser_stars]
    cases = list(zip(browser_stars, references, strict=True))
    for record in HORIZONS:
        case = horizon_observation(record)
        reference = {angle: record[angle] for angle in ('azimuth', 'altitude')}
        if case['mode'] == 'planets' and case['elevation'] != 0:
            case = {**case, 'elevation': 0}
            reference = None
        cases.append((case, reference))
    cases.append(({**cases[len(STARS)][0], 'model': 'legacy'}, cases[len(STARS)][1]))
    print(json.dumps([{'request': case, 'expected': ENGINE.calculate(case), 'reference': reference}
                      for case, reference in cases], ensure_ascii=True))
