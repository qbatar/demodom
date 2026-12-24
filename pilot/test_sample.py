"""Numerical acceptance checks on both the generated mesh and exported GLBs."""
import itertools
import json
from pathlib import Path
import struct
import unittest
import numpy as np
from config.validate import MODEL, ROOT, defaults, read, validate
from config.carino import opening_center, to_web
from .geometry import Sample

OUT=Path(__file__).parent/'out'
KEYS=tuple(defaults()['openings'])


def points(sample,name):
    return np.array([v for (part,_,_),m in sample.meshes.items() if part==name for v in m.vertices])


def glb(path):
    raw=path.read_bytes()
    magic,version,size,length,tag=struct.unpack_from('<4sIII4s',raw)
    if (magic,version,size,tag)!=(b'glTF',2,len(raw),b'JSON'):
        raise ValueError('Bad GLB header')
    doc=json.loads(raw[20:20+length])
    def values(index):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        n={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        fmt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
        start=28+length+view.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(raw,fmt,a['count']*n,start).reshape(-1,n)
    return doc,values


def hits(triangles,u,z):
    # Project the two wall faces into the facade plane, discarding edge-on triangles.
    a,b,c=triangles.transpose(1,0,2)
    def cross(p,q):
        return p[:,0]*q[:,1]-p[:,1]*q[:,0]
    det=cross(b-a,c-a)
    good=np.abs(det)>1e-8
    s=cross((u,z)-a,c-a)[good]/det[good]
    t=cross(b-a,(u,z)-a)[good]/det[good]
    return np.any((s>=-1e-6)&(t>=-1e-6)&(s+t<=1+1e-6))


class Geometry(unittest.TestCase):
    def test_extremes(self):
        for config in (defaults(),read(ROOT/'carino.example.json')):
            for dimensions in itertools.product(*MODEL['limits'].values()):
                d=dict(zip(MODEL['limits'],dimensions))
                trial={**config,'dimensions':d}
                validate(trial)
                sample=Sample(MODEL,trial)
                for key in KEYS:
                    o=trial['openings'][key]
                    vertices=points(sample,key+'.frame')
                    axis=int(o['wall'] in ('right','entry'))
                    expected=opening_center(MODEL,d,o)
                    for i,size in ((axis,o['width']),(2,o['height'])):
                        self.assertAlmostEqual(np.ptp(vertices[:,i]),size)
                        self.assertAlmostEqual((vertices[:,i].min()+vertices[:,i].max())/2,expected[i])
                deck=points(sample,'roof.deck')
                self.assertAlmostEqual(max(deck[:,1]),d['depth']+2.08)
                # The underside passes through the side wall at x = width.
                z=max(points(sample,'wall.right')[:,2])
                right=deck[deck[:,0]>d['width']]
                self.assertAlmostEqual(min(right[:,0]+right[:,2])-d['width'],z)
                for (name,zone,_),mesh in sample.meshes.items():
                    if name.startswith('wall.') or name in ('gable.gables','rear-gable.gables'):
                        for f,uv in zip(mesh.faces,mesh.uv):
                            for j in range(len(f)):
                                a,b=mesh.vertices[f[j-1]],mesh.vertices[f[j]]
                                self.assertAlmostEqual(np.linalg.norm(np.subtract(a,b)),
                                                       np.linalg.norm(np.subtract(uv[j-1],uv[j])))

    def test_collision_and_relocation(self):
        bad=defaults()
        bad['openings']['dining']['offset']=bad['openings']['kitchen']['offset']
        with self.assertRaisesRegex(ValueError,'kolizja'):
            Sample(MODEL,bad)
        bad=defaults()
        bad['openings']['utility']['wall']='entry'
        with self.assertRaisesRegex(ValueError,'utility.wall'):
            validate(bad)

    def test_corner_and_pipe_clearances(self):
        for key, bad, good in [('kitchen',.85,1.09),('dining',6.8,6.54),
                                ('entrance',.61,.77),('utility',.85,1.01),('utility',3.95,3.79)]:
            config=defaults()
            config['openings'][key]['offset']=bad
            with self.assertRaisesRegex(ValueError,'rurą|przylegającej'):
                validate(config)
            config['openings'][key]['offset']=good
            validate(config)
            sample=Sample(MODEL,config)
            if key in ('kitchen','dining'):
                sill=points(sample,key+'.sill')
                self.assertGreaterEqual(min(sill[:,1]),sample.b+.22+.055)
                self.assertLessEqual(max(sill[:,1]),sample.depth-.24-.055)
        config=defaults()
        config['openings']['dining']['offset']=6.54
        config['dimensions']['depth']-=.01
        with self.assertRaisesRegex(ValueError,'rurą'):
            validate(config)

    def test_roof_opening_and_lods(self):
        for config in (defaults(),read(ROOT/'carino.example.json')):
            for choices in itertools.product(*MODEL['limits'].values()):
                trial={**config,'dimensions':dict(zip(MODEL['limits'],choices))}
                hi,lo=(Sample(MODEL,trial,detail=flag) for flag in (True,False))
                for part in ('rooflight.frame','rooflight.pane','roof.deck','gutter','pipe','chimney',
                             'entrance.frame','utility.frame','kitchen.frame','dining.frame','loft.frame'):
                    np.testing.assert_allclose(points(hi,part),points(lo,part))
                if trial['finishes']['roof']['material']=='tile-flat':
                    self.assertGreater(len(points(hi,'roof.tiles')),20*len(points(lo,'roof.tiles')))
                for sample in (hi,lo):
                    # Down-slope and ridge-parallel coordinates of every solid in the right roof.
                    for part in ('roof.deck','roof.membrane','roof.tiles','roof.panels','roof.seams','roof.fold'):
                        p=points(sample,part).reshape((-1,8,3))
                        p=p[p[:,:,0].mean(axis=1)>sample.w/2]
                        if not len(p):
                            continue
                        t=(p[:,:,0]-sample.w/2 + sample.ridge-p[:,:,2])/np.sqrt(2)
                        y=p[:,:,1]
                        ct=(sample.w/2+.63)*np.sqrt(2)-2.06
                        cy=sample.depth*.52
                        clear=((t.max(axis=1)<=ct-.59+1e-6)|(t.min(axis=1)>=ct+.59-1e-6)|
                               (y.max(axis=1)<=cy-.39+1e-6)|(y.min(axis=1)>=cy+.39-1e-6))
                        self.assertTrue(clear.all(),part)
                    p=points(sample,'rooflight.frame')
                    self.assertAlmostEqual(np.ptp(p[:,1]),.784)
                    self.assertAlmostEqual(np.ptp(p[:,0]-p[:,2])/np.sqrt(2),1.184)

    def test_reveal_clearance(self):
        for config in (defaults(),read(ROOT/'carino.example.json')):
            w=config['dimensions']['width']
            h=config['dimensions']['wallHeight']
            config['openings']['loft']['offset']=2.96+2.2+.25-h+.75
            validate(config)
            sample=Sample(MODEL,config)
            for x,_,z in points(sample,'loft.head'):
                self.assertLess(z,sample.soffit+min(x,w-x))

    def test_drainage_normals_in_glb(self):
        # A closed mesh with outward-facing triangles has positive signed volume.
        for key in ('base','edited'):
            doc,values=glb(OUT/key/'carino.glb')
            nodes={n['name']:n for n in doc['nodes']}
            for name in ('gutter','gutter.bracket','gutter.end','pipe','pipe.outlet'):
                with self.subTest(variant=key,part=name):
                    for prim in doc['meshes'][nodes[name]['mesh']]['primitives']:
                        vertices=values(prim['attributes']['POSITION']).astype(np.float64)
                        indices=values(prim['indices']).reshape(-1,3)
                        a,b,c=vertices[indices].transpose(1,0,2)
                        volume=(a*np.cross(b,c)).sum()/6
                        self.assertGreater(volume,0)

    def test_rear_openings(self):
        for config in (defaults(),read(ROOT/'carino.example.json')):
            for name,new_offset in [('terrace',2.97),('balcony-left',3.24),('balcony-right',3.55)]:
                c=defaults()
                c['openings'][name]['offset']=new_offset
                validate(c)
                for flag in (True,False):
                    sample=Sample(MODEL,c,detail=flag)
                    o=c['openings'][name]
                    x,y,z=opening_center(MODEL,c['dimensions'],o)
                    # No wall triangles over any opening, including backing strips behind boards.
                    for (part,zone,_),mesh in sample.meshes.items():
                        if part not in ('wall.rear','rear-gable.trim','rear-gable.gables'):continue
                        for face in mesh.faces:
                            pt=np.array([mesh.vertices[k] for k in face])[:,[0,2]]
                            tris=np.array([[pt[0],pt[j-1],pt[j]] for j in range(2,len(pt))])
                            self.assertFalse(hits(tris,x,z),part)
                    post=points(sample,'balcony.handrail')
                    self.assertTrue(np.all(post[:,2]<sample.soffit+np.minimum(post[:,0],sample.w-post[:,0])))
                    self.assertTrue(np.all(points(sample,'balcony.deck')[:,1]<sample.depth+2.08))
            c=defaults()
            c['openings']['terrace']['offset']=1.45
            with self.assertRaisesRegex(ValueError,'bocznej'):validate(c)
            c['openings']['terrace']['offset']=1.46
            validate(c)

    def test_chimney_clearance(self):
        for key,limit,trim,stone in [('terrace',3.71,'sill','foot'),('balcony-right',4.46,'reveal','stack')]:
            c=defaults()
            c['openings'][key]['offset']=limit
            validate(c)
            for detail in (False,True):
                sample=Sample(MODEL,c,detail=detail)
                self.assertGreater(min(points(sample,key+'.'+trim)[:,0]),max(points(sample,'hearth.'+stone)[:,0]))
            for off in (limit+.001,limit+.04):
                c['openings'][key]['offset']=off
                with self.assertRaisesRegex(ValueError,'komina'):validate(c)

    def test_glb(self):
        for key in ('base','edited'):
            folder=OUT/key
            config=read(folder/'config.json')
            self.assertEqual(config,defaults() if key=='base' else read(ROOT/'carino.example.json'))
            doc,values=glb(folder/'carino.glb')
            self.assertTrue(all('bufferView' in img for img in doc['images']))
            nodes={n['name']:n for n in doc['nodes']}
            self.assertEqual(set(config['finishes'])-{n['extras']['zone'] for n in doc['nodes']},set())
            for n in doc['nodes']:
                zone=n['extras']['zone']
                if zone in config['finishes']:
                    self.assertEqual(n['extras']['materialId'],config['finishes'][zone]['material'])
            for name in ('roof','facade'):
                pbr=next(m for m in doc['materials'] if m['name']==name)['pbrMetallicRoughness']
                self.assertIn('baseColorFactor',pbr)
            def primitive(part):
                return doc['meshes'][nodes[part]['mesh']]['primitives'][0]
            # Project into the slope plane after the Blender-to-glTF axis change.
            w=config['dimensions']['width']
            centre=values(primitive('rooflight.pane')['attributes']['POSITION']).mean(axis=0)
            for part in ('roof.deck','roof.membrane','roof.tiles' if key=='base' else 'roof.panels'):
                prim=primitive(part)
                v=values(prim['attributes']['POSITION'])
                tris=v[values(prim['indices']).reshape(-1,3)]
                tris=tris[tris[:,:,0].mean(axis=1)>w/2]-centre
                plane=np.stack(((tris[:,:,0]-tris[:,:,1])/np.sqrt(2),tris[:,:,2]),axis=-1)
                for t,y in itertools.product((-.56,0,.56),(-.36,0,.36)):
                    self.assertFalse(hits(plane,t,y),part)
                self.assertTrue(hits(plane,.68,.11),part)
            for k in KEYS:
                o=config['openings'][k]
                expected=to_web(opening_center(MODEL,config['dimensions'],o))
                v=values(primitive(k+'.frame')['attributes']['POSITION'])
                axis=2 if o['wall'] in ('entry','right') else 0
                for i,size in ((axis,o['width']),(1,o['height'])):
                    self.assertAlmostEqual(np.ptp(v[:,i]),size,places=5)
                    self.assertAlmostEqual((v[:,i].min()+v[:,i].max())/2,expected[i],places=5)
            for name,axis,probes in [('front',0,[(1.45,1.88),(2,1.88),(2.96,1.88)]),
                                      ('entry',2,[(-.67,1),(-1.25,1),(-1.69,1)])]:
                prim=primitive('wall.'+name)
                v=values(prim['attributes']['POSITION'])
                tris=v[values(prim['indices']).reshape(-1,3)][:,:,[axis,1]]
                occ=[bool(hits(tris,*p)) for p in probes]
                self.assertEqual(occ,[False,False,True] if (key=='base')==(name=='front') else [True,False,False])
                self.assertTrue(hits(tris,probes[1][0],2.52 if name=='front' else 2.21))
