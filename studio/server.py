"""Loopback-only local studio. Run from repository root with python3 -B -m studio.server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
import gzip
import json
import mimetypes
import re
import sys
import traceback
from pathlib import Path
from urllib.parse import urlsplit
from config.validate import MODELS, defaults, read, unique_object, finite, validate
from config.options import fields,SHAPE,EXTRA
from .mesh import encode
from .jobs import folder,Queue,FRONT,recipe,job_id

QUEUE=Queue()

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PUBLIC=HERE/'public'
LIB=HERE/'node_modules'
WEB=ROOT/'assets/web'
THREE=LIB/'three'
FILES={'/':PUBLIC/'index.html','/demo':PUBLIC/'demo.html','/obrot':HERE/'obrot.html','/three.module.min.js':THREE/'build/three.module.min.js',
       '/three.core.min.js':THREE/'build/three.core.min.js',
       '/OrbitControls.js':THREE/'examples/jsm/controls/OrbitControls.js'}
for base,prefix in [(PUBLIC,'/'),(WEB,'/maps/')]:
    for path in base.rglob('*'):
        if path.is_file() and path.suffix in {'.webp','.png','.jpg','.html','.css','.js','.json','.svg'}:
            FILES[prefix+path.relative_to(base).as_posix()]=path
for path in (LIB/'@fontsource-variable/manrope/files').glob('*-wght-normal.woff2'):
    FILES['/'+path.name]=path
for key in ('base','edited','newhouse','newhouse-edited'):
    FILES['/reference/'+key+'.png']=ROOT/'pilot/out'/key/'front.png'
FILES['/carino']=FILES['/newhouse']=ROOT/'pilot/carino.html'
EXTERIOR=ROOT/'pilot/out/exterior'
FILES['/detale/']=EXTERIOR/'index.html'
for case,parts in [('hip',['roof','window']),('gable',['roof','door','gate']),('mono',['roof']),('flat',['roof'])]:
    FILES[f'/detale/{case}/config.json']=EXTERIOR/case/'config.json'
    for part in parts:
        for stage in (['after'] if case in ('flat','mono') else ['before','after']):
            filename=f'{case}/{part}-{stage}.png'
            FILES['/detale/'+filename]=EXTERIOR/filename
for view in ('garden','front','garden-evening','front-evening','terrace','detail','roof'):
    for name in ('base','newhouse'):
        FILES[f'/out/{name}/{view}.png']=ROOT/'pilot/out'/name/(view+'.png')
for size in ('min','max','newhouse-min','newhouse-max'):
    FILES[f'/out/{size}/garden-draft.png']=ROOT/'pilot/out'/size/'garden-draft.png'
catalog=json.loads((WEB/'catalog.json').read_text())
START={key:dict(extra=EXTRA,fields=fields(m),shapeKeys=SHAPE,front=FRONT[key],base=defaults(m),edited=read(ROOT/f'config/{key}.example.json'),
                reference=m['reference'],geometry=m['geometry'],limits=m['limits'],
                zones=m['materials'],catalog=catalog) for key,m in MODELS.items()}


for name,m in MODELS.items():
    poster=recipe(dict(config=defaults(m),kind='still',quality='ultra',pose=FRONT[name]))
    FILES[f'/poster/{name}.png']=folder(job_id(poster))/'001.png'


class Handler(BaseHTTPRequestHandler):
    def reply(self,body,kind='application/json',status=200,cache=False):
        if kind=='application/json' and not isinstance(body,bytes):
            body=json.dumps(body,ensure_ascii=False).encode()
        binary=kind=='application/octet-stream'
        compressed=binary and any(v.strip()=='gzip' for v in self.headers.get('Accept-Encoding','').split(','))
        if compressed:
            body=gzip.compress(body,compresslevel=1,mtime=0)
        self.send_response(status)
        if binary:
            self.send_header('Vary','Accept-Encoding')
        if compressed:
            self.send_header('Content-Encoding','gzip')
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','private, max-age=3600' if cache else 'no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(body)

    def serve(self,post):
        host=self.headers.get('Host','')
        port=self.server.server_port
        if host not in (f'127.0.0.1:{port}',f'localhost:{port}') or self.headers.get('Origin',f'http://{host}')!=f'http://{host}':
            return self.reply({'error':'Tylko dostęp lokalny'},status=403)
        path=urlsplit(self.path).path
        if post:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=32768 or self.headers.get_content_type()!='application/json':
                raise ValueError('Nieprawidłowy format lub rozmiar danych')
            body=json.loads(self.rfile.read(length),object_pairs_hook=unique_object,parse_float=finite,parse_constant=finite)
            if path=='/api/validate':
                validate(body)
                return self.reply({'valid':True})
            if path=='/api/mesh':
                return self.reply(encode(body),'application/octet-stream')
            if path=='/api/render':
                return self.reply(QUEUE.submit(body))
            if path.startswith('/api/stop/'):
                return self.reply(QUEUE.stop(path.removeprefix('/api/stop/')))
        else:
            if path in ('/api/model','/api/model/newhouse'):
                return self.reply(START['newhouse' if path.endswith('/newhouse') else 'carino'])
            if path.startswith('/api/job/'):
                with QUEUE.lock:
                    return self.reply(QUEUE.status(path.removeprefix('/api/job/')))
            result=re.fullmatch('/api/frame/([0-9a-f]{24})/([0-9]{3}[.]png)',path)
            if result:
                frame=folder(result[1])/result[2]
                if frame.is_file():
                    return self.reply(frame.read_bytes(),'image/png',cache=True)
            file=FILES.get(path)
            if file and file.is_file():
                return self.reply(file.read_bytes(),mimetypes.guess_type(file)[0] or 'application/octet-stream',
                                  cache=not path.startswith('/reference/') and file.suffix in ('.jpg','.png','.webp','.woff2'))
        return self.reply({'error':'Brak zasobu'},status=404)

    def dispatch(self,post):
        try:
            self.serve(post)
        except (BrokenPipeError,ConnectionResetError):
            pass
        except (ValueError,RecursionError) as e:
            self.reply({'error':str(e)[:280]},status=422)
        except Exception:
            traceback.print_exc()
            self.reply({'error':'Błąd serwera. Sprawdź terminal.'},status=500)
    def do_GET(self):
        self.dispatch(False)
    def do_POST(self):
        self.dispatch(True)
    def log_message(self,format,*args):
        if len(args)>1 and str(args[1]) not in ('200','304'):
            super().log_message(format,*args)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args()
    if not FILES['/three.module.min.js'].is_file():
        sys.exit('Uruchom npm ci --prefix studio')
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'Forma  http://127.0.0.1:{server.server_port}',flush=True)
        server.serve_forever()
