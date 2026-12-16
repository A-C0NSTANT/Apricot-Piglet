"""Resample V5 geometry, weights, leg attributes and all shape keys in bind space."""
import bpy as b, numpy as np
from mathutils.bvhtree import BVHTree
import form

def arr(col,field='co',typ='f'):
    data=np.empty(len(col)*3,typ)
    col.foreach_get(field,data)
    return data.reshape(-1,3)

def remap(rest,mesh,step):
    low,faces=form.surface(step)
    tri=arr(mesh.loop_triangles,'vertices','i')
    tree=BVHTree.FromPolygons(rest.tolist(),tri.tolist(),all_triangles=True)
    near=[tree.find_nearest(p) for p in low]
    ids=tri[[hit[2] for hit in near]]
    v=rest[ids].astype('d')
    u,w=v[:,1]-v[:,0],v[:,2]-v[:,0]
    rhs=np.array([hit[0] for hit in near])-v[:,0]
    dot=lambda a,b:np.sum(a*b,axis=1)
    uu,uw,ww=dot(u,u),dot(u,w),dot(w,w)
    dx,dy=dot(u,rhs),dot(w,rhs)
    det=uu*ww-uw*uw
    x=(ww*dx-uw*dy)/det
    y=(uu*dy-uw*dx)/det
    bc=np.maximum(np.stack((1-x-y,x,y),axis=1),0)
    bc/=bc.sum(axis=1,keepdims=True)
    def transfer(a):return np.einsum('ij,ijk->ik',bc,a[ids])
    return faces,transfer

def tube(rest,side,tail):
    count=len(rest)//14
    rings=np.r_[0:4,np.round(np.linspace(4,count-5,31 if tail else 21)).astype(int),count-4:count]
    a=np.arange(14)*2*np.pi/14
    x=np.arange(side)*2*np.pi/side
    def transfer(p):
        p=p.reshape(-1,14,3)[rings]
        center=p.mean(axis=1)
        u=np.einsum('i,kij->kj',np.cos(a),p)/7
        v=np.einsum('i,kij->kj',np.sin(a),p)/7
        return (center[:,None,:]+u[:,None,:]*np.cos(x)[None,:,None]+v[:,None,:]*np.sin(x)[None,:,None]).reshape(-1,3)
    faces=[]
    for i in range(1,len(rings)):
        for j in range(side):
            k=i*side+j
            n=i*side+(j+1)%side
            faces.append((k-side,n-side,n,k))
    faces.extend([tuple(reversed(range(side))),tuple(range((len(rings)-1)*side,len(rings)*side))])
    return faces,transfer

def nose(rest):
    n=36
    rings=np.arange(72*47).reshape(47,72)[1::2,::2].flatten()
    ids=np.r_[rings,len(rest)-2,len(rest)-1]
    faces=[]
    for i in range(22):
        for j in range(n):
            k=i*n+j
            m=i*n+(j+1)%n
            faces.append((k,m,m+n,k+n))
    for j in range(n):
        m=(j+1)%n
        faces.extend([(j,len(rings),m),(22*n+j,22*n+m,len(rings)+1)])
    return faces,lambda p:p[ids]

def make(P):
    for name,o in P.items():
        me=o.data
        keys=me.shape_keys
        rest=arr(keys.key_blocks[0].data) if keys else arr(me.vertices)
        groups=[g.name for g in o.vertex_groups]
        w=np.zeros((len(rest),len(groups)))
        for v in me.vertices:
            for g in v.groups:w[v.index,g.group]=g.weight
        if name=='Dumpling':
            faces,xf=remap(rest,me,.088)
        elif name.startswith('Fold'):
            faces=[list(dict.fromkeys(min(x,220) for x in f.vertices)) for f in me.polygons]
            assert len(rest)==231 and not np.ptp(rest[220:],axis=0).any()
            xf=lambda a:a[:221]
        elif name=='Snuffle':
            faces,xf=nose(rest)
        else:
            faces,xf=tube(rest,10,name=='Corkscrew')
        mesh=b.data.meshes.new('V6 '+name)
        pts=xf(rest)
        mesh.from_pydata(pts.tolist(),[],faces.tolist() if isinstance(faces,np.ndarray) else faces)
        mesh.update()
        mesh.shade_smooth()
        for m in me.materials:mesh.materials.append(m)
        if name=='Dumpling':
            for n in ('Legs','Leg contours'):
                a=mesh.attributes.new(n,'FLOAT_VECTOR','POINT')
                a.data.foreach_set('vector',xf(arr(me.attributes[n].data,'vector')).astype('f').ravel())
        weights=xf(w) if name=='Dumpling' else np.ones((len(pts),1))
        assert np.allclose(weights.sum(axis=1),1,atol=.00001)
        o.data=mesh
        o.vertex_groups.clear()
        for idx,g in enumerate(groups):
            group=o.vertex_groups.new(name=g)
            for i in np.flatnonzero(weights[:,idx]>1e-7):
                group.add([int(i)],float(weights[i,idx]),'REPLACE')
        if keys:
            for k in keys.key_blocks:
                nk=o.shape_key_add(name=k.name,from_mix=False)
                nk.slider_min=k.slider_min
                nk.slider_max=k.slider_max
                nk.data.foreach_set('co',xf(arr(k.data)).astype('f').ravel())
            ad=mesh.shape_keys.animation_data_create()
            ad.action=keys.animation_data.action
            ad.action_slot=keys.animation_data.action_slot
        for m in list(o.modifiers):
            if m.type=='SUBSURF':o.modifiers.remove(m)
        T=pts[arr(mesh.loop_triangles,'vertices','i')]
        areas=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)*.5
        print(name,len(pts),len(T),'null triangles',int((areas<1e-10).sum()),flush=True)
