"""Serialize the shared preview geometry. Coordinates in Y-up metres, UVs in metres."""
import json
import struct
from functools import lru_cache
from config.options import SHAPE
from config.validate import MODELS, validate
from pilot.geometry import make_sample


def triangles(n):
    if n == 42:
        # Annular gutter end: join corresponding inner and outer arcs.
        for i in range(20):
            yield i, i+1, 40-i
            yield i, 40-i, 41-i
    else:
        for i in range(1,n-1):
            yield 0,i,i+1


def encode(config):
    validate(config)
    # Only these finishes affect vertex positions or the orientation of the UVs.
    shape={k:config[k] for k in ('modelId','dimensions','openings')}
    shape['options']={k:v for k,v in config.get('options',{}).items() if k in SHAPE}
    shape['finishes']={key:{'material':config['finishes'][key]['material']}
                       for key in ('roof','gables','entry-door')}
    return packet(json.dumps(shape,sort_keys=True,separators=(',',':')))


@lru_cache(maxsize=12)
def packet(key):
    config=json.loads(key)
    sample=make_sample(MODELS[config['modelId']],config,detail=False)
    parts=[]
    chunks=[]
    row=struct.Struct('<fffff').pack
    for (name,zone,_),mesh in sample.meshes.items():
        start=len(chunks)
        for face,uv in zip(mesh.faces,mesh.uv):
            vertices=[]
            for idx,(u,v) in zip(face,uv):
                x,y,z=mesh.vertices[idx]
                vertices.append(row(x,z,-y,u,v))
            if len(face)==4:
                a,b,c,d=vertices
                chunks.extend((a,b,c,a,c,d))
            else:
                for tri in triangles(len(face)):
                    chunks.extend(vertices[i] for i in tri)
        if len(chunks)>start:
            parts.append([name,zone,len(chunks)-start])
    header=json.dumps(parts,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    return struct.pack('<I',len(header))+header+b''.join(chunks)
