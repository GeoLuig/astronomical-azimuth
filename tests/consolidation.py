"""Reproduce the synchronized baseline, archive and published-calculator comparison."""

import argparse
import ast
from collections import defaultdict
from contextlib import contextmanager
import csv
from datetime import datetime
from hashlib import sha256
import io
import json
import math
from pathlib import Path
from statistics import fmean
import subprocess
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

import skyfield
from skyfield import almanac
from skyfield.api import Star, Topos, load, load_file
from skyfield.data import hipparcos
from skyfield.positionlib import ICRF

from engine.azimuth import Engine, MOON_RADIUS_KM, dms_coordinate, lunar_offsets
from tests.cases import DATA
from tests.test_lunar import azimuth_by_disk_search


ROOT = Path(__file__).resolve().parents[1]
BASELINE = '94e8c65ed9f4c90db1b6a1b8b9f186109399caf1'
CASES = json.loads(Path(__file__).with_name('consolidation_cases.json').read_text(encoding='utf-8'))
TOLERANCE = 1e-5  # arcseconds between the deployed engine and native Python


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=True) + '\n', encoding='utf-8')


def prepare(directory):
    directory.mkdir(parents=True, exist_ok=True)
    source = subprocess.check_output(['git', 'show', f'{BASELINE}:engine/azimuth.py'], cwd=ROOT)
    namespace = {}
    exec(compile(source, f'{BASELINE}:engine/azimuth.py', 'exec'), namespace)
    baseline = namespace['Engine'](DATA)
    current = Engine(DATA)
    save_json(directory / 'browser-input.json', [
        {**row, 'expected': current.calculate(row['request'])} for row in CASES
    ])
    save_json(directory / 'baseline.json', {
        row['id']: baseline.calculate(row['request']) for row in CASES
    })


