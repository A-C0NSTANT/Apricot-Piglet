"""Validate V6 GLB geometry, skin and all 840 samples against V5. Python + NumPy."""
import numpy as np, struct, json, pathlib
root=pathlib.Path(__file__).resolve().parents[1]
def read(path):
    with open(path,'rb') as f:
        assert f.read(4)==b'glTF'
        f.seek(12)
        size=struct.unpack('<I',f.read(4))[0]
        f.read(4)
        g=json.loads(f.read(size))
        f.read(8)
        raw=f.read()
    def arr(i):
        a=g['accessors'][i]
        n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        types={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}
        typ=types[a['componentType']]
        def part(view,dt,count):
            bv=g['bufferViews'][view['bufferView']]
            assert 'byteStride' not in bv
            return np.frombuffer(raw,offset=bv.get('byteOffset',0)+view.get('byteOffset',0),dtype=dt,count=count)
        result=part(a,typ,a['count']*n).reshape(-1,n) if 'bufferView' in a else np.zeros((a['count'],n),dtype=typ)
        if 'sparse' in a:
            sp=a['sparse']
            idx=part(sp['indices'],types[sp['indices']['componentType']],sp['count'])
            result=result.copy()
            result[idx]=part(sp['values'],typ,sp['count']*n).reshape(-1,n)
        return result
    an=g['animations'][0]
    tracks={}
    for c in an['channels']:
        node=g['nodes'][c['target']['node']]
        name=node['name']
        sampler=an['samplers'][c['sampler']]
        times=arr(sampler['input']).ravel()
        values=arr(sampler['output']).reshape(len(times),-1)
        if c['target']['path']=='weights':
            names=g['meshes'][node['mesh']]['extras']['targetNames']
            for i,k in enumerate(names):tracks[(name,k)]=times,values[:,i]
        else:
            tracks[(name,c['target']['path'])]=times,values
    return g,arr,tracks
v,a,original=read(root.parent/'V5'/'Apricot.glb')
g,arr,t=read(root/'Apricot_V6.glb')
assert len(g['animations'])==len(g['skins'])==len(g['materials'])==1 and len(g['meshes'])==9
assert 'KHR_materials_unlit' in g['materials'][0]['extensions'] and 'bufferView' in g['images'][0]
def names(doc):return [doc['nodes'][i]['name'] for i in doc['skins'][0]['joints']]
assert names(g)==names(v) and len(names(g))==11
assert np.allclose(a(v['skins'][0]['inverseBindMatrices']),arr(g['skins'][0]['inverseBindMatrices']),atol=1e-6)
err=0
for (n,k),(time,old) in original.items():
    ts,new=t[n,k]
    assert np.array_equal(time,ts)
    if (n,k+' (-)') in t:
        assert np.array_equal(time,t[n,k+' (-)'][0])
        new=new-t[n,k+' (-)'][1]
    err=max(err,float(np.max(np.abs(new-old))))
print('V5 vs V6 max absolute channel delta after recombining signed keys',err,flush=True)
assert err<1e-5
total=verts=0
for node in g['nodes']:
    if 'mesh' not in node:continue
    assert node['skin']==0
    m=g['meshes'][node['mesh']]
    p=m['primitives'][0]
    at=p['attributes']
    P=arr(at['POSITION'])
    T=arr(p['indices']).reshape(-1,3)
    weights=arr(at['WEIGHTS_0'])
    assert np.max(abs(weights.sum(1)-1))<1e-5 and weights.min()>=0 and arr(at['JOINTS_0']).max()<11
    assert np.isfinite(P).all() and np.isfinite(arr(at['TEXCOORD_0'])).all()
    def check(points):
        tri=points[T]
        areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
        assert np.min(areas)>1e-10,(node['name'],np.min(areas))
    check(P)
    if 'targets' in p:
        ms=m['extras']['targetNames']
        ws=np.array([t[node['name'],n][1] for n in ms])
        assert ws.shape==(len(ms),840) and ws.min()>=0 and ws.max()<=1.00001
        delta=np.array([arr(j['POSITION']) for j in p['targets']])
        for i in range(840):check(P+np.einsum('i,ijk->jk',ws[:,i],delta))
    print(node['name'],len(P),len(T),len(p.get('targets',[])),flush=True)
    total+=len(T);verts+=len(P)
assert total==16792
print('VERIFIED',total,'triangles,',verts,'exported vertices,',len(t),'channels,',len(original),'original channels')
