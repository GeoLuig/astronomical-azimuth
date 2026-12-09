"""Render the lunar limb comparison, optionally verifying the Sondrio marker."""

import argparse
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from skyfield.api import wgs84

from engine.azimuth import Engine, dms_coordinate, lunar_offsets


ROOT = Path(__file__).resolve().parents[1]
SONDRIO = ROOT / 'website/src/content/sondrio.json'
REFERENCE_DISTANCE_KM = 404_000


def reconstruct_marker(case, timing_csv):
    """Recalculate the aggregate from the private timing-scenarios export."""
    start = datetime.fromisoformat(f"{case['date']}T{case['assumed_stopwatch_start_cest']}")
    start -= timedelta(hours=case['utc_offset_hours'])
    with timing_csv.open(encoding='utf-8-sig', newline='') as source:
        rows = [row for row in csv.DictReader(source)
                if row['body'] == 'Moon' and row['scenario'] == 'uncorrected']
    if len(rows) != 12 or len({row['chronometer'] for row in rows}) != 12:
        raise ValueError('Expected twelve distinct lunar stopwatch splits.')
    engine = Engine(ROOT / 'website/public/runtime')
    ephemeris = engine.ephemeris
    observer = ephemeris['earth'] + wgs84.latlon(
        dms_coordinate(case['latitude'], 'Latitude'),
        dms_coordinate(case['longitude'], 'Longitude'),
        elevation_m=case['height_m'],
    )
    altitudes = []
    corrections = []
    for row in rows:
        minutes, seconds = map(float, row['chronometer'].split(':'))
        instant = start + timedelta(minutes=minutes, seconds=seconds)
        t = engine.timescale.utc(instant.year, instant.month, instant.day, instant.hour,
                                 instant.minute, instant.second + instant.microsecond / 1e6)
        altitude, _, distance = observer.at(t).observe(ephemeris['moon']).apparent().altaz()
        _, legacy, projected = lunar_offsets(altitude.degrees, distance.km)
        altitudes.append(altitude.degrees)
        corrections.append(3600 * (projected - legacy))
    return mean(altitudes), mean(corrections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing-csv', type=Path, help='verify against the private stopwatch export')
    args = parser.parse_args()
    case = json.loads(SONDRIO.read_text(encoding='utf-8'))
    point = case['graph_marker']
    marker = point['mean_altitude_deg'], point['mean_additional_arcsec']
    if args.timing_csv:
        recalculated = reconstruct_marker(case, args.timing_csv)
        print(f'Sondrio mean: {recalculated[0]:.9f} degrees, {recalculated[1]:.9f} arcsec')
        if any(abs(actual - recorded) > 5e-7 for actual, recorded in zip(recalculated, marker)):
            raise ValueError('The reconstructed Sondrio marker differs from the published aggregate.')

    altitude = [sample / 10 for sample in range(201)]
    offsets = [lunar_offsets(angle, REFERENCE_DISTANCE_KM) for angle in altitude]
    additional = [3600 * (projected - legacy) for _, legacy, projected in offsets]
    fig, axis = plt.subplots(figsize=(8, 4.4), dpi=160, layout='constrained')
    axis.plot(altitude, additional, color='#17557a', linewidth=2.2)
    axis.scatter(*marker, color='#17557a', edgecolor='white', s=32, zorder=3)
    axis.annotate('Sondrio, 9 August 2024', marker, xytext=(12, -6),
                  textcoords='offset points', va='top', color='#344451', fontsize=9)
    axis.set(xlabel='Lunar center altitude (degrees)',
             ylabel='Additional azimuth correction per limb (arcsec)',
             xlim=(0, 20), ylim=(0, 60))
    axis.set_xticks(range(0, 21, 5))
    axis.set_yticks(range(0, 61, 10))
    axis.grid(color='#e2e7ec', linewidth=.7)
    axis.set_axisbelow(True)
    for location in ('top', 'right'):
        axis.spines[location].set_visible(False)
    fig.savefig(ROOT / 'website/public/figures/lunar-limb-offset.png', facecolor='white')


if __name__ == '__main__':
    main()
