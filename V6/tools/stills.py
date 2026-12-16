"""Render isolated comparison PNGs from the actual V5 or V6 file. No saves."""
from pathlib import Path
import bpy as b, sys
folder=Path(sys.argv[sys.argv.index('--')+1]).resolve()
folder.mkdir(exist_ok=True,parents=True)
frames=(1,54,161,300,485,609,758,790)
v6=Path(b.data.filepath).stem=='Apricot_V6'
def setup(sc):
    b.context.window.scene=sc
    sc.render.use_sequencer=False
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.image_settings.color_depth='8'
    sc.render.film_transparent=True
    sc.render.resolution_percentage=100
    sc.render.use_persistent_data=True
    sc.eevee.taa_render_samples=12
def render(sc,tag,f):
    sc.frame_set(f)
    sc.render.filepath=str(folder/f'{tag}_{f:03}.png')
    b.ops.render.render(write_still=True,scene=sc.name)
for tag,prefix in ([('V6','NPR_'),('Film','Film_')] if v6 else [('V5','NPR_')]):
    sc=next(sc for sc in b.data.scenes if ('Film' if tag=='Film' else 'Skin') in sc.name)
    setup(sc)
    if tag=='V6':
        sc.render.film_transparent=False
        render(sc,'Garden',1)
        sc.render.film_transparent=True
    for o in sc.objects:
        if o.type=='MESH':o.hide_render=not o.name.startswith(prefix)
    for f in frames:render(sc,tag,f)
if v6:
    sc=next(sc for sc in b.data.scenes if 'Skin' in sc.name)
    setup(sc)
    for o in sc.objects:
        if o.type=='MESH':o.hide_render=True
    b.ops.import_scene.gltf(filepath=str(Path(b.data.filepath).with_suffix('.glb')))
    for f in frames:render(sc,'GLB',f)
