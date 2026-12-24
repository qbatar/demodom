"""Rebuild Carino textures from local CC0 ZIPs, or regenerate web files from masters."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import sys
import json
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'assets'
WEB = ROOT / 'web'
CHANNELS = {'color':'Color', 'normal':'NormalGL', 'roughness':'Roughness',
            'height':'Displacement', 'ao':'AmbientOcclusion'}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def import_zip(source, folder, archive):
    with ZipFile(archive) as z:
        for role, name in CHANNELS.items():
            filename = f'{source}_4K-JPG_{name}.jpg'
            if role == 'ao' and filename not in z.namelist():
                continue
            data = z.read(filename)
            if source == 'RoofingTiles015A' and role == 'roughness':
                # Match the two U boundaries with a 32-texel cosine falloff.
                import io
                a = np.array(Image.open(io.BytesIO(data)), dtype=np.float32)
                correction = (a[:, -1:] - a[:, :1]) * 0.5
                falloff = 0.5 + 0.5*np.cos(np.linspace(0, np.pi, 32))
                a[:, :32] += correction * falloff
                a[:, -32:] -= correction * falloff[::-1]
                Image.fromarray(a.clip(0,255).round().astype('uint8')).save(folder/'roughness.png')
            else:
                (folder/f'{role}.jpg').write_bytes(data)


def seam(m, folder):
    # The ridge runs along V. The first and last texels are on the flat surface.
    n = 2048
    width = m['sizeM'][0]
    dist = np.abs((np.arange(n)+0.5)/n-0.5)*width
    a, b = [m['profile'][key]/2 for key in ('crownWidthM','baseWidthM')]
    t = np.clip((b-dist)/(b-a), 0, 1)
    z = t*t*(3-2*t)
    slope = np.gradient(z*m['heightRangeM'], width/n)
    normals = np.stack([-slope, np.zeros(n), np.ones(n)],axis=1)
    normals /= np.linalg.norm(normals,axis=1,keepdims=True)
    for name, row in [('height', z), ('normal', normals*.5+.5)]:
        pixels = np.repeat(row[None], 8, axis=0)
        Image.fromarray(np.rint(pixels*255).astype('uint8')).save(folder/f'{name}.png')


def web_copy(src, dst, kind):
    with Image.open(src) as im:
        if src.suffix == '.png' and src.parent.name == 'metal-seam':
            dst.write_bytes(src.read_bytes())
            return
        im.thumbnail((1024,1024), Image.Resampling.LANCZOS)
        if kind == 'normal':
            # Avoid chroma subsampling and renormalize tangent-space vectors.
            v = np.asarray(im, dtype='float32') / 127.5 - 1
            v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)
            im = Image.fromarray(np.rint((v+1)*127.5).astype('uint8'))
        im.save(dst, lossless=kind == 'normal', quality=89, method=4)


def build(archives=None):
    materials = json.loads((ROOT/'materials.json').read_text())
    web, hashes = {}, {}
    WEB.mkdir(exist_ok=True)
    for key, m in materials.items():
        src = m['source']
        remote = src != 'local'
        master = ROOT/'master'/key
        if remote or 'profile' in m:
            master.mkdir(parents=True, exist_ok=True)
            if remote and archives:
                import_zip(src, master, archives/f'{src}.zip')
            if not remote:
                seam(m, master)
        if remote:
            m.update(license='CC0-1.0', sourceUrl=f'https://ambientcg.com/a/{src}',
                     downloadUrl=f'https://ambientcg.com/get?file={src}_4K-JPG.zip')
        m['maps'] = {}
        web[key] = {**m, 'maps':{}}
        for path in sorted(master.glob('*')):
            role = path.stem
            if role not in CHANNELS or path.suffix not in ('.jpg','.png'):
                continue
            m['maps'][role] = path.relative_to(ROOT).as_posix()
            hashes[m['maps'][role]] = sha256(path.read_bytes()).hexdigest()
            if role == 'height':
                continue
            dest = WEB/key/(role+('.png' if key=='metal-seam' else '.webp'))
            dest.parent.mkdir(exist_ok=True)
            web_copy(path, dest, role)
            web[key]['maps'][role] = dest.relative_to(WEB).as_posix()
        if remote and not {'color','roughness','normal','height'} <= m['maps'].keys():
            raise ValueError(f'Missing maps for {src}')
    write(ROOT/'catalog.json', materials)
    write(ROOT/'checksums.json', hashes)
    write(WEB/'catalog.json', web)


if __name__ == '__main__':
    build(Path(sys.argv[1]) if len(sys.argv)>1 else None)
