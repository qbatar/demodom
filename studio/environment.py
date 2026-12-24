"""One-time conversion of the local CC0 panorama to the web background, via tools/blender."""
from pathlib import Path
import bpy
root = Path(__file__).resolve().parents[1]
src = bpy.data.images.load(str(root/'assets/environment/stone_pines_8k.hdr'))
src.scale(4096,2048)
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = -.12
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 94
src.save_render(str(root/'studio/public/pines.jpg'),scene=scene)
