"""Isolated Blender process. Run via python3 -B -m pilot.build."""
import sys
import time
import json
import numpy as np
from pathlib import Path
import bpy as b
from mathutils import Vector
from math import radians

sys.dont_write_bytecode=True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from pilot.geometry import make_sample
from blender_materials import material, linear

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

variant=sys.argv[sys.argv.index('--')+1]
studio_job=variant=='studio'
if studio_job:
    job_id=sys.argv[sys.argv.index('--')+2]
    if len(job_id)!=24 or any(ch not in '0123456789abcdef' for ch in job_id):
        raise ValueError('Invalid job id')
    out=ROOT/'studio/renders'/job_id
else:
    out=ROOT/'pilot/out'/variant
draft='--draft' in sys.argv
data=read(out/'config.json')
project=data['modelId']
newhouse=project=='newhouse'
model=read(ROOT/'config'/('newhouse.model.json' if newhouse else 'carino.model.json'))
sample=make_sample(model,data)
dusk=studio_job and read(out/'recipe.json').get('timeOfDay')=='evening'
b.ops.wm.read_factory_settings(use_empty=True)
scene=b.context.scene
scene.unit_settings.system='METRIC'
scene.render.engine='CYCLES'
scene.cycles.samples=7 if draft else 56
scene.cycles.use_denoising=True
scene.cycles.max_bounces=10
scene.cycles.glossy_bounces=6
scene.cycles.transparent_max_bounces=8
scene.cycles.sample_clamp_indirect=7
scene.render.resolution_x,scene.render.resolution_y=1800,1200
scene.render.resolution_percentage=50 if draft else 100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.use_persistent_data=True
scene.render.film_transparent=False
scene.render.use_file_extension=True
scene.render.fps=24
scene.render.image_settings.color_depth='8'
scene.render.image_settings.compression=28
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.12
scene['variant']=variant
if '--cpu' not in sys.argv:
    prefs=b.context.preferences.addons['cycles'].preferences
    auto='--auto-device' in sys.argv
    for api in (('OPTIX','CUDA','HIP','ONEAPI') if auto else ('HIP',)):
        try:
            prefs.compute_device_type=api
            devices=prefs.get_devices_for_type(api)
        except (TypeError,RuntimeError,ValueError):
            if not auto:
                raise
            continue
        if any(d.type==api for d in devices):
            for dev in devices:
                dev.use=dev.type==api
            scene.cycles.device='GPU'
            print('Cycles GPU',api)
            break
    else:
        if not auto:
            raise RuntimeError('No HIP device available')
        scene.cycles.device='CPU'
        print('Cycles CPU')

