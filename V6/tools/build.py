"""Build the three V6 scenes from the committed V5 skin. Blender 4.5.1."""
from pathlib import Path
import bpy as b, sys, json, numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import retopo
from retopo import arr
out=HERE.parent
d=b.data
assert Path(d.filepath).resolve()==out.parent/'V5'/'Apricot_V5_Skin.blend'
s=b.context.scene
s.frame_set(1)
rig=d.objects['Apricot_Rig']
game=next(q for q in d.scenes if 'GLB' in q.name)
old=next(q for q in d.scenes if 'Reference' in q.name)
d.scenes.remove(old)
game.name='V6 • GLB | 游戏导出'
s.name='V6 • Skin | 游戏低模 · 动态材质'
s.render.filepath='//Renders/V6_Skin_'
P={o.name[4:]:o for o in s.objects if o.name.startswith('NPR_') and o.type=='MESH'}
assert len(P)==7
# Keep the animation edition independent of the remeshed data. Share the
# original armature, actions, shot camera and meadow across both stages.
light=s.copy()
light.use_fake_user=True
light.name='V6 • Film | 动画预览'
light.render.filepath='//Renders/V6_Film_'
coll=P['Dumpling'].users_collection[0]
light.collection.children.unlink(coll)
lc=d.collections.new('01 • Apricot | Film')
light.collection.children.link(lc)
for src in list(coll.objects):
    if src.name.startswith('NPR_'):
        obj=src.copy()
        obj.name=src.name.replace('NPR_','Film_')
        for mod in obj.modifiers:
            if mod.type=='SUBSURF':
                mod.levels=mod.render_levels=0 if obj.name=='Film_Dumpling' else 1
        lc.objects.link(obj)
    else:
        lc.objects.link(src)
b.context.window.scene=s
retopo.make(P)
for t in d.node_groups:
    if 'Bind space' in t.name:t.name=t.name.replace('V5','V6')
P['Dumpling'].data.materials[0].name='V6 • Apricot | 动态远腿 + 五官'
atlas=d.objects['Skin_Dumpling'].data.materials[0]
def uv(mesh,name):
    n=2 if name.startswith('Brush') else 1 if name=='Snuffle' else 3 if name.startswith('Eye') else 0
    v=mesh.uv_layers.new(name='Atlas')
    a=np.full((len(mesh.loops),2),(.5,(n*48+24)/512),dtype='f')
    if n==1:
        pivot=rig.data.bones['Nose'].head_local
        for f in mesh.polygons:
            if (f.center-pivot).y<-.046:
                for k in f.loop_indices:
                    x,y,z=mesh.vertices[mesh.loops[k].vertex_index].co-pivot
                    a[k]=(.5+x,.75+z/.64*.5)
    v.data.foreach_set('uv',a.ravel())

def bake_fold(o,ref,name):
    # Evaluate a symmetric shell at both endpoints of the ear morph.
    keys=ref.data.shape_keys
    mod=next(m for m in ref.modifiers if m.type=='SOLIDIFY')
    temp=d.meshes.new('ear input')
    faces=[list(f.vertices) for f in ref.data.polygons]
    temp.from_pydata(arr(keys.key_blocks[0].data).tolist(),[],faces)
    helper=d.objects.new('ear shell',temp)
    s.collection.objects.link(helper)
    shell=helper.modifiers.new('ear thickness','SOLIDIFY')
    shell.offset=mod.offset
    shell.thickness=mod.thickness
    poses=[]
    for key in keys.key_blocks:
        temp.vertices.foreach_set('co',arr(key.data).ravel())
        temp.update()
        b.context.view_layer.update()
        ev=helper.evaluated_get(b.context.evaluated_depsgraph_get()).data
        poses.append(arr(ev.vertices))
        topology=[list(f.vertices) for f in ev.polygons]
        if len(poses)==1:fixed=topology
        assert topology==fixed and len(ev.loop_triangles)==880
    d.objects.remove(helper,do_unlink=True)
    d.meshes.remove(temp)
    me=d.meshes.new('Game '+name)
    me.from_pydata(poses[0].tolist(),[],fixed)
    me.update()
    me.shade_smooth()
    o.data=me
    o.vertex_groups.clear()
    o.vertex_groups.new(name='Ear.'+name[-1]).add(list(range(len(me.vertices))),1,'REPLACE')
    for key,points in zip(keys.key_blocks,poses):
        k=o.shape_key_add(name=key.name,from_mix=False)
        k.data.foreach_set('co',points.ravel())
    ad=me.shape_keys.animation_data_create()
    ad.action=keys.animation_data.action
    ad.action_slot=keys.animation_data.action_slot

for name,ref in P.items():
    o=d.objects['Skin_'+name]
    for m in list(o.modifiers):
        if m.type!='ARMATURE':o.modifiers.remove(m)
    if name.startswith('Fold'):
        bake_fold(o,ref,name)
    else:
        o.data=ref.data.copy()
        o.data.name='Game '+name
    o.data.materials.clear()
    o.data.materials.append(atlas)
    uv(o.data,name)
    uv(ref.data,name)
    if name=='Dumpling':
        # Preserve leg metadata for engines with custom shader support.
        for n,k in [('Legs','_LEG_ID'),('Leg contours','_LEG_SHAPE')]:
            att=o.data.attributes.new(k,'FLOAT_VECTOR','POINT')
            att.data.foreach_set('vector',arr(o.data.attributes[n].data,'vector').ravel())
    assert [g.name for g in o.vertex_groups]==[g.name for g in ref.vertex_groups]