def original(directory, catalogue):
    # Execute only the archived computation functions. Supply read-only inputs
    # through the original Skyfield loader interface and omit Tk event wiring.
    archive_path = ROOT / 'source_materials/Azimuth.zip'
    original_digest = sha256(archive_path.read_bytes()).hexdigest()
    catalogue_digest = sha256(catalogue.read_bytes()).hexdigest()
    if catalogue_digest != '58ceabb104d647160d9437ce6e513a02a036bb4ad9f8879a5a22fd52943616e0':
        raise ValueError('The comparison requires the verified I/239 hip_main.dat.')
    timescale = load.timescale()
    with ZipFile(archive_path) as archive:
        kernel = archive.read('de421.bsp')
        kernel_path = directory / 'original-de421.bsp'
        kernel_path.write_bytes(kernel)
        ephemeris = load_file(str(kernel_path))
        with catalogue.open('rb') as stream:
            stars = hipparcos.load_dataframe(stream)

        @contextmanager
        def open_catalogue(url):
            assert url == hipparcos.URL
            yield io.BytesIO()

        class Loader:
            def __call__(self, path):
                assert path == 'de421.bsp'
                return ephemeris

            timescale = staticmethod(lambda: timescale)
            open = staticmethod(open_catalogue)

        functions = {}
        for mode, name, calculate in (
            ('stars', 'Az_alt3.py', 'calculate_position'),
            ('planets', 'planet1.py', 'calculate_position'),
            ('moon', 'Moon5.py', 'calculate_moon_azimuths'),
        ):
            parsed = ast.parse(archive.read(name), filename=name)
            allowed = {'dms_to_decimal', 'decimal_to_dms', calculate}
            statements = [node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name in allowed]
            namespace = dict(load=Loader(), Topos=Topos, Star=Star, math=math, almanac=almanac,
                             hipparcos=SimpleNamespace(URL=hipparcos.URL, load_dataframe=lambda _: stars))
            exec(compile(ast.Module(body=statements, type_ignores=[]), name, 'exec'), namespace)
            functions[mode] = namespace[calculate]

    altaz = ICRF.altaz
    samples = []

    def record_altaz(position, *args, **kwargs):
        answer = altaz(position, *args, **kwargs)
        samples.append((answer[0].degrees, answer[2].km))
        return answer

    results = {}
    with patch.object(ICRF, 'altaz', record_altaz):
        for row in CASES:
            samples.clear()
            request = row['request']
            mode = request['mode']
            utc = datetime.fromisoformat(request['utc'])
            args = (utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second + utc.microsecond / 1e6)
            lat, lon = (dms_coordinate(request[axis.lower()], axis) for axis in ('Latitude', 'Longitude'))
            if mode != 'moon':
                target = request['target']
                weather = request['temperature'], request['pressure']
                tail = (int(target), *weather) if mode == 'stars' else (*weather, target)
                values = functions[mode](*args, lat, lon, *tail)
                results[row['id']] = {'angles': {
                    a: {'degrees': float(values[b][0]), 'dms': values[b][1], 'gon': float(values[b][2])}
                    for a, b in (('azimuth', 'azimuth'), ('altitude', 'altitude_no_corr'),
                                 ('zenith', 'zenith_no_corr'), ('refracted_altitude', 'altitude_corrected'),
                                 ('refracted_zenith', 'zenith_corrected'))
                }}
                continue
            coordinates = [
                value * (-1 if axis[3] in 'SW' else 1)
                for axis in (request['latitude'], request['longitude']) for value in axis[:3]
            ]
            values = functions[mode](*args, *coordinates, request['elevation'])
            altitude, distance = samples[0]
            offset = math.degrees(math.atan(MOON_RADIUS_KM / distance))
            phase = float(almanac.moon_phase(ephemeris, timescale.utc(*args)).degrees)
            angles = {
                name: {'degrees': float(values[index]), 'dms': values[index + 1], 'gon': float(values[index + 2])}
                for name, index in (('azimuth', 0), ('lower_limb', 3), ('higher_limb', 6))
            }
            for name, value in (('altitude', altitude), ('zenith', 90 - altitude), ('diameter', 2 * offset),
                                ('semidiameter', offset), ('azimuthal_semidiameter', offset)):
                angles[name] = {'degrees': float(value)}
            angles['diameter']['dms'] = values[9]
            results[row['id']] = {'angles': angles, 'distance_km': float(distance),
                                  'illumination': float(values[10]), 'phase_direction': values[11], 'phase': phase}
    save_json(directory / 'original.json', {
        'skyfield': skyfield.__version__, 'archive_sha256': original_digest, 'catalogue_sha256': catalogue_digest,
        'kernel_sha256': sha256(kernel).hexdigest(), 'results': results,
    })


PACKAGE_RUNNER = '''
import json, sys, tkinter as tk
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from desktop.app import Calculator
from engine.azimuth import Engine
import skyfield

engine = Engine('website/public/runtime')
rows = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
window = tk.Tk()
window.withdraw()
records = {}
for row in rows:
    request = row['request']
    mode = request['mode']
    form = Calculator(window, engine, mode)
    for fields, key in [(form.latitude, 'latitude'), (form.longitude, 'longitude')]:
        for field, value in zip(fields, request[key], strict=True):
            field.set(str(value))
    form.utc.set(request['utc'])
    if mode == 'moon':
        form.elevation.set(str(request['elevation']))
    else:
        form.target.set(request['target'])
        form.temperature.set(str(request['temperature']))
        form.pressure.set(str(request['pressure']))
    form.button.invoke()
    result = engine.calculate(request)
    display = form.output.get()
    assert 'gon' in display and all(angle['dms'] in display for angle in result['angles'].values() if angle)
    records[row['id']] = {**result, 'desktop_display': display}
    form.destroy()
window.destroy()
engine.ephemeris.close()
print(json.dumps({'skyfield': skyfield.__version__, 'results': records}))
'''


def package(directory, checkout, python):
    checkout = checkout.resolve()
    assert ((checkout / 'engine/azimuth.py').read_bytes().replace(b'\r\n', b'\n')
            == (ROOT / 'engine/azimuth.py').read_bytes().replace(b'\r\n', b'\n'))
    content = subprocess.check_output(
        [str(python.resolve()), '-I', '-c', PACKAGE_RUNNER, str(Path(__file__).with_name('consolidation_cases.json'))],
        cwd=checkout, encoding='utf-8')
    save_json(directory / 'package.json', json.loads(content))


