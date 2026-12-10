"""Development-only oracle for RQRDSP; extracts independent vector components."""
from pathlib import Path
import importlib.util,sys
root=Path(sys.argv[1]);out=Path(__file__).resolve().parents[1]/'tempest'/'skill_tables.py'
def load(name):
 s=importlib.util.spec_from_file_location(name,root/'tempest'/f'{name}.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
cpu,avg=load('cpu6502'),load('avg')
syms={}
for line in (root/'build/symbols.txt').read_text().splitlines():
 p=line.split()
 if len(p)>=2:
  try:syms.setdefault(p[1],int(p[0],16))
  except ValueError:pass
class Bus:
 def __init__(self):
  self.mem=bytearray(65536);self.mem[0x9000:0xe000]=(root/'build/program_9000_dfff.bin').read_bytes();self.mem[0x3000:0x4000]=(root/'build/vectorrom_3000_3fff.bin').read_bytes()
 def read(self,a,cyc):return self.mem[a]
 def write(self,a,v,cyc):self.mem[a]=v
 def is_io(self,a):return False
 def is_ram(self,a):return True
prom=(root/'build/roms/136002-125.d7').read_bytes()
def render(left=0,slot=2,player=0,time=10,maximum=27):
 b=Bus();m=b.mem;c=cpu.CPU(b)
 def setv(n,v):m[syms['QTMPAU' if n=='QTMPAUS' else n]]=v
 def word(n,v):a=syms[n];m[a:a+2]=v.to_bytes(2,'little')
 word('LITRAL',syms['ENGMSG']);word('VGLIST',0x2000)
 for n,v in [('COLOR',255),('LEFSID',left),('RITSID',left+4),('CURSL1',left+slot),('HIRATE',maximum),('QTMPAUS',int(str(time),16)),('PLAYUP',player)]:setv(n,v)
 c.pc=syms['RQRDSP'];c.s=0xfd;c.d=0;c.i=1;m[0x1fe]=0xff;m[0x1ff]=0x7f
 for i in range(150000):
  if c.pc==0x8000:break
  c.step()
 else:raise AssertionError(hex(c.pc))
 end=int.from_bytes(m[syms['VGLIST']:syms['VGLIST']+2],'little');m[end:end+2]=b'\x00\x20';a=avg.AVG(m,prom,tuple(range(16)));a.go();a.run(10000000);assert a.halt
 return tuple(a.last_pass),m[syms['LEFSID']]

def bonus_picture(index):
 b=Bus();m=b.mem;c=cpu.CPU(b)
 for n,v in [('LITRAL',syms['ENGMSG']),('VGLIST',0x2000)]:
  a=syms[n];m[a:a+2]=v.to_bytes(2,'little')
 m[syms['COLOR']]=255
 def run(n,x):
  c.pc=syms[n];c.x=x;c.s=0xfd;c.d=0;c.i=1;m[0x1fe]=0xff;m[0x1ff]=0x7f
  for _ in range(150000):
   if c.pc==0x8000:return
   c.step()
  raise AssertionError(hex(c.pc))
 run('MSGS',syms['MBONPT']);run('BODSPL',index)
 end=int.from_bytes(m[syms['VGLIST']:syms['VGLIST']+2],'little');m[end:end+2]=b'\x00\x20'
 a=avg.AVG(m,prom,tuple(range(16)));a.go();a.run(10000000);assert a.halt
 return tuple(a.last_pass)

def split(lines,player):
 i=len(lines)-4
 while i and min(lines[i-1][1],lines[i-1][3])>12000000:i-=1
 n=(74,78)[player]
 return lines[:n],lines[n:i],lines[i:-4],lines[-4:]

if __name__=='__main__':
 heads=tuple(split(render(player=p)[0],p)[0] for p in range(2))
 windows=tuple(split(render(left=l)[0],0)[1] for l in range(25))
 times=tuple(split(render(time=t)[0],0)[2] for t in range(11))
 cursors=tuple(split(render(slot=s,maximum=4)[0],0)[3] for s in range(5))
 # Validate independent components with different player, scroll, timer and cursor combinations.
 count=0
 for l in range(25):
  for s in (0,2,4):
   if l+s>27:continue
   p=l%2;t=(l+s)%11;maximum=min(27,l+4)
   raw,left=render(l,s,p,t,maximum)
   actual=heads[p]+windows[left]+times[t]+cursors[l+s-left]
   assert raw==actual,(l,s,p,t,left,len(raw),len(actual))
   count+=len(raw)
 m=Bus().mem;levels=tuple(v+1 for v in m[syms['LEVEL']:syms['LEVEL']+28]);bonuses=tuple(int(''.join(f'{v:02x}' for v in m[syms['BONPTM']+2*i:syms['BONPTM']+2*i+2][::-1]))*100 for i in range(28))
 out.write_text('"""Original RQRDSP vector components, LEVEL and BONPTM extracted by tools/extract_skill.py."""\n'+''.join(f'{k} = {v!r}\n' for k,v in [('LEVELS',levels),('BONUSES',bonuses),('HEADS',heads),('WINDOWS',windows),('TIMES',times),('CURSORS',cursors),('BONUS_PICTURES',tuple(bonus_picture(i) for i in range(28)))]))
 print('Verified',count,'segments across mixed complete screens')
