"""Regression tests for roof penetrations, operable joinery, and the WebGL export."""
from itertools import product
from unittest import TestCase
import numpy as np
from config.validate import MODELS,validate
from config.options import finishes
from studio.jobs import recipe, FRONT
from studio.test_studio import packet
from .geometry import make_sample
from .exterior_study import variant
from .test_sample import hits,points


def sample(c,detail=False):
    validate(c)
    return make_sample(MODELS[c['modelId']],c,detail=detail)


def faces(s,*names):
    for (name,zone,bev),mesh in s.meshes.items():
        if name in names:
            vertices=np.array(mesh.vertices)
            for face in mesh.faces:
                for i in range(2,len(face)):
                    yield vertices[[face[0],face[i-1],face[i]]]


class Exterior(TestCase):
    def test_roof_apertures(self):
        for case,detail in product(('hip','gable','flat','mono'),(True,False)):
            c=variant(case)
            s=sample(c,detail)
            panes=points(s,'rooflight.pane').reshape(-1,8,3)
            self.assertEqual(len(panes),2)
            outer=np.array(list(faces(s,'roof.deck','roof.sheet','roof.tiles','roof.seams','roof.panels','roof.membrane')))
            self.assertTrue(np.isfinite(outer).all())
            for x,y,z in panes.mean(axis=1):
                self.assertFalse(hits(outer[:,:,:2],x,y),case)
            if case=='hip':
                self.assertLess(points(s,'wall.head')[:,2].max(),c['dimensions']['wallHeight']+1.65)
            if case=='flat':
                self.assertEqual(finishes(c)['membrane']['color'],c['finishes']['roof']['color'])

    def test_extreme_roofs(self):
        for case,metal,large in product(('hip','gable','flat','mono'),(False,True),(False,True)):
            c=variant(case)
            model=MODELS[c['modelId']]
            c['dimensions']={k:a[int(large)] for k,a in model['limits'].items()}
            c['options'].update(lights=3,lightPosition=56 if large else 40,eave=90 if large else 45,pv=8)
            c['finishes']['roof']['material']='metal-seam' if metal else 'tile-flat'
            s=sample(c)
            self.assertEqual(len(points(s,'rooflight.pane')),24)
            if case!='flat':
                self.assertTrue(len(points(s,'roof.seams' if metal else 'roof.tiles')))
            self.assertEqual(len(points(s,'pv.panel')),20*8)
            self.assertGreater(len(points(s,'pipe')),0)

    def test_door_lights_and_hardware(self):
        for case in ('hip','gable'):
            c=variant(case)
            s=sample(c,True)
            glass=points(s,'entrance.glass')
            axis=0 if case=='gable' else 1
            u,_,z=glass.mean(axis=0)[[axis,1-axis,2]]
            core=np.array(list(faces(s,'entrance.leaf','entrance.core','entrance.pull')))
            self.assertFalse(hits(core[:,:,[axis,2]],u,z))
            self.assertLess(max(points(s,'entrance.pull')[:,axis]),min(glass[:,axis]))
            c['options']['doorStyle']='Pełne'
            self.assertFalse(len(points(sample(c),'entrance.glass')))

    def test_gate_and_shades(self):
        s=sample(variant('gable'))
        panels=points(s,'gate.panel').reshape(-1,8,3)
        self.assertEqual(len(panels),10)
        post=points(s,'gate.post')[:,0]
        self.assertLess(panels[:5,:,0].max(),post.min())
        self.assertGreater(panels[5:,:,0].min(),post.max())
        c=variant('hip')
        c['options']['shadeDrop']=100
        s=sample(c)
        for tag in ('hinge','tape','track','louvre','slat','rail.end'):
            self.assertGreater(len(points(s,'utility.'+tag)),0)
        self.assertGreater(min(points(s,'utility.rail.end')[:,2]),c['openings']['utility']['sill'])
        c['options']['unshaded']=['utility']
        self.assertFalse(len(points(sample(c),'utility.slat')))

    def test_preview_alignment(self):
        for case in ('hip','gable','flat','mono'):
            config=variant(case)
            hi=sample(config,True)
            web={name:vs[:,:3] for name,zone,vs in packet(config)}
            for name in ['rooflight.pane','entrance.glass','entrance.pull',
                         'utility.hinge' if case in ('hip','flat') else 'gate.post']:
                original=points(hi,name)[:,[0,2,1]]*[1,1,-1]
                for limit in (np.min,np.max):
                    np.testing.assert_allclose(limit(web[name],axis=0),limit(original,axis=0),atol=2e-6)
            spec=recipe(dict(config=config,kind='still',quality='preview',pose=FRONT[config['modelId']]))
            self.assertEqual(spec['version'],3)
