"""Development-only verification: python tools/compare_hud.py /path/to/tempest_py."""
from pathlib import Path
import importlib.util,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tempest.hud import score_segments,message_segments,digits
from tempest.geometry import Well
root=Path(sys.argv[1])
spec=importlib.util.spec_from_file_location('avg',root/'tempest/avg.py'); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
mem=bytearray(65536);mem[0x3000:0x4000]=(root/'build/vectorrom_3000_3fff.bin').read_bytes();mem[0x9000:0xe000]=(root/'build/program_9000_dfff.bin').read_bytes();prom=(root/'build/roms/136002-125.d7').read_bytes()
syms={}
for line in (root/'build/symbols.txt').read_text().splitlines():
 p=line.split()
 if len(p)>=2:
  try:syms.setdefault(p[1],int(p[0],16))
  except ValueError:pass

def word(a):return int.from_bytes(mem[a:a+2],'little')
def jsr(a):return 0xa000|((a-0x2000)//2)
def draw(words,palette):
 mem[0x2000:0x2000+len(words)*2]=struct.pack('<'+'H'*len(words),*words)
 a=m.AVG(mem,prom,palette);a.go();a.run(10000000);assert a.halt
 return a.last_pass

def encode(lines):return [(round(s.a[0]*65536),round(s.a[1]*65536),round(s.b[0]*65536),round(s.b[1]*65536),s.color,s.intensity) for s in lines]
chars=' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
start=syms['SCORES']; end=syms['SC1END']
base=[word(i) for i in range(start,end,2)]+[0x2000]
def compare(score,lives,level,high,initials):
 words=base.copy()
 def patch(name,seq):
  off=(syms[name]-start)//2;words[off:off+len(seq)]=seq
 def text(s):return [word(syms['VGMSGA']+2*chars.index(c)) for c in s]
 patch('SCP1SA',[0x7000]);patch('SCP1SC',text(digits(score,6)))
 patch('SCP1LI',[jsr(syms['LIFE1' if i<lives-1 else 'LIFE0']) for i in range(6)])
 patch('SCHISC',text(digits(high,6)));patch('SCLEVL',text(digits(level,2) if level else '  '));patch('SCHIIN',text(initials))
 palette=Well(level or 1).palette+(0,)*8
 expected=draw(words,palette);actual=encode(score_segments(score,lives,level,palette,high,initials))
 assert actual==expected,(score,lives,level,next(((a,b) for a,b in zip(actual,expected) if a!=b),None),len(actual),len(expected))
 return len(actual)
count=cases=0
for level in (0,1,17,33,49,65,81,99):
 for score in (0,5,150,12345,987654):
  for lives in range(1,7):
   count+=compare(score,lives,level,10101,'DJE');cases+=1
print(f'{cases} score templates, {count} exact coordinate/color/intensity segment matches')
# Verify the message fields against assembled English literals, plus actual AVG output.
msg_count=0
for level in (1,17,33,49,65,81):
 palette=Well(level).palette+(0,)*8
 for name in ('MGAMOV','MPRESS','MINSER','MSPIKE','MSUPZA','MAPROA','MPLAY','MPLAYR'):
  offset=syms[name];a=word(syms['ENGMSG']+offset);cs,y=mem[syms['MSGLBS']+offset:syms['MSGLBS']+offset+2];x=mem[a]
  def signed(v):return v if v<128 else v-256
  words=[0x8040,0x7100,(signed(y)*4)&0x1fff,(signed(x)*4)&0x1fff,0x68c0|(cs>>4),0x7000|((cs&15)<<8)]
  while True:
   a+=1;v=mem[a];words.append(word(syms['VGMSGA']+(v&127)))
   if v&128:break
  expected=draw(words+[0x2000],palette);actual=encode(message_segments(name,palette))
  assert actual==expected,(name,level,next(((a,b) for a,b in zip(actual,expected) if a!=b),None))
  msg_count+=len(actual)
print(f'48 message templates, {msg_count} exact segment matches')
