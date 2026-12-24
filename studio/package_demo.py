"""Pack only approved presentation files. No API, textures, references or scene sources."""
from pathlib import Path
from zipfile import ZipFile
from config.validate import MODELS,defaults
from .jobs import FRONT,ROOT,folder,recipe,job_id


def presentation_files():
    studio=ROOT/'studio'
    yield 'index.html',studio/'public/demo.html'
    yield 'mark.svg',studio/'public/mark.svg'
    yield 'studio/obrot.html',studio/'obrot.html'
    yield 'pilot/carino.html',ROOT/'pilot/carino.html'
    for name,m in MODELS.items():
        key='base' if name=='carino' else name
        prefix='' if name=='carino' else 'newhouse-'
        for view in ('garden','front','garden-evening','front-evening','terrace','detail','roof'):
            file=f'pilot/out/{key}/{view}.png'
            yield file,ROOT/file
        for size in ('min','max'):
            file=f'pilot/out/{prefix}{size}/garden-draft.png'
            yield file,ROOT/file
        for kind,quality in [('spin','preview'),('still','ultra')]:
            spec=recipe(dict(config=defaults(m),kind=kind,quality=quality,pose=FRONT[name]))
            path=folder(job_id(spec))
            for i in (range(len(spec['frames'])) if kind=='spin' else [1]):
                file=path/f'{i:03}.png'
                yield file.relative_to(ROOT).as_posix(),file


def build():
    output=ROOT/'Forma-demo.zip'
    tmp=output.with_suffix('.zip.tmp')
    files=list(presentation_files())
    for _,src in files:
        if not src.is_file():
            raise FileNotFoundError(src)
    with ZipFile(tmp,'w') as archive:
        for name,src in files:
            if name=='pilot/carino.html':
                page=src.read_text().replace('http://127.0.0.1:8765/','../index.html').replace('Edytuj dom','Kolekcja domów')
                archive.writestr(name,page)
            else:
                archive.write(src,name)
    with ZipFile(tmp) as archive:
        if archive.testzip() is not None:
            raise OSError('Błąd kontroli pliku ZIP')
    tmp.replace(output)
    print(output,len(files),'files',output.stat().st_size,'bytes')


if __name__=='__main__':
    build()