def simple(name,tint,rough=.53,metal=0):
    m=b.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*linear(tint),1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if name in ('leaf','foliage'):
        bs.inputs['Specular IOR Level'].default_value=.09
    if name=='paving':
        noise=m.node_tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=123
        m.node_tree.links.new(m.node_tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'],noise.inputs[0])
        bump=m.node_tree.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.002
        m.node_tree.links.new(noise.outputs[0],bump.inputs['Height'])
        m.node_tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m

from config.options import finishes
mats={z:material(f['material'],f['color'],profile_geometry=True) for z,f in finishes(data).items()}
mats.update(wood=material('wood-oak','#FFFFFF'),trim=simple('trim','#26272A',.35),
            steel=simple('steel','#C0BAB1',.23,.86),linen=simple('linen','#E7DDC8'),
            paving=simple('paving','#ADAAA1'))
# Calibration of the local finishes relative to the neutral catalogue swatches.
gain={'wood-oak':(1.71,1.3,.72), 'stone-split':(.44,.55,.88), 'plaster-fine':(1.02,1.06,1.12)}
catalog=read(ROOT/'assets/catalog.json')
def multiplier(m):
    key=m['materialId']
    return tuple(x*g*catalog[key]['colorGain'] for x,g in zip(linear(m['tint']),gain.get(key,(1,1,1))))

for m in mats.values():
    key=m.get('materialId')
    if not key:
        continue
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    bs=nodes.get('Principled BSDF')
    if m==mats['membrane']:
        bs.inputs['Roughness'].default_value=.65
        bs.inputs['Metallic'].default_value=0
        bs.inputs['Specular IOR Level'].default_value=.30
    if key=='glass-clear':
        bs.inputs['Roughness'].default_value=.009
        bs.inputs['Coat Weight'].default_value=.21
        bs.inputs['Coat Roughness'].default_value=.018
    if key in gain:
        mix=next(n for n in nodes if n.type=='VECT_MATH' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='TEX_IMAGE')
        mix.inputs[1].default_value=multiplier(m)
    if key in ('metal-seam','tile-flat'):
        bs.inputs['Specular IOR Level'].default_value=.105 if newhouse else .26
    if key=='tile-flat':
        # No double horizontal seams from normal maps on the individually laid tiles.
        nodes.get('Normal Map').inputs['Strength'].default_value=.08
    if key=='stone-split':
        height=nodes.new('ShaderNodeTexImage')
        height.image=b.data.images.load(str(ROOT/'assets'/catalog[key]['maps']['height']),check_existing=True)
        height.image.colorspace_settings.name='Non-Color'
        link(nodes.get('Vector Math').outputs[0],height.inputs[0])
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.68
        bump.inputs['Distance'].default_value=.026
        link(height.outputs[0],bump.inputs['Height'])
        link(nodes.get('Normal Map').outputs[0],bump.inputs['Normal'])
        link(bump.outputs[0],bs.inputs['Normal'])

house=b.data.collections.new('NewHouse' if newhouse else 'Carino')
scene.collection.children.link(house)
def assemble(sample):
    for (name,zone,bev),geo in sample.meshes.items():
        mesh=b.data.meshes.new(name)
        mesh.from_pydata(geo.vertices,[],geo.faces)
        if name.startswith('pipe') or name.startswith('flue.'):
            for poly in mesh.polygons:
                poly.use_smooth=len(poly.vertices)==4
        mesh.update()
        uv=mesh.uv_layers.new(name='Metres')
        for face,coords in zip(mesh.polygons,geo.uv):
            for i,pair in zip(face.loop_indices,coords):
                uv.data[i].uv=pair
        obj=b.data.objects.new(name,mesh)
        house.objects.link(obj)
        obj['zone']=zone
        obj['part']=name
        obj['materialId']=mats[zone].get('materialId',zone)
        mesh.materials.append(mats[zone])
        if bev:
            bevel=obj.modifiers.new('Edge radius','BEVEL')
            bevel.width=bev
            bevel.segments=3 if sample.detail else 1
            bevel.harden_normals=True
            obj.modifiers.new('Normals','WEIGHTED_NORMAL')
        obj.modifiers.new('Triangles','TRIANGULATE')
    

def export():
    # Flatten the metric UV transform into the exported UV layer for stock glTF viewers.
    start=time.monotonic()
    web=ROOT/'assets/web'
    catalog=read(web/'catalog.json')
    export_mats={}
    baked={}
    def bake_gain(image, gains):
        # glTF clamps baseColorFactor at 1. Bake high gains into temporary linear pixels.
        index=(image.name,gains)
        if index not in baked:
            w,h=image.size
            pixels=np.empty((w*h*4,),dtype=np.float32)
            image.pixels.foreach_get(pixels)
            # Blender exposes byte-backed WebP values as sRGB but float buffers as linear.
            rgb=pixels.reshape(-1,4)[:,:3]
            if not image.is_float:
                rgb[:]=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            rgb*=gains
            buf=b.data.images.new('Tint.'+str(len(baked)),width=w,height=h,alpha=False,float_buffer=True)
            buf.pixels.foreach_set(pixels)
            buf.update()
            baked[index]=buf
        return baked[index]
    for zone,m in mats.items():
        key=m.get('materialId')
        if not key:
            export_mats[zone]=m
            continue
        spec=catalog[key]
        proxy=simple(zone,m['tint'],.009 if key=='glass-clear' else spec.get('roughness',.5),spec['metalness'])
        nodes=proxy.node_tree.nodes
        link=proxy.node_tree.links.new
        bs=nodes.get('Principled BSDF')
        bs.inputs['Transmission Weight'].default_value=spec.get('transmission',0)
        bs.inputs['IOR'].default_value=spec.get('ior',1.5)
        for role,filename in spec['maps'].items():
            if role=='ao' or key=='metal-seam':
                continue
            tex=nodes.new('ShaderNodeTexImage')
            tex.image=b.data.images.load(str(web/filename),check_existing=True)
            tex.image.colorspace_settings.name='sRGB' if role=='color' else 'Non-Color'
            if role=='normal':
                node=nodes.new('ShaderNodeNormalMap')
                node.inputs['Strength'].default_value=.08 if key=='tile-flat' else spec['normalStrength']
                link(tex.outputs[0],node.inputs['Color'])
                link(node.outputs[0],bs.inputs['Normal'])
            elif role=='color':
                node=nodes.new('ShaderNodeMix')
                node.data_type='RGBA'
                node.blend_type='MULTIPLY'
                node.inputs[0].default_value=1
                factors=multiplier(m)
                if max(factors)>1:
                    extra=tuple(max(1,x) for x in factors)
                    tex.image=bake_gain(tex.image,extra)
                node.inputs[7].default_value=(*[min(1,x) for x in factors],1)
                link(tex.outputs[0],node.inputs[6])
                link(node.outputs[2],bs.inputs['Base Color'])
            elif role=='roughness':
                link(tex.outputs[0],bs.inputs['Roughness'])
        export_mats[zone]=proxy
    for obj in house.objects:
        zone=obj['zone']
        scale=catalog.get(obj['materialId'],{}).get('sizeM',[1,1])
        layer=obj.data.uv_layers.active
        for p in layer.data:
            p.uv=(p.uv.x/scale[0],p.uv.y/scale[1])
        obj.data.materials[0]=export_mats[zone]
        obj.select_set(True)
    status=b.ops.export_scene.gltf(filepath=str(out/(project+'.glb')),export_format='GLB',use_selection=True,
        export_extras=True,export_apply=True,export_yup=True,export_tangents=True,export_image_format='AUTO')
    assert status=={'FINISHED'}
    return round(time.monotonic()-start,2)

timings={}
if not draft and not studio_job:
    assemble(make_sample(model,data,detail=False))
    timings['exportSeconds']=export()
    for obj in list(house.objects):
        mesh=obj.data
        b.data.objects.remove(obj,do_unlink=True)
        b.data.meshes.remove(mesh)
assemble(sample)

world=b.data.worlds.new('Stone Pines')
scene.world=world
world.use_nodes=True
nodes,link=world.node_tree.nodes,world.node_tree.links.new
env=nodes.new('ShaderNodeTexEnvironment')
env.image=b.data.images.load(str(ROOT/'assets/environment/stone_pines_8k.hdr'))
mapping=nodes.new('ShaderNodeMapping')
mapping.inputs['Rotation'].default_value[2]=-.565
link(nodes.new('ShaderNodeTexCoord').outputs['Generated'],mapping.inputs['Vector'])
# Give glossy rays the pine-lined portion of the panorama rather than the path.
reflected=nodes.new('ShaderNodeVectorMath')
reflected.operation='ADD'
reflected.inputs[1].default_value=(0,0,.148)
trees=nodes.new('ShaderNodeMapping')
trees.inputs['Rotation'].default_value[2]=.615
link(mapping.outputs[0],trees.inputs['Vector'])
link(trees.outputs[0],reflected.inputs[0])
choose=nodes.new('ShaderNodeMixRGB')
link(nodes.new('ShaderNodeLightPath').outputs['Is Glossy Ray'],choose.inputs[0])
link(mapping.outputs[0],choose.inputs[1])
link(reflected.outputs[0],choose.inputs[2])
camera_scale=nodes.new('ShaderNodeVectorMath')
camera_scale.operation='MULTIPLY'
camera_scale.inputs[1].default_value=(1,1,1.9)
if newhouse:
    backdrop=nodes.new('ShaderNodeMapping')
    backdrop.inputs['Rotation'].default_value[2]=1.20
    link(mapping.outputs[0],backdrop.inputs[0])
    link(backdrop.outputs[0],camera_scale.inputs[0])
else:
    link(mapping.outputs[0],camera_scale.inputs[0])
camera_env=nodes.new('ShaderNodeMixRGB')
link(nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],camera_env.inputs[0])
link(choose.outputs[0],camera_env.inputs[1])
link(camera_scale.outputs[0],camera_env.inputs[2])
link(camera_env.outputs[0],env.inputs[0])
link(env.outputs[0],nodes['Background'].inputs[0])

