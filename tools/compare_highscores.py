"""Development oracle: compare source HISCHK and GINICO/GETINI. No runtime CPU."""
from pathlib import Path
import importlib.util,sys,random
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tempest.highscore import Scores,ginico,LETTERS
root=Path(sys.argv[1]);spec=importlib.util.spec_from_file_location('cpu6502',root/'tempest/cpu6502.py');cpu=importlib.util.module_from_spec(spec);spec.loader.exec_module(cpu)
class Bus:
 def __init__(self):
  self.mem=bytearray(65536);self.mem[0x9000:0xe000]=(root/'build/program_9000_dfff.bin').read_bytes()
 def read(self,a,cyc):return self.mem[a]
 def write(self,a,v,cyc):self.mem[a]=v
 def is_io(self,a):return False
 def is_ram(self,a):return True
b=Bus();m=b.mem;c=cpu.CPU(b)
syms={}
for line in (root/'build/symbols.txt').read_text().splitlines():
 p=line.split()
 if len(p)>=2:
  try:syms.setdefault(p[1],int(p[0],16))
  except ValueError:pass
def run(name,stop=0x8000):
 c.pc=syms[name];c.s=0xfd;c.d=0;c.i=1;m[0x1fe]=0xff;m[0x1ff]=0x7f
 for _ in range(150000):
  if c.pc==stop:return
  c.step()
 raise AssertionError(hex(c.pc))
r=random.Random(81)
for _ in range(8192):
 letter=r.randrange(27);phase=r.randrange(256);delta=r.randrange(256)
 c.a=letter;m[syms['CURSPO']]=phase;m[syms['TBHD']]=delta;c.c=r.randrange(2)
 run('GINICO');v=c.a
 v=26 if v&128 else 0 if v>=27 else v
 assert (v,m[syms['CURSPO']])==ginico(letter,phase,delta),(letter,phase,delta,v)
print('GINICO:',8192,'exact')
# Stop at INTLDR: compare the actual sort routine, omit unrelated EAROM writes.
m[syms['WRBOOK']]=0x60
base=syms['HRANKL'];inital=syms['INITAL']
def bcd(n):return bytes(int(f'{n:06d}'[i:i+2],16) for i in (4,2,0))
def from_bcd(bs):return int(''.join(f'{x:02x}' for x in bs[::-1]))
count=0
for _ in range(300):
 s=Scores();s.ranks=sorted([r.randrange(1000000) for _ in range(99)],reverse=True);s.ranks[58:]=[v//100*100 for v in s.ranks[58:]];s.rows=[('ABC',v) for v in s.ranks[:8]]
 offsets=[253-i*3 for i in range(58)]+[80-i*2 for i in range(41)]
 for i,(off,v) in enumerate(zip(offsets,s.ranks)):
  x=bcd(v);m[base+off+1:base+off+3]=x[1:]
  if i<58:m[base+off]=x[0]
 for i in range(8):m[inital+21-i*3:inital+24-i*3]=bytes([2,1,0])
 score=r.choice([r.randrange(1000000),s.ranks[r.randrange(99)],0,999999]);m[syms['LSCORL']:syms['LSCORL']+3]=bcd(score)
 m[syms['OPTIN1']]=0;m[syms['NUMPLA']]=0;m[syms['PLAYUP']]=0
 run('HISCHK',syms['INTLDR']);rank=s.qualify(score)
 assert m[syms['RANKS']]==rank,(score,rank,m[syms['RANKS']])
 for i,off in enumerate(offsets):
  actual=from_bcd(m[base+off:base+off+3] if i<58 else bytes([0])+m[base+off+1:base+off+3]);assert actual==s.ranks[i],(i,actual,s.ranks[i])
 for i,(name,v) in enumerate(s.rows):
  actual=''.join(LETTERS[x] for x in m[inital+21-i*3:inital+24-i*3][::-1]);assert actual==name,(i,actual,name)
 count+=1
print('HISCHK:',count,'rank and complete table comparisons exact')
