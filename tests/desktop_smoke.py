"""Exercise the Tkinter calculation button and displayed results for each mode."""

import tkinter as tk
from unittest.mock import Mock

from desktop.app import Calculator, TITLE
from tests.cases import ENGINE


def main():
    root = tk.Tk()
    root.withdraw()
    try:
        for mode in TITLE:
            engine = Mock(wraps=ENGINE)
            view = Calculator(root, engine, mode)
            labels = [child.cget('text') for child in view.winfo_children() if isinstance(child, tk.ttk.Label)]
            assert ('Ellipsoidal height (m)' in labels) == (mode == 'moon')
            if mode == 'moon':
                view.elevation.set('750')
            view.button.invoke()
            request = engine.calculate.call_args.args[0]
            if mode == 'moon':
                assert request['elevation'] == '750'
                assert 'model' not in request
            else:
                assert 'elevation' not in request
            assert ('Lunar center azimuth' if mode == 'moon' else 'Azimuth') in view.output.get(), view.output.get()
            assert 'gon' in view.output.get(), view.output.get()
            if mode == 'moon':
                assert 'Apparent lunar semidiameter' in view.output.get(), view.output.get()
                assert 'Topocentric distance' in view.output.get(), view.output.get()
            view.latitude[1].set('60')
            view.button.invoke()
            assert 'Latitude requires unsigned DMS' in view.output.get(), view.output.get()
            view.destroy()
            print(f'{mode}: result and invalid-input message rendered')
    finally:
        root.destroy()


if __name__ == '__main__':
    main()
