"""Reproduce the exterior detail studies with the same Cycles cameras for each revision."""
from pathlib import Path
from shutil import copyfile
import argparse
from studio.jobs import prepare,launch
from config.validate import MODELS,defaults,read,save

OUT=Path(__file__).parent/'out'/'exterior'

def variant(key):
    if key=='loft':return read(OUT.parent/'check8-loft'/'config.json')
    nh=key in ('gable','mono')
    c=defaults(MODELS['newhouse' if nh else 'carino'])
    o=dict(shape={'hip':'Kopertowy','gable':'Dwuspadowy','flat':'Płaski','mono':'Jednospadowy'}[key],
           lights=2,soffit='Drewno',doorStyle='Z przeszkleniem',shades='Żaluzje',shadeDrop=32)
    if nh:
        o.update(gates='Dwie pojedyncze',unshaded=['corner'],splits=['corner'],pitch=24)
    else:
        o.update(shutters=['utility'],splits=['utility'],pitch=39)
    if key in ('gable','mono'):
        c['finishes']['roof']=dict(material='metal-seam',color='#414B54')
    return dict(c,options=o,schemaVersion=2)

def shots(key):
    if key=='loft':return [('roof',[12,7.6,1.8],[6.24,5.04,-2.16],44)]
    if key in ('gable','mono'):
        return [('roof',[-10,12,17],[6.9,3.8,-5],36),
                ('door',[2.3,1.55,2.4],[4.3,1.33,-3.3],39),
                ('gate',[6.4,1.55,6.6],[10.7,1.27,0],41)]
    return [('roof',[14,11,10],[3.6,4.6,-4.2],40),
            ('window',[-.27,2.5,4.2],[1.94,1.84,0],47)]

def render(key,revision='after'):
    out=OUT/key
    out.mkdir(exist_ok=True,parents=True)
    data=variant(key)
    save(out/'config.json',data)
    views=shots(key)[:1] if key in ('flat','mono') else shots(key)
    frames=[dict(eye=eye,target=target,shift=0,lens=lens,size=[1280,832],samples=20)
            for name,eye,target,lens in views]
    # A new generator revision must not silently reuse the original comparison frames.
    from hashlib import sha256
    source=sha256()
    for path in sorted(Path(__file__).parent.glob('*.py')):
        if not path.name.startswith('test_'):source.update(path.read_bytes())
    folder=prepare(dict(config=data,kind='study',timeOfDay='day',quality='study',
                        revision=source.hexdigest()[:16],frames=frames))
    print(folder,flush=True)
    if launch(folder):raise RuntimeError(folder/'blender.log')
    for i,(name,*_) in enumerate(views):
        copyfile(folder/f'{i:03}.png',out/f'{name}-{revision}.png')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('revision',choices=['after','review'])
    parser.add_argument('cases',choices=['hip','gable','mono','flat','loft'],nargs='+')
    args=parser.parse_args()
    for key in args.cases:render(key,args.revision)