def residual(actual, previous, metric):
    difference = actual - previous
    if metric in ('azimuth', 'lower_limb', 'higher_limb', 'phase'):
        difference = (difference + 180) % 360 - 180
    return difference if metric in ('distance_km', 'illumination') else 3600 * difference


def values(result):
    return {**{k: v['degrees'] if v else None for k, v in result['angles'].items()},
            **{k: result[k] for k in ('phase', 'illumination', 'distance_km') if k in result}}


def report(directory, browser_files):
    snapshot = lambda name: json.loads((directory / name).read_text(encoding='utf-8'))
    baseline, original, package = map(snapshot, ('baseline.json', 'original.json', 'package.json'))
    current = {row['id']: row['expected'] for row in snapshot('browser-input.json')}
    web = [snapshot(name) for name in browser_files]
    historical = {'original': original}
    optional = directory / 'skyfield-1.51/original.json'
    if optional.is_file():
        historical['original-1.51'] = snapshot('skyfield-1.51/original.json')
    sources = {'baseline': baseline, 'current': current, 'package': package['results'],
               **{name: run['results'] for name, run in historical.items()},
               **{name.removesuffix('.json'): {row['id']: row for row in run['observations']}
                  for name, run in zip(browser_files, web, strict=True)}}
    kernel_hash = sha256((DATA / 'de421.bsp').read_bytes()).hexdigest()
    catalogue_hash = sha256((DATA / 'hipparcos.bin').read_bytes()).hexdigest()
    metadata = {
        'baseline': {'commit': BASELINE, 'skyfield': skyfield.__version__},
        'current': {'engine_sha256': sha256((DATA / 'azimuth.py').read_bytes()
                                          .replace(b'\r\n', b'\n')).hexdigest(), 'skyfield': skyfield.__version__},
        'package': {'skyfield': package['skyfield']},
        'current_data': {'kernel_sha256': kernel_hash, 'catalogue_sha256': catalogue_hash},
        'historical': {name: {k: v for k, v in run.items() if k != 'results'} for name, run in historical.items()},
        'browser': {name.removesuffix('.json'): {'url': run['site'], 'browser': run['browser'],
                     'runtime': 'Pyodide 0.27.7, Skyfield 1.54'} for name, run in zip(browser_files, web, strict=True)},
    }
    save_json(directory / 'consolidation_software.json', metadata)
    if any(source.keys() != current.keys() for source in sources.values()):
        raise ValueError('A comparison source has a missing or unexpected test configuration.')
    stats = defaultdict(list)
    report_rows = []
    for case in CASES:
        id, request = case['id'], case['request']
        expected = current[id]
        for source, rows in sources.items():
            observed = rows[id]
            actual = values(observed)
            for metric, reference in values(expected).items():
                if metric not in actual:
                    continue
                estimate = actual[metric]
                delta = residual(estimate, reference, metric) if estimate is not None and reference is not None else None
                limit = {'distance_km': 1e-6, 'illumination': 1e-8, 'phase': 3.6e-5}.get(metric, TOLERANCE)
                status = 'PASS'
                wanted = 0
                anomaly = ''
                if source in historical:
                    if metric in ('lower_limb', 'higher_limb', 'azimuthal_semidiameter', 'semidiameter', 'diameter'):
                        status = 'EXPECTED_MODEL_CHANGE'
                        # Difference original minus current at identical center and range.
                        new_angles = expected['angles']
                        rho = new_angles['semidiameter']['degrees']
                        original_rho = observed['angles']['semidiameter']['degrees']
                        if metric in ('semidiameter', 'diameter'):
                            wanted = (original_rho - rho) * (7200 if metric == 'diameter' else 3600)
                        elif reference is not None:
                            projected = new_angles['azimuthal_semidiameter']['degrees']
                            wanted = (original_rho - projected) * 3600
                            if metric == 'lower_limb':
                                wanted = -wanted
                            if metric in ('lower_limb', 'higher_limb'):
                                wanted += residual(actual['azimuth'], new_angles['azimuth']['degrees'], 'azimuth')
                            assert abs(delta - wanted) < TOLERANCE, (id, source, metric, delta, wanted)
                        else:
                            wanted = None
                            anomaly = 'Spherical extrema undefined at pole contact.'
                    elif metric == 'distance_km':
                        status = 'REVIEW' if abs(delta) > .001 else 'PASS'
                    elif delta is not None and abs(delta) > .1:
                        status = 'REVIEW'
                        anomaly = 'Direction is ill-conditioned close to the zenith.' if id == 'M-ZENITH' else 'Historical residual exceeds the comparison objective.'
                elif delta is None and estimate != reference or delta is not None and abs(delta) > limit:
                    raise AssertionError((id, source, metric, delta))
                if delta is not None:
                    stats[source, request['mode'], metric].append(delta)
                display = observed['angles'].get(metric) or {}
                if isinstance(display, dict) and 'display_degrees' in display:
                    display = [display['display_degrees'], display['dms'], display['display_gon']]
                if metric == 'distance_km' and observed.get('distance_display'):
                    display = observed['distance_display']
                if metric in ('phase', 'illumination') and observed.get('phase_display'):
                    display = observed['phase_display']
                report_rows.append(dict(id=id, source=source, mode=request['mode'], metric=metric,
                                        input=json.dumps(request), observed=estimate, current=reference,
                                        difference=delta, expected_difference=wanted,
                                        unit={'distance_km': 'km', 'illumination': 'percentage points'}.get(metric, 'arcsec'),
                                        display=json.dumps(display, ensure_ascii=False), status=status, anomaly=anomaly))
            if 'phase_direction' in observed:
                assert observed['phase_direction'] == expected.get('phase_direction')
    with (directory / 'consolidation_results.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=report_rows[0].keys())
        writer.writeheader()
        writer.writerows(report_rows)
    with (directory / 'consolidation_statistics.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(('source', 'mode', 'metric', 'count', 'mean', 'rms', 'max_abs'))
        for key, samples in sorted(stats.items()):
            writer.writerow((*key, len(samples), fmean(samples), math.sqrt(fmean(x*x for x in samples)),
                             max(map(abs, samples))))
    with (directory / 'consolidation_geometry.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(('distance_km', 'altitude_deg', 'angular_radius_deg', 'analytical_deg', 'cartesian_deg',
                         'difference_arcsec', 'status'))
        for distance in (356500, 384400, 406700):
            radius, _ = lunar_offsets(0, distance)
            for h in (0, 5, 10, 20, 30, 45, 60, 75, 85, 89.7, -70, -89.7, 90-radius, -90+radius, 90, -90):
                _, analytic = lunar_offsets(h, distance)
                geometric = azimuth_by_disk_search(h, distance) if abs(h) < 90-radius else None
                delta = (analytic - geometric) * 3600 if geometric is not None else None
                assert (analytic is None and geometric is None) or abs(delta) < TOLERANCE
                writer.writerow((distance, h, radius, analytic, geometric, delta, 'PASS'))
    print(f'{len(CASES)} configurations, {len(report_rows)} comparison rows, {len(stats)} statistics.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    command = parser.add_subparsers(dest='operation', required=True)
    command.add_parser('prepare')
    command.add_parser('original').add_argument('catalogue', type=Path)
    extracted = command.add_parser('package')
    extracted.add_argument('checkout', type=Path)
    extracted.add_argument('python', type=Path)
    command.add_parser('report').add_argument('browser', nargs='*')
    args = parser.parse_args()
    if args.operation == 'prepare':
        prepare(args.directory)
    elif args.operation == 'original':
        original(args.directory, args.catalogue)
    elif args.operation == 'package':
        package(args.directory, args.checkout, args.python)
    else:
        report(args.directory, args.browser)


if __name__ == '__main__':
    main()
