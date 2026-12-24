"""Render both tiers of the Carino material library in an isolated Cycles process."""
import bpy as b
from pathlib import Path
import sys
import json
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from blender_materials import ASSETS, material

web = '--web' in sys.argv
b.ops.wm.read_factory_settings(use_empty=True)
scene = b.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=1920,1040,100
if '--cpu' not in sys.argv:
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='HIP'
    devices=prefs.get_devices_for_type('HIP')
    assert any(d.type=='HIP' for d in devices)
    for d in devices:
        d.use = d.type=='HIP'
    scene.cycles.device='GPU'
scene.world=b.data.worlds.new('Studio')
scene.world.color=(.28,.32,.38)
catalog=json.loads((ASSETS/'catalog.json').read_text(encoding='utf8'))
model=json.loads((ASSETS.parent/'config/carino.model.json').read_text())
colors={f['material']:f['color'] for f in model['defaults']['finishes'].values()}
colors.update({'wood-oak':'#FFFFFF','metal-seam':'#434B52'})
mats={key:material(key,colors.get(key,'#FFFFFF'),web=web,profile_geometry=not web)
      for key in catalog}


def slab(name, pos, size, mat, bevel=.009, shift=(.42,.24)):
    b.ops.mesh.primitive_cube_add(location=pos)
    obj=b.context.object
    obj.name=name
    obj.dimensions=size
    b.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(mat)
    mesh=obj.data
    uv=mesh.uv_layers.active.data
    for face in mesh.polygons:
        for i in face.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[i].vertex_index].co
            u,v=(x,y) if abs(face.normal.z)>.5 else ((x,z) if abs(face.normal.y)>.5 else (y,z))
            uv[i].uv=(u+shift[0],v+shift[1])
    mod=obj.modifiers.new('Edges','BEVEL')
    mod.width=bevel
    mod.segments=4
    obj.modifiers.new('Normals','WEIGHTED_NORMAL')
    return obj


base=b.data.materials.new('Studio')
base.use_nodes=True
base.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.23,.22,.20,1)
slab('studio',(0,0,-.11),(25,25,.2),base)
for i,(key,mat) in enumerate(mats.items()):
    x,y=(i%4-1.5)*1.32,(.5-i//4)*1.32
    if key=='wood-oak':
        for j in range(6):
            slab(key,(x,y+(j-2.5)*.2,.055),(1.2,.196,.12),mat,.004,(j*.33,j*.17))
    elif key=='glass-clear':
        for j in range(4):
            slab('oak',(x+(j-1.5)*.26,y,.016),(.11,1.08,.044),mats['wood-oak'],.004)
        slab('pane',(x,y,.11),(1.2,1.2,catalog[key]['thicknessM']),mat,.0018)
        b.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=.32,location=(x,y,.433))
        b.context.object.data.materials.append(mat)
        b.ops.object.shade_smooth()
    elif key=='metal-coated':
        slab(key,(x,y,.055),(1.2,1.2,.12),mat,.025)
        for j in range(4):
            slab('profile',(x+(j-1.5)*.25,y,.15),(.20,1.08,.1),mat,.023)
    elif key=='metal-seam':
        slab(key,(x,y,.055),(1.2,1.2,.12),mat,.006,(.25,0))
        if not web:
            for j in [-1,0,1]:
                slab('seam',(x+j*.5,y,.1275),(.014,1.2,.025),mat,.004)
    else:
        slab(key,(x,y,.055),(1.2,1.2,.12),mat)

for pos,power,width,length in [((-3.8,4,3.8),1150,2.1,3.8),((4,.5,3),340,1.2,4)]:
    b.ops.object.light_add(type='AREA',location=pos)
    light=b.context.object
    light.data.energy=power
    light.data.shape='RECTANGLE'
    light.data.size=width
    light.data.size_y=length
    light.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
b.ops.object.camera_add(location=(0,-1.7,10))
cam=b.context.object
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=5.56
scene.camera=cam
scene.render.filepath=str(ASSETS/'checks'/('web.png' if web else 'master.png'))
b.ops.render.render(write_still=True)
