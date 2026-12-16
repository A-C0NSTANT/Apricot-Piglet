"""Write 840 samples of the exact 19 animated parameters of V6 Far limbs."""
import bpy as b, numpy as np
from pathlib import Path
out=Path(__file__).resolve().parents[1]
g=next(n for n in b.data.node_groups if 'Far limbs' in n.name)
def series(label):
    n=next(n for n in g.nodes if n.label==label)
    paths=[s.path_from_id('default_value') for s in (n.outputs if n.type=='VALUE' else n.inputs)]
    return [[g.animation_data.action.fcurves.find(path).evaluate(i) for i in range(1,841)] for path in paths]
values=series('原镜头 / Shot')
for part in ['Fore.L','Fore.R','Hind.L','Hind.R']:
    values+=series('腿心 / '+part)+series('交叠与缓动 / '+part)
arr=np.array(values,'<f4').T
assert arr.shape==(840,19) and np.isfinite(arr).all()
arr.tofile(out/'Apricot_Light.bin')
print(arr[0])
