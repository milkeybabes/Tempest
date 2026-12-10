"""Development-only check against the supplied original project's mathbox.py.
Usage: python tools/compare_projection.py /path/to/tempest_py
No reference files are needed to run the native game.
"""
import importlib.util,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tempest.geometry import Well,NEAR,FAR
p=Path(sys.argv[1]);spec=importlib.util.spec_from_file_location('reference_mathbox',p/'tempest/mathbox.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
count=0
for n in range(1,17):
    w=Well(n)
    for depth in range(NEAR,FAR+1):
        d=depth-w.eye_y
        for x,z in w.vertices:
            expected=[]
            for value,eye,offset in ((x,128,0),(z,w.eye_z,w.center_z)):
                m=mod.MathBox();m.go(12,15);m.go(21,d&255);m.go(22,d>>8)
                delta=abs(value-eye);m.go(14,delta);m.go(20,delta)
                expected.append(offset+(-m.result if value<eye else m.result))
            assert w.project(x,z,depth)==tuple(expected),(n,depth,x,z,w.project(x,z,depth),expected)
            count+=1
print(f'{count:,} projected points / {2*count:,} axis divisions match the reference Math Box.')