b.ops.object.light_add(type='SUN',location=(0,0,10))
sun=b.context.object
sun.data.angle=radians(.80)
sun.data.energy=8.6
sun.data.color=(1,.952,.89)
sun.rotation_euler=Vector((.56 if newhouse else -.53,.81,-.56)).to_track_quat('-Z','Y').to_euler()

def surface(name,x,y,width,depth,z,mat):
    b.ops.mesh.primitive_plane_add(size=1,location=(x,y,z))
    obj=b.context.object
    obj.name=name
    obj.scale=(width,depth,1)
    obj.data.materials.append(mat)

def noisy(name,c1,c2,freq,amount):
    m=simple(name,c1,.87)
    nodes,link=m.node_tree.nodes,m.node_tree.links.new
    n=nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value=freq
    n.inputs['Detail'].default_value=5
    geom=nodes.new('ShaderNodeNewGeometry')
    link(geom.outputs['Position'],n.inputs[0])
    ramp=nodes.new('ShaderNodeValToRGB')
    for el,c,pos in zip(ramp.color_ramp.elements,[c1,c2],[.24,.75]):
        el.position=pos
        el.color=(*linear(c),1)
    link(n.outputs[0],ramp.inputs[0])
    bs=nodes.get('Principled BSDF')
    link(ramp.outputs[0],bs.inputs[0])
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=amount
    link(n.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return m

ground=sample.ground
lawn=noisy('grass','#152F0C','#658124',52,.021)
lawn.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.14
grass_nodes=lawn.node_tree.nodes
grass_link=lawn.node_tree.links.new
mottling=grass_nodes.new('ShaderNodeTexNoise')
mottling.inputs['Scale'].default_value=.82
mottling.inputs['Detail'].default_value=4
grass_link(grass_nodes.new('ShaderNodeNewGeometry').outputs['Position'],mottling.inputs[0])
patch=grass_nodes.new('ShaderNodeValToRGB')
for el,tint,pos in zip(patch.color_ramp.elements,('#527358','#F8FFCF'),(.23,.75)):
    el.position=pos
    el.color=(*linear(tint),1)
grass_link(mottling.outputs[0],patch.inputs[0])
multiply=grass_nodes.new('ShaderNodeMixRGB')
multiply.blend_type='MULTIPLY'
multiply.inputs[0].default_value=.86
grass_link(grass_nodes.get('Color Ramp').outputs[0],multiply.inputs[1])
grass_link(patch.outputs[0],multiply.inputs[2])
grass_link(multiply.outputs[0],grass_nodes.get('Principled BSDF').inputs['Base Color'])
surface('grass',4,4,240,240,ground-.005,lawn)
surface('gravel',sample.w/2,sample.depth/2,sample.w+1.66,sample.depth+1.65,ground+.002,noisy('gravel','#5D5346','#E3DBC9',48,.027))
if newhouse:
    drive=noisy('drive','#575349','#C7C2B7',64,.018)
    mats['trim'].node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.17
    surface('drive',sample.w-3.45,-8.5,6.9,11,ground+.007,drive)
    surface('path',sample.a-1.42,-6.8,2.4,13,ground+.006,drive)
    for i in range(10):
        surface('joint',sample.a-1.42,-1.23-i*1.14,2.4,.011,ground+.008,mats['trim'])
    surface('sidewalk',-3.12,sample.depth/2,1.63,sample.depth+7.8,ground+.005,drive)
    length=sample.a-.3
    surface('crosswalk',length/2-2.31,-3.22,length,1.36,ground+.004,drive)
    for i in range(1,7):
        surface('joint',-2.31+i*length/7,-3.22,.013,1.36,ground+.008,mats['trim'])
    surface('backwalk',-1.42,sample.depth+3.22,1.81,1.36,ground+.004,drive)
    surface('patio.walk',.08,sample.depth+2.6,1.24,2.6,ground+.005,drive)
    for i in range(3):
        surface('joint',.08,sample.depth+1.58+.79*i,1.24,.015,ground+.008,mats['trim'])
    surface('bed',1.25,-1.47,6.52,2.11,ground+.004,noisy('mulch','#3D3628','#998876',65,.025))
    surface('lateral.bed',-1.25,sample.depth*.5,1.95,sample.depth+1.15,ground+.005,b.data.materials['mulch'])
    for i in range(18):
        surface('joint',-3.12,-3.03+i*1.22,1.63,.011,ground+.008,mats['trim'])
else:
    surface('walk',sample.w-1,-5.7,2.52,10,ground+.006,noisy('path','#746E64','#D2CAB8',74,.006))
    for side in (-1,1):
        surface('edge',sample.w-1+side*1.28,-5.7,.04,10,ground+.008,mats['trim'])
    surface('joint',sample.w-1,-5.7,.01,10,ground+.008,mats['trim'])
    for i in range(10):
        surface('joint',sample.w-1,-1.23-i*.94,2.53,.014,ground+.008,mats['trim'])

from pilot.garden import plant, shrubs
plant(sample,simple)
shrubs(sample,simple)
from pilot.garden import verge
verge(sample,simple)

# Additional reflected radiance for exterior glazing in this studio setup.
lightpath=nodes.new('ShaderNodeLightPath')
# Keep the horizontal tree reflections on the glass without boosting the zenith on the roof.
height=nodes.new('ShaderNodeSeparateXYZ')
link(mapping.outputs[0],height.inputs[0])
horizon=nodes.new('ShaderNodeMapRange')
for key,v in [('From Min',.22),('From Max',.65),('To Min',2.5),('To Max',0)]:
    horizon.inputs[key].default_value=v
link(height.outputs[2],horizon.inputs[0])
strength=nodes.new('ShaderNodeMath')
strength.operation='MULTIPLY_ADD'
link(lightpath.outputs['Is Glossy Ray'],strength.inputs[0])
link(horizon.outputs[0],strength.inputs[1])
strength.inputs[2].default_value=.57
background=nodes.new('ShaderNodeMath')
background.operation='MULTIPLY_ADD'
link(lightpath.outputs['Is Camera Ray'],background.inputs[0])
background.inputs[1].default_value=.64
link(strength.outputs[0],background.inputs[2])
link(background.outputs[0],nodes['Background'].inputs['Strength'])
if not newhouse:
    for name,pos,energy,size in [('hall',(2.7,1.2,2.54),4,1.4),('kitchen',(5.6,4.7,2.55),10,1.9),
                                 ('attic',(3.4,1.6,5.25),10,1.7)]:
        b.ops.object.light_add(type='AREA',location=pos)
        lamp=b.context.object
        lamp.data.energy=energy
        lamp.data.color=(1,.68,.38)
        lamp.data.size=size
        lamp.name=name
        lamp.visible_transmission=False

from pilot.garden import border
from pilot.outdoors import dress
border(sample,simple)
fixtures=dress(sample,simple)

# Adjust the sky only above the horizon. Keep silhouettes of trees from the HDR environment.
hue=nodes.new('ShaderNodeMixRGB')
hue.blend_type='MULTIPLY'
hue.inputs[0].default_value=1
hue.inputs[2].default_value=(.18,.225,.33,1)
link(env.outputs[0],hue.inputs[1])
sunset=nodes.new('ShaderNodeValToRGB')
ramp=sunset.color_ramp
ramp.elements[0].position=.0
ramp.elements[0].color=(1,.215,.044,1)
ramp.elements[1].position=.44
ramp.elements[1].color=(.035,.112,.34,1)
ramp.elements.new(.15).color=(.54,.245,.21,1)
link(height.outputs[2],sunset.inputs[0])
sky=nodes.new('ShaderNodeMixRGB')
mask=nodes.new('ShaderNodeMapRange')
mask.inputs['From Min'].default_value=.21
mask.inputs['From Max'].default_value=.92
link(env.outputs[0],mask.inputs[0])
link(mask.outputs[0],sky.inputs[0])
link(hue.outputs[0],sky.inputs[1])
link(sunset.outputs[0],sky.inputs[2])
def lighting(evening):
    fixtures(evening)
    sun.data.energy=1.12 if evening else 8.6
    sun.data.color=(.67,.75,1) if evening else (1,.952,.89)
    scene.view_settings.exposure=-.08 if evening else -.12
    strength.inputs[2].default_value= .39 if evening else .57
    horizon.inputs['To Min'].default_value=.79 if evening else (1.38 if newhouse else 2.5)
    background.inputs[1].default_value=.58 if evening else (.29 if newhouse else .64)
    link(sky.outputs[0] if evening else env.outputs[0],nodes['Background'].inputs[0])
    scene['timeOfDay']='evening' if evening else 'day'
lighting(dusk)

def camera(name,pos,target,lens,shift):
    b.ops.object.camera_add(location=pos)
    cam=b.context.object
    cam.name=name
    cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    cam.data.shift_y=shift
    return cam

if newhouse:
    main=camera('Front',(-10.4,-15.8,1.61),(6.9,6.1,1.61),36,.074)
    close=camera('Entrance',(2.1,-3.18,1.48),(4.68,3.3,1.48),39,-.025)
    roof_cam=camera('Roof detail',(-5,7.5,10.43),(4.32,8.48,5.86),40,0)
    rear_cam=camera('Garden',(-12.4,sample.depth+22,1.6),(6.7,sample.depth-6.7,1.6),39,.068)
    patio_cam=camera('Terrace',(-8.1,sample.depth-2.27,1.42),(2.6,sample.depth-2.6,1.42),34,.031)
else:
    main=camera('Front',(13.8,-13.7,1.58),(3.74,2.69,1.58),39,.124)
    close=camera('Entrance',(8.8,-4.85,1.44),(4.36,.71,1.44),42,.002)
    roof_cam=camera('Roof detail',(15.6,1.2,9.85),(5.32,4.56,5.71),45,0)
    rear_cam=camera('Garden',(sample.w+7.7,sample.depth+16.25,1.56),
                    (sample.w*.49,sample.depth-1.42,1.56),39,.107)
    patio_cam=camera('Terrace',(sample.w/2+1.65,sample.depth+8.8,1.43),
                     (sample.w/2,sample.depth+.45,1.43),35,.041)
scene.camera=main
if studio_job:
    from studio.cycles import render
    render(out,scene,main)
else:
    scene.render.filepath=str(out/'front.png')
    if not draft:
        b.context.preferences.filepaths.save_version=0
        b.ops.object.select_all(action='DESELECT')
        for img in b.data.images:
            if img.filepath and img.source=='FILE':
                img.filepath=b.path.relpath(img.filepath,start=str(out))
        for screen in b.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.region_3d.view_perspective='CAMERA'
                    area.spaces.active.overlay.show_overlays=False
        b.ops.wm.save_as_mainfile(filepath=str(out/(project+'.blend')),relative_remap=False,compress=True)
    views=[('front',main),('garden',rear_cam),('terrace',patio_cam),('detail',close),('roof',roof_cam),
           ('garden-evening',rear_cam),('front-evening',main)]
    for name,cam in views:
        if '--extreme' in sys.argv and name!='garden':
            continue
        if '--study' in sys.argv and name not in ('garden','garden-evening','front-evening'):
            continue
        if name not in ('front','garden') and '--detail' not in sys.argv:
            continue
        lighting(name.endswith('evening'))
        scene.camera=cam
        scene.render.filepath=str(out/(name+('-draft' if draft else '')+'.png'))
        start=time.monotonic()
        b.ops.render.render(write_still=True)
        timings[name+'Seconds']=round(time.monotonic()-start,2)
    if not draft:
        (out/'timing.json').write_text(json.dumps(timings,indent=2))
