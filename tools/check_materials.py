"""Validate the pilot library, test borders at native resolution, write repeat previews."""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT/'assets'


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def edges(im):
    # Compare border step with internal steps parallel to that edge (8-bit units).
    pixels = np.asarray(im, dtype=np.uint8)
    for axis in (1, 0):
        rows = np.moveaxis(pixels, axis, 0)
        border = np.abs(rows[0].astype('int16') - rows[-1]).mean()
        steps = []
        for start in range(0, len(rows)-1, 128):
            delta = np.diff(rows[start:start+129].astype('int16'),axis=0)
            steps.extend(np.abs(delta).reshape(len(delta),-1).mean(axis=1))
        yield [round(float(border),3),round(float(np.percentile(steps,99)),3)]


def preview(folder, entry, output):
    maps = entry['maps']
    if not maps:
        return
    w, h = entry['sizeM']
    resolution = (448,round(448*h/w))
    samples = Image.new('RGB',(resolution[0]*2,resolution[1]*4))
    for j,key in enumerate(('color' if 'color' in maps else 'normal','normal')):
        a = Image.open(folder/maps[key]).convert('RGB').resize(resolution,Image.Resampling.LANCZOS)
        for i in range(4):
            samples.paste(a, (resolution[0]*(i%2),resolution[1]*(2*j+i//2)))
    samples.save(output,quality=95,subsampling=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true', help='Refresh QA previews and edge report')
    write = parser.parse_args().write
    model = load(ROOT/'config/carino.model.json')
    required = {key for values in model['materials'].values() for key in values}
    master = load(ASSETS/'catalog.json')
    specs = load(ASSETS/'materials.json')
    checksums = load(ASSETS/'checksums.json')
    assert set(master) == required == set(specs)
    report = {}
    preview_dir = ASSETS/'checks'
    if write:
        preview_dir.mkdir(exist_ok=True)
    for folder in (ASSETS, ASSETS/'web'):
        web = folder != ASSETS
        catalog = load(folder/'catalog.json')
        assert set(catalog) == required
        expected = {'catalog.json'}
        for key,m in catalog.items():
            assert all(m[k] == v for k,v in specs[key].items())
            maps = m['maps']
            if m['source'] != 'local':
                assert m['license']=='CC0-1.0' and m['sourceUrl'].endswith('/'+m['source'])
                assert {'color','normal','roughness'} <= maps.keys()
                assert web or 'height' in maps
            if web:
                assert maps.keys() == master[key]['maps'].keys() - {'height'}
            if not maps:
                assert 0 <= m['roughness'] <= 1 and m['ior'] > 1
            for role,relative in maps.items():
                path = (folder/relative).resolve()
                expected.add(relative)
                assert path.is_relative_to(folder.resolve())
                if not web:
                    assert hashlib.sha256(path.read_bytes()).hexdigest() == checksums[relative]
                with Image.open(path) as im:
                    im.load()
                    if m['source'] != 'local':
                        assert im.width == (1024 if web else 4096)
                        assert abs(im.width/im.height - m['sizeM'][0]/m['sizeM'][1]) < .001
                    if role == 'normal':
                        assert im.mode=='RGB' and im.getchannel('B').resize((1,1)).getpixel((0,0))>180
                    stats = list(edges(im))
                    report[path.relative_to(ASSETS).as_posix()] = stats
                    for border, typical in stats:
                        if border > typical*1.5+2:
                            raise ValueError(f'Check seam: {relative} {stats}')
            if web and write:
                preview(folder,m,preview_dir/f'{key}.jpg')
        if web:
            assert {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()} == expected
    if write:
        (preview_dir/'edges.json').write_text(json.dumps(report,indent=2)+'\n')
    print(len(required),'materials,',len(report),'maps checked')


if __name__ == '__main__':
    main()
