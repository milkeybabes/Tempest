"""Optional source oracle, development only. python tools/compare_attract.py /path/to/tempest_py"""
from pathlib import Path
from types import SimpleNamespace as Obj
from random import Random
import importlib.util,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tempest.attract import Logo,auto_delta,PALETTE
root=Path(sys.argv[1])
def load(name):
 spec=importlib.util.spec_from_file_location(name,root/'tempest'/f'{name}.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
cpu,avg=load('cpu6502'),load('avg')
class Bus:
 def __init__(self):
  self.mem=bytearray(65536);self.mem[0x9000:0xe000]=(root/'build/program_9000_dfff.bin').read_bytes();self.mem[0x3000:0x4000]=(root/'build/vectorrom_3000_3fff.bin').read_bytes()
 def read(self,a,cyc):return self.mem[a]
 def write(self,a,v,cyc):self.mem[a]=v
 def is_io(self,a):return False
 def is_ram(self,a):return True
b=Bus();m=b.mem;c=cpu.CPU(b)
def run(addr):
 c.pc=addr;c.s=0xfd;c.d=0;c.i=1;m[0x1fe]=0xff;m[0x1ff]=0x7f
 for _ in range(150000):
  if c.pc==0x8000:return
  c.step()
 raise AssertionError(hex(c.pc))
# Assembled AUTOCU, with active slots, empty slots and ties; POLDEL included.
r=Random(81);count=0
for _ in range(4096):
 pos=r.randrange(16);opened=r.randrange(2);m[0x111]=0x80 if opened else 0;m[0x200]=pos;m[0x11c]=6
 es=[]
 for i in range(7):
  depth=r.choice((0,0,16,16,30,60,240));lane=r.randrange(15 if opened else 16)
  m[0x2df+i]=depth;m[0x2b9+i]=lane
  if depth:es.append(Obj(slot=i,depth=depth,lane=lane))
 run(0x97c5)
 actual=c.a if c.a<128 else c.a-256
 assert actual==auto_delta(pos*16,es,opened),(pos,opened,es,actual)
 count+=1
print('AUTOCU cases:',count)
# Actual BOXPRO/LOGPRO and SCARNG emitted lists, not a second native animation.
prom=(root/'build/roms/136002-125.d7').read_bytes()
m[0xac:0xae]=(0xd031).to_bytes(2,'little');run(0xb0e7)
logo=Logo();assert (m[0x14d],m[0x14e],m[4])==(logo.near,logo.far,223)
segments=0
for i in range(223):
 assert (m[0x14d],m[0x14e],m[1])==(logo.near,logo.far,0x12 if logo.kind=='VORBOX' else 0x14),(i,logo.near,logo.far,list(m[0x14d:0x14f]),m[1])
 m[0x74:0x76]=(0x2000).to_bytes(2,'little');m[0x9e]=255
 run(0xb102 if logo.kind=='VORBOX' else 0xb131)
 end=int.from_bytes(m[0x74:0x76],'little');m[end:end+2]=b'\x00\x20'
 a=avg.AVG(m,prom,PALETTE+(0,)*8);a.go();a.run(10000000);assert a.halt
 actual=[(round(s.a[0]*65536),round(s.a[1]*65536),round(s.b[0]*65536),round(s.b[1]*65536),s.color,s.intensity) for s in logo.segments()]
 assert actual==a.last_pass,(i,len(actual),len(a.last_pass),next(((x,y) for x,y in zip(actual,a.last_pass) if x!=y),None))
 segments+=len(actual);logo.advance()
print('Logo display updates:',223,'exact segments:',segments)
