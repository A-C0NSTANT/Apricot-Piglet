"""Paired EEVEE frames. Measure silhouettes excluding the transparent background."""
from PIL import Image
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import pathlib, csv, json
root=pathlib.Path(__file__).resolve().parent
import sys
folder=pathlib.Path(sys.argv[1])
def read(tag,f):
    return np.asarray(Image.open(folder/f'{tag}_{f:03}.png').convert('RGBA'))
def metrics(a,b):
    # symmetric nearest contour distance from foreground boundary pixel centres
    ca=np.column_stack(np.where(a & ~ndi.binary_erosion(a)))
    cb=np.column_stack(np.where(b & ~ndi.binary_erosion(b)))
    if len(ca)==0 or len(cb)==0:return [None]*5
    ds=np.r_[cKDTree(cb).query(ca)[0],cKDTree(ca).query(cb)[0]]
    return [round(100*np.count_nonzero(a&b)/np.count_nonzero(a|b),5),round(float(ds.mean()),4),*np.round(np.percentile(ds,[95,99,100]),3).tolist()]
def masks(p):
    m=p[:,:,3]>=128
    return m,m&(p[:,:,1]<90)&(p[:,:,0]>185)&(p[:,:,0]<245)&(p[:,:,2]>100)&(p[:,:,2]<150)
rows=[]
for tag in ['V6','Film','GLB']:
    for f in [1,54,161,300,485,609,758,790]:
        assert (folder/f'{tag}_{f:03}.png').exists()
        A=read('V5',f)
        B=read(tag,f)
        assert A.shape==B.shape==(1080,1920,4)
        a=masks(A);b=masks(B)
        r={'tag':tag,'frame':f}
        for name,x,y in zip(('silhouette','rim'),a,b):
            vals=metrics(x,y)
            for attr,val in zip(('IoU_pct','avg_px','p95_px','p99_px','max_px'),vals):r[name+'_'+attr]=val
        union=a[0]|b[0]
        r['bottom_change_px']=int(np.where(b[0])[0].max()-np.where(a[0])[0].max())
        r['different_gt_8_pct']=round(float((np.abs(A.astype('i')-B).max(axis=2)[union]>8).mean()*100),5)
        rows.append(r)
        if tag=='V6':
            print(f,'box',Image.fromarray(a[0]).getbbox(),'ear',Image.fromarray(a[1]).getbbox())
with (folder/'metrics.csv').open('w',newline='') as fp:
    w=csv.DictWriter(fp,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for tag in ('V6','Film','GLB'):
    cases=[row for row in rows if row['tag']==tag]
    if len(cases):
        for k in ('silhouette_IoU_pct','silhouette_avg_px','silhouette_p95_px','silhouette_p99_px','silhouette_max_px','different_gt_8_pct','rim_IoU_pct','rim_p95_px','rim_max_px'):
            v=[q[k] for q in cases]
            print(tag,k,round(np.mean(v),5),min(v),max(v))
