"""Development-only AVG comparison: python tools/compare_enemy_explosion.py /path/to/tempest_py."""
import importlib.util,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tempest.enemy_explosion import Burst
from tempest.geometry import Well,beam,perspective_scale,NEAR
from tempest.tables import EYE_DEPTH
p=Path(sys.argv[1]);spec=importlib.util.spec_from_file_location('ref_avg',p/'tempest/avg.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
mem=bytearray(65536);mem[0x3000:0x4000]=(p/'build/vectorrom_3000_3fff.bin').read_bytes();prom=(p/'build/roms/136002-125.d7').read_bytes()
syms={}
for line in (p/'build/symbols.txt').read_text().splitlines():
    fields=line.split()
    if len(fields)>=2:
        try:syms.setdefault(fields[1],int(fields[0],16))
        except ValueError:pass

def check(w,depth,age,kind):
    b,l=perspective_scale(NEAR+EYE_DEPTH[w.id],depth-w.eye_y) if depth>=NEAR else (1,0)
    name=f'EXPL{1+age//4}' if not kind else f'FUSEX{5-kind}'
    words=[0x7000|(b<<8)|l,0x6000|(max(10,(b^7)*2)<<4),0xa000|((syms[name]-0x2000)//2),0x2000]
    mem[0x2000:0x2008]=struct.pack('<4H',*words)
    avg=ref.AVG(mem,prom,w.palette+(0,)*8);avg.go();avg.run(1000000);assert avg.halt
    x,y=beam(w.mid(3,depth));got=[]
    for s in Burst(3,depth,age,kind).segments(w):
        got.append(tuple(round(v*65536) for v in (s.a[0]-x,s.a[1]-y,s.b[0]-x,s.b[1]-y))+(s.color,s.intensity))
    assert got==avg.last_pass,(name,depth,b,l,got,avg.last_pass)
    return len(got)

cases=segments=0
for level in range(1,17):
    w=Well(level)
    for depth in (16,17,32,64,96,128,160,192,240):
        for age in (3,6,9,12,15):
            segments+=check(w,depth,age,0);cases+=1
for level in (11,33,49,65,81):
    for kind in (2,3,4):
        segments+=check(Well(level),100,3,kind);cases+=1
print(f'{cases} picture/scale cases, {segments} exact relative vector segment comparisons')
