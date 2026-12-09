"""Tkinter front end for the three revised astronomical calculators."""

import argparse
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.azimuth import Engine, PLANETS

TITLE = {'stars': 'Stars', 'planets': 'Planets', 'moon': 'Moon'}
LABELS = {'azimuth': 'Azimuth from north', 'altitude': 'Airless altitude', 'zenith': 'Airless zenith angle',
          'refracted_altitude': 'Refracted altitude', 'refracted_zenith': 'Refracted zenith angle',
          'semidiameter': 'Apparent semidiameter (airless sphere)', 'diameter': 'Diameter for selected model',
          'lower_limb': 'Minimum-azimuth limb (− offset)', 'higher_limb': 'Maximum-azimuth limb (+ offset)'}


class Calculator(ttk.Frame):
    def __init__(self, root, engine, mode):
        super().__init__(root, padding=16)
        self.pack(fill='both', expand=True)
        self.engine = engine
        self.mode = mode
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text=f'{TITLE[mode]} · Astronomical azimuth', font=('TkDefaultFont', 15, 'bold')).grid(
            row=0, columnspan=2, sticky='w')
        ttk.Label(self, text='Primary reference: Barazzetti (2025), Sensors 25(6), 1871 · doi:10.3390/s25061871').grid(
            row=1, columnspan=2, sticky='w', pady=(0, 12))
        self.latitude = self.coordinate(2, 'Latitude', ('N', 'S'), '46')
        self.longitude = self.coordinate(3, 'Longitude', ('E', 'W'), '9')
        self.utc = self.field(4, 'UTC (YYYY-MM-DDTHH:MM:SS)', '2024-08-15T21:00:00')
        if mode == 'moon':
            self.elevation = self.field(5, 'Ellipsoidal height (m)', '0')
            self.model = self.field(6, 'Limb model', 'projected', ('projected', 'legacy'))
        else:
            self.target = (self.field(5, 'Hipparcos number', '11767') if mode == 'stars' else
                           self.field(5, 'Target', 'Saturn', tuple(PLANETS)))
            self.temperature = self.field(6, 'Temperature (°C)', '20')
            self.pressure = self.field(7, 'Pressure (hPa, 0 for airless)', '1010')
        self.button = ttk.Button(self, text='Calculate', command=self.calculate)
        self.button.grid(row=9, columnspan=2, sticky='w', pady=(10, 8))
        self.output = tk.StringVar()
        ttk.Label(self, textvariable=self.output, justify='left', wraplength=565).grid(
            row=10, columnspan=2, sticky='w')

    def field(self, row, label, default, choices=()):
        value = tk.StringVar(value=default)
        ttk.Label(self, text=label).grid(row=row, column=0, sticky='w', padx=(0, 10))
        control = (ttk.Combobox(self, textvariable=value, values=choices, state='readonly') if choices else
                   ttk.Entry(self, textvariable=value))
        control.grid(row=row, column=1, sticky='ew', pady=2)
        return value

    def coordinate(self, row, label, directions, degrees):
        ttk.Label(self, text=f'{label} (° ′ ″)').grid(row=row, column=0, sticky='w')
        frame = ttk.Frame(self)
        frame.grid(row=row, column=1, sticky='w', pady=2)
        values = [tk.StringVar(value=value) for value in (degrees, '0', '0', directions[0])]
        for value in values[:3]:
            ttk.Entry(frame, textvariable=value, width=8).pack(side='left', padx=(0, 4))
        ttk.Combobox(frame, textvariable=values[3], values=directions, state='readonly', width=3).pack(side='left')
        return values

    def calculate(self):
        request = {'mode': self.mode, 'utc': self.utc.get(),
                   'latitude': [x.get() for x in self.latitude], 'longitude': [x.get() for x in self.longitude]}
        if self.mode == 'moon':
            request.update(model=self.model.get(), elevation=self.elevation.get())
        else:
            request.update(target=self.target.get(), temperature=self.temperature.get(), pressure=self.pressure.get())
        try:
            result = self.engine.calculate(request)
        except ValueError as error:
            self.output.set(str(error))
            return
        except OSError as error:
            self.output.set(f'Astronomical data unavailable. Run python data/prepare.py --desktop-only. {error}')
            return
        lines = []
        for key, angle in result['angles'].items():
            value = (f"{angle['display_degrees']}°   {angle['dms']}   {angle['display_gon']} gon"
                     if angle is not None else 'Undefined')
            label = 'Lunar center azimuth' if self.mode == 'moon' and key == 'azimuth' else LABELS[key]
            lines.append(f'{label}  {value}')
        if self.mode == 'moon':
            correction = result['additional_correction_arcsec']
            text = 'Undefined' if correction is None else f'{correction:.3f} arcsec per limb'
            lines.append(f'Additional correction (spherical offset minus legacy)  {text}')
            lines.append(f"Geocentric phase  {result['phase_direction']} ({result['phase']:.2f}°), "
                         f"{result['illumination']:.2f}% illuminated")
        self.output.set('\n'.join(lines + result['warnings']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calculator', choices=tuple(TITLE))
    parser.add_argument('--data', type=Path, default=ROOT / 'website/public/runtime')
    arguments = parser.parse_args()
    root = tk.Tk()
    root.title(f'{TITLE[arguments.calculator]} | Astronomical Azimuth')
    root.minsize(630, 400)
    Calculator(root, Engine(arguments.data), arguments.calculator)
    root.mainloop()


if __name__ == '__main__':
    main()
