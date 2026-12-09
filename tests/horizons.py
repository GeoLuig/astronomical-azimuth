"""Regenerate the independent JPL Horizons test fixture via its observer API."""

from datetime import datetime, timedelta
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

CASES = (
    ('Moon', 301, 46, 9, 0, '2024-08-15T21:00:00'),
    ('Saturn', 6, 46, 9, 0, '2024-08-15T21:00:00'),
    ('Mars', 499, -33.5, -70.75, 0.5, '2024-12-01T04:30:00'),
    ('Venus', 299, -33.5, -70.75, 0, '2025-01-02T03:00:00'),
    ('Jupiter', 5, 35, -105.5, 1.5, '2025-02-20T05:00:00'),
    ('Moon', 301, -34, 151.25, 0, '2024-03-24T11:10:00'),
    *(('Moon', 301, 46 + 10/60 + 15.89/3600, 9 + 53/60 + 5.51/3600, 0, f'2024-08-09T{time}:00')
      for time in ('19:00', '19:15', '19:30', '19:45', '20:00')),
)
CENTER_CASES = (
    ('Saturn', 699, 46, 9, 0, '2024-08-15T21:00:00'),
    ('Jupiter', 599, 35, -105.5, 1.5, '2025-02-20T05:00:00'),
)
ILLUMINATION_TIMES = ('2024-08-15T21:00:00', '2024-08-20T21:00:00')


def reference(target, command, lat, lon, km, utc):
    date = datetime.fromisoformat(utc)
    query = dict(COMMAND=command, EPHEM_TYPE='OBSERVER', CENTER='coord@399', COORD_TYPE='GEODETIC',
                 SITE_COORD=f'{lon % 360},{lat},{km}', START_TIME=str(date), STOP_TIME=str(date + timedelta(minutes=1)),
                 STEP_SIZE='1 min', QUANTITIES='4,13' if command == 301 else 4, APPARENT='AIRLESS', EXTRA_PREC='YES', CSV_FORMAT='YES',
                 ELEV_CUT=-90, TIME_DIGITS='SECONDS')
    columns, url = horizons_row(query)
    azimuth, altitude = map(float, columns[3:5])
    result = dict(target=target, latitude=lat, longitude=lon, height_km=km, utc=utc,
                  azimuth=azimuth, altitude=altitude, source=url)
    if command == 301:
        result['diameter_arcsec'] = float(columns[5])
    return result


def horizons_row(query):
    url = 'https://ssd.jpl.nasa.gov/api/horizons.api?' + urlencode(
        {'format': 'text', **{key: f"'{value}'" for key, value in query.items()}})
    with urlopen(url, timeout=30) as data:
        raw = data.read().decode('utf-8')
    if '$$SOE' not in raw:
        raise ValueError(raw)
    row = raw.split('$$SOE')[1].strip().splitlines()[0]
    return row.split(','), url


def illumination_reference(utc):
    date = datetime.fromisoformat(utc)
    fields, url = horizons_row(dict(COMMAND=301, EPHEM_TYPE='OBSERVER', CENTER='500@399', START_TIME=str(date),
                                    STOP_TIME=str(date + timedelta(minutes=1)), STEP_SIZE='1 min', QUANTITIES=10,
                                    CSV_FORMAT='YES', EXTRA_PREC='YES'))
    return dict(utc=utc, illumination_percent=float(fields[3]), source=url)


if __name__ == '__main__':
    for filename, cases in [('horizons.json', CASES), ('horizons_centers.json', CENTER_CASES)]:
        destination = Path(__file__).with_name(filename)
        destination.write_text(json.dumps([reference(*case) for case in cases], indent=2) + '\n', encoding='utf-8')
    destination = Path(__file__).with_name('horizons_illumination.json')
    destination.write_text(json.dumps([illumination_reference(utc) for utc in ILLUMINATION_TIMES], indent=2) + '\n',
                           encoding='utf-8')
