"""Blender 5.3 adapter. UV coordinates supplied by geometry are in metres."""
import bpy
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]/'assets'


def linear(hex_color):
    def convert(v):
        return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return tuple(convert(x/255) for x in bytes.fromhex(hex_color[1:]))


def material(key, color='#FFFFFF', *, web=False, profile_geometry=False):
    base = ASSETS/'web' if web else ASSETS
    m = json.loads((base/'catalog.json').read_text(encoding='utf8'))[key]
    mat = bpy.data.materials.new(key)
    mat['materialId'] = key
    mat['tint'] = color
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bs = nodes.get('Principled BSDF')
    bs.inputs['Metallic'].default_value = m['metalness']
    bs.inputs['IOR'].default_value = m.get('ior',1.5)
    bs.inputs['Transmission Weight'].default_value = m.get('transmission',0)
    bs.inputs['Roughness'].default_value = m.get('roughness',.5)
    tint = linear(color)
    bs.inputs['Base Color'].default_value = (*tint,1)
    if not m['maps'] or (key == 'metal-seam' and profile_geometry):
        return mat
    uv = nodes.new('ShaderNodeTexCoord')
    uv.location = (-1200,0)
    scale = nodes.new('ShaderNodeVectorMath')
    scale.location = (-1000,0)
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (1/m['sizeM'][0],1/m['sizeM'][1],1)
    link(uv.outputs['UV'],scale.inputs[0])

    def texture(role, y):
        tex = nodes.new('ShaderNodeTexImage')
        tex.location = (-750,y)
        tex.image = bpy.data.images.load(str(base/m['maps'][role]),check_existing=True)
        tex.image.colorspace_settings.name = 'sRGB' if role == 'color' else 'Non-Color'
        tex.extension = 'REPEAT'
        link(scale.outputs[0],tex.inputs['Vector'])
        return tex.outputs['Color']

    if 'color' in m['maps']:
        mix = nodes.new('ShaderNodeVectorMath')
        mix.operation = 'MULTIPLY'
        mix.location = (-400,350)
        mix.inputs[1].default_value = tuple(x*m['colorGain'] for x in tint)
        link(texture('color',400),mix.inputs[0])
        link(mix.outputs[0],bs.inputs['Base Color'])
    if 'roughness' in m['maps']:
        link(texture('roughness',50),bs.inputs['Roughness'])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-400,-270)
    normal.inputs['Strength'].default_value = m['normalStrength']
    link(texture('normal',-300),normal.inputs['Color'])
    link(normal.outputs[0],bs.inputs['Normal'])
    return mat
