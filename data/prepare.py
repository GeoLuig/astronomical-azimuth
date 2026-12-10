"""Prepare immutable runtime inputs from their providers into ignored build directories."""

import argparse
import gzip
from hashlib import file_digest, sha256
from pathlib import Path
from shutil import copyfile
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'website/public'
RUNTIME = PUBLIC / 'runtime'
CACHE = ROOT / '.cache/astronomy'
DOWNLOADS = {
    'de421.bsp': ('https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/a_old_versions/de421.bsp',
                  '08b20db2ae22488650641c5a9033e5bfda4b1c4b440cfeaf20f621cfa18ecdb3'),
    'hipparcos.tdat.gz': ('https://heasarc.gsfc.nasa.gov/FTP/heasarc/dbase/tdat_files/heasarc_hipparcos.tdat.gz',
                         'e0e1e94344ada0010a1843c03cd4fc0e5276d28c5e2770bd86b7361ecc0fe10d'),
    'jplephem-2.24-py3-none-any.whl': (
        'https://files.pythonhosted.org/packages/9d/3f/b9d5739352badc11ca637c8f72525d519458622936bc3313ddefdc7dee96/jplephem-2.24-py3-none-any.whl',
        '2de15608a0f13010a71a0a8af8765646d5884402006dac0dd7639d7db13629ac'),
    'sgp4-2.25-py3-none-any.whl': (
        'https://files.pythonhosted.org/packages/3a/47/8231e3d4a88341316ec8d0eb98d3a8a972477d8b038555259522735a8371/sgp4-2.25-py3-none-any.whl',
        '4f39ecf6c2663109fed04adfe9982815ac83893271b521d92d5b186820f8c78e'),
    'skyfield-1.54-py3-none-any.whl': (
        'https://files.pythonhosted.org/packages/e7/8a/f196038b2bea40c372d900803dac0d5e4eab578cb05b92ff7172ced4c1cf/skyfield-1.54-py3-none-any.whl',
        'c9b313185448963ea7fa4cf8e4298ba028b179b80ebd4c5675497519f21c04a2'),
}


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, sha256).hexdigest()


def fetch(name, url, expected):
    path = CACHE / name
    if path.exists() and digest(path) == expected:
        return path
    print(f'Downloading {name}', flush=True)
    with NamedTemporaryFile(dir=CACHE, delete=False) as temporary:
        temp_path = Path(temporary.name)
        try:
            with urlopen(url, timeout=60) as response:
                while block := response.read(1024 * 1024):
                    temporary.write(block)
            temporary.close()
            if digest(temp_path) != expected:
                raise ValueError(f'SHA-256 mismatch for {name}. Review the upstream file before updating the checksum.')
            temp_path.replace(path)
        finally:
            temporary.close()
            temp_path.unlink(missing_ok=True)
    return path


def reduce_catalogue(source, destination):
    # Keep the J1991.25 coordinates (ra_deg/dec_deg), not the separate J2000 columns.
    keys = ('hip_number', 'ra_deg', 'dec_deg', 'parallax', 'pm_ra', 'pm_dec')
    with gzip.open(source, 'rt', encoding='ascii') as rows:
        columns = next(row.split('=', 1)[1].split() for row in rows if row.startswith('line[1] = '))
        indices = [columns.index(key) for key in keys]
        for row in rows:
            if row.strip() == '<DATA>':
                break
        with destination.open('wb') as output, gzip.GzipFile(filename='', fileobj=output, mode='wb', mtime=0) as zipped:
            count = 0
            for row in rows:
                if row.strip() == '<END>':
                    break
                if not row.startswith('HIP '):
                    continue
                fields = row.split('|')
                values = [fields[index].strip() for index in indices]
                if all(values):
                    zipped.write(('\t'.join(values) + '\n').encode('ascii'))
                    count += 1
    if count < 110_000:
        raise ValueError('The Hipparcos file is missing expected astrometry.')
    print(f'Prepared {count:,} Hipparcos entries.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--desktop-only', action='store_true', help='prepare only the desktop astronomy datasets')
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in DOWNLOADS.items():
        if args.desktop_only and name.endswith('.whl'):
            continue
        path = fetch(name, url, expected)
        if name == 'hipparcos.tdat.gz':
            # Use a neutral suffix so static servers do not treat the file as HTTP precompression.
            reduce_catalogue(path, RUNTIME / 'hipparcos.bin')
        else:
            copyfile(path, RUNTIME / name)
    if args.desktop_only:
        return
    (RUNTIME / 'hipparcos.sha256').write_text(digest(RUNTIME / 'hipparcos.bin') + '\n', encoding='ascii')
    copyfile(ROOT / 'THIRD_PARTY_NOTICES.md', RUNTIME / 'hipparcos.LICENSE.md')
    (PUBLIC / 'downloads').mkdir(parents=True, exist_ok=True)
    licenses = PUBLIC / 'downloads/licenses'
    licenses.mkdir(parents=True, exist_ok=True)
    for wheel in sorted(RUNTIME.glob('*.whl')):
        with ZipFile(wheel) as package:
            license_file = next(name for name in package.namelist() if '/LICENSE' in name)
            (licenses / f'{wheel.name.split("-")[0]}.txt').write_bytes(package.read(license_file))
    copyfile(ROOT / 'engine/azimuth.py', RUNTIME / 'azimuth.py')
    copyfile(ROOT / 'LICENSE', PUBLIC / 'downloads/LICENSE.txt')
    copyfile(ROOT / 'THIRD_PARTY_NOTICES.md', PUBLIC / 'downloads/THIRD_PARTY_NOTICES.md')
    copyfile(ROOT / 'docs/SCIENTIFIC_VALIDATION.md', PUBLIC / 'downloads/SCIENTIFIC_VALIDATION.md')
    copyfile(ROOT / 'data/README.md', PUBLIC / 'downloads/ASTRONOMICAL_DATA.md')
    with ZipFile(PUBLIC / 'downloads/astronomical-azimuth-desktop.zip', 'w') as archive:
        for name in ('desktop/app.py', 'desktop/README.md', 'engine/azimuth.py', 'data/prepare.py', 'data/README.md',
                     'requirements.txt', 'LICENSE', 'THIRD_PARTY_NOTICES.md', 'docs/SCIENTIFIC_VALIDATION.md',
                     'docs/COMPLETE_SCIENTIFIC_AUDIT.md', 'docs/CODE_REVIEW.md', 'docs/SCIENTIFIC_VALIDATION_MATRIX.md',
                     'website/src/content/sondrio.json'):
            content = (ROOT / name).read_bytes().replace(b'\r\n', b'\n')
            archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)


if __name__ == '__main__':
    main()
