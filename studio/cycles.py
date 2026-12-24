"""Run inside the existing Blender scene in an isolated background process."""
import json
from pathlib import Path
from time import monotonic
import bpy
from mathutils import Vector


def blender_point(p):
    return Vector((p[0],-p[2],p[1]))


def render(folder: Path,scene,cam):
    recipe=json.loads((folder/'recipe.json').read_text())
    scene.camera=cam
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.sensor_width=36
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.compression=15
    for i,step in enumerate(recipe['frames']):
        path=folder/f'{i:03}.png'
        if (folder/'stop').exists():
            break
        if path.is_file():
            continue
        eye=blender_point(step['eye'])
        cam.location=eye
        cam.rotation_euler=(blender_point(step['target'])-eye).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=step['lens']
        cam.data.shift_y=step['shift']
        scene.cycles.samples=step['samples']
        if recipe['quality']=='ultra' and i==1:
            scene.cycles.use_adaptive_sampling=True
            scene.cycles.adaptive_min_samples=16
            scene.cycles.adaptive_threshold=.032
            scene.render.image_settings.compression=35
        scene.render.resolution_x,scene.render.resolution_y=step['size']
        temp=folder/'pending.png'
        scene.render.filepath=str(temp)
        start=monotonic()
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError('Cycles could not finish the frame')
        temp.replace(path)
        with (folder/'times.log').open('a') as f:
            print(i,round(monotonic()-start,2),file=f)
