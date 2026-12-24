"""Validate JSON before starting Blender in a new process."""
import argparse
import subprocess
from pathlib import Path
from config.validate import NEWHOUSE, defaults, read, save

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('variant',choices=['base','edited','both','custom','newhouse','newhouse-edited'],nargs='?',default='both')
    p.add_argument('--config',type=Path)
    p.add_argument('--draft',action='store_true')
    p.add_argument('--cpu',action='store_true')
    p.add_argument('--detail',action='store_true')
    args=p.parse_args()
    if bool(args.config) != (args.variant=='custom'):
        p.error('Use custom --config PATH for a custom variant')
    for key in (('base','edited') if args.variant=='both' else [args.variant]):
        folder=ROOT/'pilot/out'/key
        folder.mkdir(parents=True,exist_ok=True)
        if key in ('base','newhouse'):
            data=defaults(NEWHOUSE) if key=='newhouse' else defaults()
        else:
            name='newhouse' if key=='newhouse-edited' else 'carino'
            data=read(args.config or ROOT/f'config/{name}.example.json')
        save(folder/'config.json',data)
        flags=['--'+k for k in ('cpu','draft','detail') if getattr(args,k)]
        subprocess.run(['tools/blender','pilot/scene.py',key,*flags],cwd=ROOT,check=True)