# Conform the eyes to the new cheek including the intermediate blink.
me=P['Dumpling'].data
tree=BVHTree.FromPolygons(arr(me.vertices).tolist(),arr(me.loop_triangles,'vertices','i').tolist(),all_triangles=True)
def surface(p):
    return np.array([tree.ray_cast((float(x),-3,float(z)),(0,1,0))[0].y for x,y,z in p])
for side in ('L','R'):
    o=d.objects['Eye.'+side]
    o.data.shade_smooth()
    keys=o.data.shape_keys.key_blocks
    a,z=[arr(k.data).astype(float) for k in keys]
    for p in (a,z):p[:,1]=surface(p)-.007
    extra=np.zeros(len(a))
    for f in np.linspace(0,1,17):
        p=(1-f)*a+f*z
        extra=np.maximum(extra,p[:,1]-surface(p)+.0045)
    for k,p in zip(keys,(a,z)):
        p[:,1]-=extra
        k.data.foreach_set('co',p.astype('f').ravel())
    o.data.vertices.foreach_set('co',a.astype('f').ravel())
    o.data.update()
# Many importers clamp negative morphs. Encode signed channels as separate
# positive/negative deltas without changing the bind shape or FK performance.
body=d.objects['Skin_Dumpling']
keys=body.data.shape_keys
basis=arr(keys.key_blocks[0].data)
old_action=keys.animation_data.action
keys.animation_data.action=old_action.copy()
action=keys.animation_data.action
action.name='Garden | Game body (unsigned)'
keys.animation_data.action_slot=action.slots[0]
for k in list(keys.key_blocks)[1:]:
    path=k.path_from_id('value')
    curve=action.fcurves.find(path)
    vals=np.array([p.co.y for p in curve.keyframe_points])
    assert len(vals)==840 and vals.max()<=1.00001
    if vals.min()>=0:continue
    rev=body.shape_key_add(name=k.name+' (-)',from_mix=False)
    rev.data.foreach_set('co',(2*basis-arr(k.data)).ravel())
    k.slider_min=0
    rc=action.fcurves.new(rev.path_from_id('value'))
    rc.keyframe_points.add(len(vals))
    for channel,v in [(curve,vals),(rc,-vals)]:
        channel.keyframe_points.foreach_set('co',np.column_stack((np.arange(1,841),np.maximum(v,0))).astype('f').ravel())
        for p in channel.keyframe_points:p.interpolation='LINEAR'
        channel.update()
assert len(keys.key_blocks)==43
# Separate the export hierarchy. Blender's exporter walks bone children even
# when they belong to the film scene. Reuse bone data and the same FK action.
export_rig=rig.copy()
export_rig.name='Apricot_Game'
game.collection.objects.link(export_rig)
for obj in list(game.objects):
    if obj.type=='MESH':
        obj.parent=export_rig
        obj.modifiers[0].object=export_rig
game.collection.objects.unlink(rig)
assert export_rig.animation_data.action==rig.animation_data.action
for sc in (s,light,game):sc.frame_set(1)
for t in list(d.texts):
    if 'Apricot' in t.name or 'Foley' in t.name:d.texts.remove(t)
d.texts.new('V6 • 使用说明').write('杏桃小猪 · 24 fps · 1–840 帧\nSkin 为低模动态材质，Film 为动画预览，GLB 为游戏导出。Skin 和 Film 共用 Apricot_Rig，GLB 使用共享骨架数据和动作的 Apricot_Game。\n请在材质预览中检查眼睛和远腿。GLB 使用色板、双眼形态键与已烘焙厚度的耳瓣。\n保留 Audio 目录。重新导出时仅选 GLB 当前场景，保留形态键及自定义属性。')
b.context.window.scene=s
b.context.view_layer.update()
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out/'Apricot_V6.blend'),compress=True,relative_remap=False)
b.context.window.scene=game
game.frame_set(1)
b.context.view_layer.update()
assert sum(len(o.data.loop_triangles) for o in game.objects if o.type=='MESH')==16792
assert b.ops.export_scene.gltf(filepath=str(out/'Apricot_V6.glb'),export_format='GLB',use_active_scene=True,
    export_animations=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,
    export_frame_range=True,export_apply=False,export_morph=True,export_morph_normal=False,
    export_force_sampling=True,export_attributes=True)=={'FINISHED'}
import struct
with (out/'Apricot_V6.glb').open('rb') as f:
    f.seek(12)
    size=struct.unpack('<I',f.read(4))[0]
    f.read(4)
    g=json.loads(f.read(size))
assert len(g['meshes'])==9 and len(g['skins'])==1 and len(g['skins'][0]['joints'])==11
assert sum(g['accessors'][p['indices']]['count'] for m in g['meshes'] for p in m['primitives'])==16792*3
print('V6 BUILD OK')
