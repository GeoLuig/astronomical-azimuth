"""Reproduce original input bugs from the supplied local ZIP without launching Tkinter."""

import ast
from pathlib import Path
from zipfile import ZipFile


def main():
    source = Path(__file__).resolve().parents[1] / 'source_materials/Azimuth.zip'
    with ZipFile(source) as archive:
        for script in ('Az_alt3.py', 'planet1.py', 'Moon5.py'):
            parsed = ast.parse(archive.read(script), filename=script)
            names = ('dms_to_decimal', 'decimal_to_dms', 'validate_inputs')
            functions = [node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name in names]
            context = {}
            exec(compile(ast.Module(body=functions, type_ignores=[]), script, 'exec'), context)
            assert context['dms_to_decimal'](-33, 30, 0) == -32.5
            assert context['decimal_to_dms'](-0.5) == (0, -30, 0)
            if 'validate_inputs' in context:
                invalid = ['2025', '2', '29', '24', '0', '0', '45', '60', '0', '9', '0', '0', '20', '1010', '11767']
                assert context['validate_inputs'](invalid)[0] is True
            print(f'{script}: reproduced the signed DMS defects' +
                  (' and permissive date/coordinate validation' if 'validate_inputs' in context else ''))


if __name__ == '__main__':
    main()
