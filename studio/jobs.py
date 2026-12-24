"""Validated, content-addressed render recipes. One isolated Blender at a time."""
from pathlib import Path
from copy import deepcopy
from math import sin,cos,tau,dist,isfinite
from hashlib import sha256
from threading import Lock, Thread
import json
import os
import sys
import subprocess
import re
from config.validate import validate,save,MODELS
from config.options import SHAPE,EXTRA,fields

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'studio/renders'
VERSION=2
# frame count, width, samples
SPIN={'preview':(36,1200,20),'fine':(72,1800,56)}
STILL={'preview':(1800,56),'fine':(2880,128),'ultra':(3840,160)}
FRONT={
    'carino':dict(eye=[13.8,1.58,13.7],target=[3.74,1.58,-2.69],lens=39,shift=.124,aspect=1.5),
    'newhouse':dict(eye=[-10.4,1.61,15.8],target=[6.9,1.61,-6.1],lens=36,shift=.074,aspect=1.5)
}


def recipe(request):
    if not isinstance(request,dict):
        raise ValueError('Brak ustawień')
    config=request.get('config')
    validate(config)
    if 'options' in config:
        # Keep pricing and installation notes out of the expensive Cycles cache key.
        model=MODELS[config['modelId']]
        spec=fields(model)
        visual=set(SHAPE)|{field for _,field,_ in EXTRA.values() if field}
        opts={k:v for k,v in config['options'].items() if k in visual and v!=spec.get(k,{}).get('default')}
        config=dict(config,options=opts)
        if not opts and model['defaults']['openings']==config['openings']:
            del config['options']
            config['schemaVersion']=1
    lighting=request.get('timeOfDay','day')
    if lighting not in ('day','evening'):
        raise ValueError('Nieznana pora dnia')
    kind=request.get('kind')
    quality=request.get('quality')
    if kind not in ('spin','still') or not isinstance(quality,str) or quality not in (SPIN if kind=='spin' else STILL):
        raise ValueError('Nieznany tryb wizualizacji')
    if kind=='spin':
        n,width,samples=SPIN[quality]
        d=config['dimensions']
        x,z=d['width']/2,-d['depth']/2-.62
        hip=config['modelId']=='newhouse'
        radius=33 if hip else 22
        if hip:z=-d['depth']/2
        frames=[]
        for i in range(n):
            angle=(-.62 if hip else .56)+tau*i/n
            frames.append(dict(eye=[x+radius*sin(angle),6.1 if hip else 5.35,z+radius*cos(angle)],target=[x,2.95 if hip else 3.05,z],
                               lens=39,shift=0,size=[width,width*2//3],samples=samples))
    else:
        pose=request.get('pose')
        if not isinstance(pose,dict):
            raise ValueError('Brak kamery')
        def valid(n,lo,hi):
            return type(n) in (float,int) and lo<=n<=hi and isfinite(n)
        for key in ('eye','target'):
            v=pose.get(key)
            if not isinstance(v,list) or len(v)!=3 or not all(valid(a,-65,65) for a in v):
                raise ValueError('Nieprawidłowa pozycja kamery')
        if not 1<=dist(pose['eye'],pose['target'])<=50:
            raise ValueError('Nieprawidłowy dystans')
        for k,a,b in [('lens',2,100),('shift',-.3,.3),('aspect',.15,10)]:
            if not valid(pose.get(k),a,b):
                raise ValueError('Nieprawidłowe parametry obiektywu')
        camera={k:pose[k] for k in ('eye','target','lens','shift')}
        aspect=pose['aspect']
        frames=[dict(**camera,size=[round(w*min(1,aspect)),round(w/max(1,aspect))],samples=s)
                for w,s in [(750,6),STILL[quality]]]
    # Freeze the settings at submission even when an in-process caller edits the request.
    # Invalidate renders using revised exterior details. Retain the shipped base spins and posters.
    revision=3 if config['schemaVersion']==2 else VERSION
    return deepcopy(dict(version=revision,timeOfDay=lighting,kind=kind,quality=quality,config=config,frames=frames))


def _digest(spec):
    return sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:24]


def job_id(spec):
    # Windows and Linux sin/cos differ in the last bits. Match the two published
    # tours by rounded camera positions, keeping all existing cache URLs intact.
    if spec['kind']=='spin' and spec['quality']=='preview':
        frames=[dict(f,eye=[round(x,9) for x in f['eye']]) for f in spec['frames']]
        published={
            '0942d487dc02f6e0b58b9f67':'2e191ada248aadc4b149596a',
            'ded92959da0a49f6cd745bc9':'2d22394ec1164405b2b7ccb9',
        }
        key=published.get(_digest(dict(spec,frames=frames)))
        if key:
            return key
    return _digest(spec)


def folder(key):
    if not re.fullmatch('[a-f0-9]{24}',key):
        raise ValueError('Nieprawidłowy identyfikator')
    return OUT/key


def prepare(spec):
    path=folder(job_id(spec))
    path.mkdir(parents=True,exist_ok=True)
    save(path/'config.json',spec['config'])
    (path/'recipe.json').write_text(json.dumps(spec))
    (path/'stop').unlink(missing_ok=True)
    return path


def windows_blender():
    program_files=Path(os.environ.get('ProgramW6432') or os.environ.get('ProgramFiles', 'C:/Program Files'))
    default=program_files/'Blender Foundation'/'Blender 5.3'/'blender.exe'
    exe=Path(os.environ.get('FORMA_BLENDER') or default)
    if exe.is_absolute() and exe.is_file():
        return exe
    return None


def launch(path):
    command=['tools/blender','pilot/scene.py','studio',path.name]
    if sys.platform=='win32':
        exe=windows_blender()
        if not exe:
            raise FileNotFoundError('Blender 5.3')
        command=[str(exe),'--background','--factory-startup','--python-exit-code','1',
                 '--python',str(ROOT/'pilot/scene.py'),'--','studio',path.name,'--auto-device']
    with (path/'blender.log').open('ab') as log:
        process=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        return process.returncode


class Queue:
    def __init__(self):
        self.lock=Lock()
        self.pending=None
        self.active=None
        self.failed=set()

    def status(self,key):
        path=folder(key)
        file=path/'recipe.json'
        if not file.exists():
            raise ValueError('Nie znaleziono renderu')
        spec=json.loads(file.read_text())
        total=len(spec['frames'])
        count=0
        while count<total and (path/f'{count:03}.png').is_file():
            count+=1
        state='done' if count==total else 'error' if key in self.failed else (
            'stopped' if (path/'stop').exists() else 'rendering' if self.active==key else
            'waiting' if self.pending==key else 'stopped')
        return dict(id=key,state=state,count=count,total=total,kind=spec['kind'],quality=spec['quality'])

    def submit(self,request):
        spec=recipe(request)
        key=job_id(spec)
        with self.lock:
            path=folder(key)
            if (path/'recipe.json').is_file():
                report=self.status(key)
                if report['state'] in ('done','rendering','waiting'):
                    return report
            if sys.platform=='win32' and not windows_blender():
                raise ValueError('Do nowego renderu potrzebny jest Blender 5.3. Instrukcję znajdziesz w CZYTAJ.txt.')
            if key==self.active:
                raise ValueError('Trwa zatrzymywanie. Ponów po zakończeniu bieżącej klatki.')
            if self.pending and self.pending!=key:
                raise ValueError('Kolejka jest zajęta. Zaczekaj na zwolnienie karty.')
            prepare(spec)
            self.failed.discard(key)
            self.pending=key
            if self.active is None:
                self.next()
            return self.status(key)

    def next(self):
        if self.pending:
            self.active,self.pending=self.pending,None
            Thread(target=self.run,args=(self.active,),daemon=True).start()

    def run(self,key):
        try:
            code=launch(folder(key))
        except OSError:
            code=1
        with self.lock:
            self.active=None
            if code or (not (folder(key)/'stop').exists() and self.status(key)['state']!='done'):
                self.failed.add(key)
            self.next()

    def stop(self,key):
        with self.lock:
            if key==self.active or key==self.pending:
                (folder(key)/'stop').touch()
                if self.pending==key:
                    self.pending=None
            return self.status(key)


if __name__=='__main__':
    import argparse
    from config.validate import defaults,MODELS
    parser=argparse.ArgumentParser()
    parser.add_argument('model',choices=MODELS,nargs='?',default='carino')
    parser.add_argument('--poster',action='store_true',help='Render the front camera at 3840 px')
    args=parser.parse_args()
    settings=dict(kind='still',quality='ultra',pose=FRONT[args.model]) if args.poster else dict(kind='spin',quality='preview')
    path=prepare(recipe(dict(config=defaults(MODELS[args.model]),**settings)))
    print(path,flush=True)
    raise SystemExit(launch(path))
