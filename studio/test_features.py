from unittest import TestCase
from math import isfinite
from config.validate import defaults, validate, MODELS
from config.options import finishes, fields
from pilot.geometry import make_sample
from studio.mesh import encode
from studio.jobs import recipe, FRONT


def design(model='carino',**opts):
    return dict(defaults(MODELS[model]),schemaVersion=2,options=opts)


class DesignTests(TestCase):
    def test_roofs_and_materials(self):
        for key,m in MODELS.items():
            for shape in fields(m)['shape']['enum']:
                with self.subTest(model=key,shape=shape):
                    c=design(key,shape=shape,lights=3,eave=90,pv=8,ac=1,charger=True,shades='Żaluzje',
                             canopy='Pergola drewniana',posts='Kamień',terrace='Kompozyt',
                             profiles={'rear':'Listwa'},accents={'left':{'material':'brick-light','color':'#FFEEDD'}})
                    validate(c)
                    s=make_sample(m,c,detail=False)
                    materials=finishes(c)
                    zones={zone for name,zone,_ in s.meshes}
                    self.assertTrue({'accent-left','solar','profile'}.issubset(zones))
                    self.assertFalse(zones-set(materials)-{'trim','wood','paving','steel','linen'})
                    self.assertTrue(all(isfinite(v) for mesh in s.meshes.values() for point in mesh.vertices for v in point))
                    self.assertEqual('parapet' in [name for name,_,_ in s.meshes],shape=='Płaski')

    def test_independent_openings(self):
        for key in MODELS:
            c=design(key)
            c['openings']={k:a for k,a in c['openings'].items() if k in ('gate','entrance')}
            c['openings']['add-1']=dict(wall='left',kind='window',width=.9,height=1.2,sill=.85,offset=3)
            c['options'].update(splits=['add-1'],shutters=['add-1'])
            self.assertIn(b'add-1.louvre',encode(c))
            c['openings']['add-1']['offset']=.6
            with self.assertRaises(ValueError):validate(c)

    def test_loft(self):
        c=design(dormer=True,balconyDepth=110,rail='Szklana',lights=2)
        c['openings']['add-1']=dict(wall='front-gable',kind='window',width=.9,height=1,sill=.9,offset=1.6)
        mesh=encode(c)
        for tag in [b'dormer.cover',b'front.deck',b'balcony.glass',b'add-1.glass']:
            self.assertIn(tag,mesh)
        c['options']['shape']='Płaski'
        with self.assertRaises(ValueError):validate(c)

    def test_dependencies(self):
        for opts in [dict(wiring=True,pv=4),dict(battery=10),dict(unshaded=['z']),dict(shape='Inny'),
                     dict(pillars=[dict(x=.5,y=.5,size=30)]),dict(accents={'left':{'material':'bad','color':'#FFFFFF'}}),
                     dict(rooms=[dict(x=.5,y=.5,u=.99,v=.04,floor=0,kind='Ściana')])]:
            with self.subTest(opts=opts),self.assertRaises(ValueError):validate(design(**opts))

    def test_render_cost_separation(self):
        for key,m in MODELS.items():
            def frame(c):
                return recipe(dict(config=c,kind='still',quality='preview',pose=FRONT[key]))
            base=frame(defaults(m))
            self.assertEqual(frame(design(key,power=33,rate=120,heat='Elektryczne')),base)
            self.assertNotEqual(frame(design(key,pv=4)),base)
            self.assertNotEqual(frame(design(key,profileColor='#112233',profiles={'rear':'Listwa'})),base)
