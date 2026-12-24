"""Populate missing Cycles textures and galleries from the verified Windows release."""
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
import argparse
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SHA256 = 'b1313f22255eb9ccc0f2328dae255a1158e9ed6bfcb9a3de57271f974d4ce018'
PREFIXES = ('Forma/assets/master/', 'Forma/assets/environment/',
            'Forma/studio/renders/', 'Forma/pilot/out/')


def restore(archive):
    count = 0
    with archive.open('rb') as raw:
        if file_digest(raw, 'sha256').hexdigest() != SHA256:
            raise SystemExit('Pobierz oryginalny plik Forma-Windows.zip z wydania v0.1.0.')
        with ZipFile(raw) as files:
            for entry in files.infolist():
                if not entry.filename.startswith(PREFIXES) or entry.is_dir():
                    continue
                dest = ROOT / entry.filename.removeprefix('Forma/')
                if dest.exists():
                    continue
                if dest.resolve() != dest:
                    raise ValueError(dest)
                dest.parent.mkdir(parents=True, exist_ok=True)
                with files.open(entry) as source, dest.open('xb') as output:
                    copyfileobj(source, output)
                count += 1
    print(f'Dodano {count} plików. Zachowano wszystkie istniejące pliki.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?', default=ROOT/'Forma-Windows.zip')
    restore(parser.parse_args().archive)
