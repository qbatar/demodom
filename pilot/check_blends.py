"""Verify dependencies after reopening both saved scenes without resaving."""
from pathlib import Path
import bpy

root = Path(__file__).resolve().parent
for variant in ('base','edited','newhouse','newhouse-edited'):
    hip=variant.startswith('newhouse')
    scene = root/'out'/variant/('newhouse.blend' if hip else 'carino.blend')
    bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False,use_scripts=False)
    images = [i for i in bpy.data.images if i.source == 'FILE' and i.filepath]
    missing = [i.filepath for i in images if not Path(bpy.path.abspath(i.filepath)).is_file()]
    assert not missing, missing
    assert len(images) >= 10 and all(i.filepath.startswith('//') for i in images)
    assert bpy.context.scene['variant']==variant
    assert bpy.context.scene.camera.name=='Front'
    assert {'Front','Entrance','Roof detail','Garden','Terrace'} <= {o.name for o in bpy.context.scene.objects if o.type=='CAMERA'}
    environment = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
    assert environment.image.filepath.endswith('stone_pines_8k.hdr')
    parts = {obj.get('part'):obj for obj in bpy.data.collections['NewHouse' if hip else 'Carino'].objects}
    assert {'rooflight.frame','rooflight.pane','gutter','pipe','chimney','terrace.frame'} <= parts.keys()
    if hip:
        assert {'gate.panel','hip.cap','pier','suite.frame','corner.frame','ramp.joints'} <= parts.keys()
    else:
        assert {'balcony.cross','patio.pier','balcony-left.frame','balcony-right.frame','hearth.stack'} <= parts.keys()
    if variant in ('base','newhouse'):
        assert len(parts['roof.tiles'].data.vertices)>4000
    else:
        assert {'roof.panels','roof.seams'} <= parts.keys()
    print(variant, len(images), 'images OK')
