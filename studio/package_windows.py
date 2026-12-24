"""Build with python3 -B -m studio.package_windows after staging .build/python.zip
(Python 3.13.12 embed amd64) and Windows cp313 wheels in .build/wheels.
"""
from hashlib import sha256
from pathlib import PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import json
from config.validate import MODELS,defaults
from .jobs import ROOT,FRONT,recipe,job_id,folder
from .server import FILES

START=r'''@echo off
setlocal
"%~dp0runtime\python.exe" -B -X utf8 -m studio.portable
if errorlevel 1 pause
'''
INFO=r'''FORMA   |   Carino i NewHouse 771 w3   |   Windows x64

1. Rozpakuj cały ZIP na dysk do własnego folderu, np. Dokumenty.
2. W folderze Forma kliknij dwa razy START.cmd. Pozostaw okno otwarte.
3. Jeśli strona nie otworzy się sama, wpisz w Chrome lub Edge adres z okna.
   Podgląd 3D wymaga WebGL 2 i włączonej akceleracji sprzętowej.
4. Przed zamknięciem wybierz „Zapisz projekt”. Aby przywrócić wariant
   lub odebrać go od innej osoby, kliknij „Wczytaj” i wybierz plik JSON.
5. Po zakończeniu renderowania i pracy zamknij okno START lub naciśnij Ctrl+C.

Edytor, kosztorys poglądowy, galeria detali, gotowe obroty i kadry obu
domów działają lokalnie. Otwórz „Kolekcja domów”, żeby obejrzeć wizualizacje.
Adres 127.0.0.1 działa tylko na komputerze, na którym uruchomiono program.

Nowe rendery i obroty po edycji
Zainstaluj osobno Blender 5.3 dla Windows x64 w domyślnej lokalizacji
C:\Program Files\Blender Foundation\Blender 5.3\blender.exe
Jeśli masz go w innym miejscu, ustaw zmienną środowiskową FORMA_BLENDER
na pełną ścieżkę do blender.exe. Uruchom START.cmd ponownie.
Cycles szuka obsługiwanej karty graficznej. Gdy jej nie wykryje, używa
procesora. Pełny obrót może potrwać wiele godzin. Nowe ujęcia zapisują
się w studio\renders. Pozostaw wolne miejsce na dysku.

Jest to wersja demonstracyjna. Wymiary i ceny są orientacyjne.
Materiały CC0 z ambientCG opisano w assets\catalog.json.
Oświetlenie Stone Pines z Poly Haven (CC0).
Licencje Python i bibliotek znajdują się w runtime i runtime\packages,
a Three.js oraz Manrope w odpowiednich folderach w studio\node_modules.
'''


def project_files():
    files=set(FILES.values())
    for directory,names in {
        'config': '__init__.py carino.py newhouse.py options.py validate.py carino.model.json newhouse.model.json carino.example.json newhouse.example.json config.schema.json',
        'pilot': '__init__.py cover.py features.py geometry.py joinery.py newhouse.py roof.py terrace.py scene.py garden.py outdoors.py',
        'studio': '__init__.py cycles.py server.py jobs.py mesh.py portable.py node_modules/three/LICENSE node_modules/@fontsource-variable/manrope/LICENSE',
        'tools': 'blender_materials.py',
        'assets': 'catalog.json environment/stone_pines_8k.hdr',
    }.items():
        files.update(ROOT/directory/name for name in names.split())
    catalog=json.loads((ROOT/'assets/catalog.json').read_text(encoding='utf8'))
    for material in catalog.values():
        files.update(ROOT/'assets'/p for p in material['maps'].values())
    for name,model in MODELS.items():
        for kind,quality in [('spin','preview'),('still','ultra')]:
            spec=recipe(dict(config=defaults(model),kind=kind,quality=quality,pose=FRONT[name]))
            path=folder(job_id(spec))
            if json.loads((path/'recipe.json').read_text())!=spec:
                raise ValueError(path)
            files.add(path/'recipe.json')
            files.update(path/f'{i:03}.png' for i in range(len(spec['frames'])))
    for path in sorted(files):
        if not path.is_file() or path.resolve()!=path:
            raise ValueError(path)
        yield path,path.relative_to(ROOT).as_posix()


def runtime(archive):
    for line in (ROOT/'studio/windows-runtime.sha256').read_text().splitlines():
        digest,name=line.split()
        path=ROOT/'.build'/name
        if sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(path)
        prefix='Forma/runtime/' if name=='python.zip' else 'Forma/runtime/packages/'
        with ZipFile(path) as src:
            for file in src.namelist():
                if file.endswith('/'):
                    continue
                target=prefix+file
                if '..' in PurePosixPath(file).parts or target in archive.NameToInfo or '.data/' in file:
                    raise ValueError(file)
                data=src.read(file)
                if file=='python313._pth':
                    data=b'python313.zip\n.\npackages\n..\n'
                archive.writestr(target,data)


def build():
    output=ROOT/'Forma-Windows.zip'
    tmp=output.with_suffix('.zip.tmp')
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=2) as archive:
        archive.writestr('Forma/START.cmd',START.replace('\n','\r\n').encode('ascii'))
        archive.writestr('Forma/CZYTAJ.txt',INFO.replace('\n','\r\n').encode('utf-8-sig'))
        runtime(archive)
        for path,name in project_files():
            compressed=path.suffix in {'.png','.jpg','.webp','.woff2'}
            archive.write(path,'Forma/'+name,compress_type=ZIP_STORED if compressed else ZIP_DEFLATED)
    with ZipFile(tmp) as archive:
        bad=archive.testzip()
        if bad:
            raise OSError(bad)
        print(output,len(archive.namelist()),'files',tmp.stat().st_size,'bytes')
    tmp.replace(output)


if __name__=='__main__':
    build()
