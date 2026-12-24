"""Geometry packets and isolated rendering logic. No GPU or network required."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
import json
import struct
import numpy as np

from config.validate import defaults,read,ROOT,MODEL,MODELS
from config.carino import opening_center,to_web
from .mesh import encode
from .jobs import recipe,Queue,job_id,folder


def packet(data):
    buf=encode(data)
    size=struct.unpack_from('<I',buf)[0]
    offset=4+size
    for name,zone,n in json.loads(buf[4:offset]):
        vertices=np.frombuffer(buf,dtype='<f4',count=5*n,offset=offset).reshape(-1,5)
        yield name,zone,vertices
        offset+=n*20
    assert offset==len(buf)


def request():
    return dict(config=defaults(),kind='still',quality='preview',
                pose=dict(eye=[13.8,1.58,13.7],target=[3.74,1.58,-2.69],lens=39,shift=.124,aspect=1.5))


class TestStudio(TestCase):
    def test_packets(self):
        for config in (defaults(),read(ROOT/'carino.example.json')):
            zones=set()
            frames=set()
            for name,zone,vertices in packet(config):
                zones.add(zone)
                self.assertEqual(len(vertices)%3,0)
                self.assertTrue(np.isfinite(vertices).all())
                xyz=vertices[:,:3].astype(float)
                if name.startswith('gutter'):
                    a,b,c=xyz.reshape(-1,3,3).transpose(1,0,2)
                    self.assertGreater((a*np.cross(b,c)).sum(),0)
                key=name.split('.')[0]
                if name.endswith('.frame') and key in config['openings']:
                    o=config['openings'][key]
                    axis=2 if o['wall'] in ('entry','right') else 0
                    expected=to_web(opening_center(MODEL,config['dimensions'],o))
                    for i,size in [(axis,o['width']),(1,o['height'])]:
                        self.assertAlmostEqual(np.ptp(xyz[:,i]),size,places=5)
                        self.assertAlmostEqual((xyz[:,i].min()+xyz[:,i].max())/2,expected[i],places=5)
                    frames.add(key)
            self.assertEqual(frames,set(config['openings']))
            self.assertFalse(set(config['finishes'])-zones)

    def test_validation(self):
        r=request()
        r['config']['openings']['dining']['offset']=2.31
        with self.assertRaisesRegex(ValueError,'kolizja'):
            recipe(r)
        with self.assertRaisesRegex(ValueError,'kolizja'):
            encode(r['config'])
        for bad in (None,False,[],0,1e9,float('nan')):
            r=request()
            r['pose']['aspect']=bad
            with self.assertRaises(ValueError):
                recipe(r)
        with self.assertRaises(ValueError):
            folder('../../config')

    def test_render_parameters(self):
        r=request()
        base=recipe(r)
        self.assertNotEqual(job_id(base),job_id(recipe(dict(r,timeOfDay='evening'))))
        with self.assertRaises(ValueError):recipe(dict(r,timeOfDay='unknown'))
        self.assertEqual([f['size'] for f in base['frames']],[[750,500],[1800,1200]])
        r['pose']['eye'][2]+=1
        self.assertNotEqual(job_id(base),job_id(recipe(r)))
        r.update(kind='spin',quality='fine')
        spin=recipe(r)
        self.assertEqual(len({tuple(f['eye']) for f in spin['frames']}),72)
        self.assertEqual(spin['frames'][0]['size'],[1800,1200])
        r['config']['dimensions']['width']=7.1
        self.assertNotEqual(job_id(spin),job_id(recipe(r)))

    def test_published_spins_across_platforms(self):
        for name,key in [('carino','2e191ada248aadc4b149596a'),('newhouse','2d22394ec1164405b2b7ccb9')]:
            spec=recipe(dict(config=defaults(MODELS[name]),kind='spin',quality='preview'))
            spec['frames'][0]['eye'][0]+=4e-15
            self.assertEqual(job_id(spec),key)
            spec['frames'][0]['eye'][0]+=.01
            self.assertNotEqual(job_id(spec),key)

    def test_stopped_and_cached(self):
        with TemporaryDirectory() as tmp, patch('studio.jobs.OUT',Path(tmp)),patch('studio.jobs.Thread'):
            queue=Queue()
            r=request()
            first=queue.submit(r)
            key=first['id']
            self.assertEqual(first['state'],'rendering')
            self.assertEqual(queue.submit(r),first)
            spin=queue.submit(dict(r,kind='spin'))
            self.assertEqual(spin['state'],'waiting')
            self.assertEqual(queue.stop(spin['id'])['state'],'stopped')
            (folder(key)/'000.png').write_bytes(b'test')
            self.assertEqual(queue.stop(key)['count'],1)
            resumed=Queue()
            self.assertEqual(resumed.submit(r)['count'],1)
            (folder(key)/'001.png').write_bytes(b'test')
            self.assertEqual(Queue().submit(r)['state'],'done')


class Optimizations(TestCase):
    def test_ultra(self):
        from .jobs import FRONT
        from config.validate import MODELS
        for key,m in MODELS.items():
            r=dict(kind='still',quality='ultra',pose=FRONT[key],config=defaults(m))
            frames=recipe(r)['frames']
            self.assertEqual(frames[1]['size'],[3840,2560])
            self.assertEqual(frames[1]['samples'],160)
            self.assertEqual(frames[0]['size'],[750,500])
            self.assertEqual(recipe(dict(r,pose=dict(FRONT[key],aspect=.75)))['frames'][1]['size'],[2880,3840])
            with self.assertRaises(ValueError):
                recipe(dict(r,kind='spin'))

    def test_geometry_reuse(self):
        from config.validate import MODELS
        from .mesh import packet as cached
        cached.cache_clear()
        for m in MODELS.values():
            config=defaults(m)
            first=encode(config)
            config['finishes']['facade']['color']='#888888'
            config['finishes']['facade']['material']='brick-light'
            self.assertIs(encode(config),first)
            config['finishes']['roof']['material']='metal-seam'
            self.assertNotEqual(encode(config),first)
            config['finishes']['roof']['material']='tile-flat'
            config['openings']['entrance']['offset']-=.1
            self.assertNotEqual(encode(config),first)
            config['openings']['entrance']['offset']+=.1
            config['finishes']['frames']['material']='brick-light'
            with self.assertRaises(ValueError):
                encode(config)
