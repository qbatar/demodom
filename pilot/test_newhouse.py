"""Plan, rendered geometry and exported glTF for the second project."""
from itertools import product
from unittest import TestCase
import numpy as np
from config.validate import NEWHOUSE as MODEL, ROOT, defaults, read, validate
from config.carino import opening_center, ridge_z, to_web, walls
from .geometry import make_sample
from .test_sample import OUT, points, hits, glb
from studio.test_studio import packet
from studio.jobs import recipe, job_id


class NewHouseTest(TestCase):
    def test_extremes(self):
        for config in (defaults(MODEL),read(ROOT/'newhouse.example.json')):
            for sizes in product(*MODEL['limits'].values()):
                d=dict(zip(MODEL['limits'],sizes))
                trial={**config,'dimensions':d}
                validate(trial)
                sample=make_sample(MODEL,trial,detail=False)
                self.assertAlmostEqual(max(points(sample,'ridge')[:,2]),ridge_z(MODEL,d))
                self.assertEqual(len(points(sample,'hip.cap')),32)
                for key,o in trial['openings'].items():
                    frame=points(sample,key+'.frame')
                    origin,end=sample.segments[o['wall']]
                    axis=int(origin[0]==end[0])
                    center=opening_center(MODEL,d,o)
                    for i,size in ((axis,o['width']),(2,o['height'])):
                        self.assertAlmostEqual(np.ptp(frame[:,i]),size)
                        self.assertAlmostEqual((frame[:,i].min()+frame[:,i].max())/2,center[i])
        self.assertAlmostEqual(ridge_z(MODEL,defaults(MODEL)['dimensions'])+.32,7.79,places=3)

    def test_limits_and_collisions(self):
        for k,o in defaults(MODEL)['openings'].items():
            c=defaults(MODEL)
            c['openings'][k]['offset']=o['width']/2
            with self.assertRaisesRegex(ValueError,'narożnika'):
                validate(c)
        c=defaults(MODEL)
        c['openings']['slot-2']['offset']=1.7
        with self.assertRaisesRegex(ValueError,'kolizja'):
            validate(c)
        c['modelId']='carino'
        with self.assertRaises(ValueError):
            validate(c)

    def test_corner_and_pipe(self):
        c=defaults(MODEL)
        sample=make_sample(MODEL,c)
        a,b=[points(sample,key+'.frame') for key in ('corner','kitchen-side')]
        overlap=np.minimum(a.max(0),b.max(0))-np.maximum(a.min(0),b.min(0))
        self.assertLessEqual(min(overlap),1e-8)
        c['openings']['slot-1']['offset']=.54
        with self.assertRaisesRegex(ValueError,'narożnika'):
            validate(c)
        c['openings']['slot-1']['offset']=.66
        s=make_sample(MODEL,c)
        self.assertGreater(min(points(s,'slot-1.sill')[:,1]),.37+.052)

    def test_export_and_openings(self):
        for name in ('newhouse','newhouse-edited'):
            config=read(OUT/name/'config.json')
            doc,values=glb(OUT/name/'newhouse.glb')
            self.assertTrue(all('bufferView' in img for img in doc['images']))
            nodes={n['extras']['part']:n for n in doc['nodes']}
            self.assertIn('roof.tiles' if name=='newhouse' else 'roof.seams',nodes)
            self.assertFalse(set(config['finishes'])-{n['extras']['zone'] for n in doc['nodes']})
            def triangles(part):
                p=doc['meshes'][nodes[part]['mesh']]['primitives'][0]
                v=values(p['attributes']['POSITION'])
                return v[values(p['indices']).reshape(-1,3)]
            segments=walls(MODEL,config['dimensions'])
            preview={name:v[:,:3] for name,zone,v in packet(config)}
            for key,o in config['openings'].items():
                wall=o['wall']
                p,q=segments[wall]
                axis=2 if p[0]==q[0] else 0
                expected=to_web(opening_center(MODEL,config['dimensions'],o))
                part=key+'.frame'
                for frame in (triangles(part).reshape(-1,3),preview[part]):
                    for i,size in ((axis,o['width']),(1,o['height'])):
                        self.assertAlmostEqual(np.ptp(frame[:,i]),size,places=5)
                        self.assertAlmostEqual((frame[:,i].min()+frame[:,i].max())/2,expected[i],places=5)
                for part in ('shell.'+wall,'boards.'+wall):
                    if part in nodes:
                        plane=triangles(part)[:,:,[axis,1]]
                        self.assertFalse(hits(plane,expected[axis],expected[1]),key)
            plane=triangles('shell.entry')[:,:,[0,1]]
            self.assertEqual(bool(hits(plane,.52,1.52)),name=='newhouse-edited')

    def test_spin(self):
        ids=[]
        for c in (defaults(),defaults(MODEL)):
            spec=recipe(dict(config=c,kind='spin',quality='preview'))
            ids.append(job_id(spec))
            self.assertEqual(len(spec['frames']),36)
        self.assertEqual(ids,['2e191ada248aadc4b149596a','2d22394ec1164405b2b7ccb9'])
