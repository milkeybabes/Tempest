"""Development-only extraction of original vector pictures, no runtime ROM or AVG.
Usage: python tools/extract_attract.py /path/to/tempest_py
"""
from pathlib import Path
import importlib.util,struct,sys,pprint
root=Path(sys.argv[1]); out=Path(__file__).resolve().parents[1]/'tempest'/'attract_tables.py'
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
def draw(words):
 words=words+[0x2000];mem[0x2000:0x2000+len(words)*2]=struct.pack('<'+'H'*len(words),*words)
 a=m.AVG(mem,prom,tuple(range(16)));a.go();a.run(10000000);assert a.halt
 return a.last_pass,(a.xpos,a.ypos)
def signed(v):return v if v<128 else v-256
# SCARNG: binary d>>5, linear (d<<2)&127. The colour slot is assigned natively.
# Store coordinates at each scale to retain AVG signed rounding exactly.
shapes={}
for name in ('VORBOX','VORLIT'):
 shapes[name]=tuple(tuple((x,y,X,Y,z) for x,y,X,Y,c,z in draw([0x7000|((d>>5)<<8)|((d*4)&127),0x6800,jsr(syms[name])])[0]) for d in range(0xA5))
# Original messages may use special copyright glyphs not in the regular alphabet.
messages={}
for name in ('MHIGHS','MATARI','MCREDI','MBOLIF','MCMODE','MCMOD1','MCMOD2','MCMOD3','MENTER','MPRMOV','MPRFIR','MPLAYR','MRANK','MPLYR2'):
 offset=syms[name];a=word(syms['ENGMSG']+offset);cs,y=mem[syms['MSGLBS']+offset:syms['MSGLBS']+offset+2];x=mem[a]
 words=[]
 while True:
  a+=1;v=mem[a];words.append(word(syms['VGMSGA']+(v&127)))
  if v&128:break
 def message(y):return draw([0x8040,0x7100,(signed(y)*4)&0x1fff,(signed(x)*4)&0x1fff,0x6800|(cs>>4),0x7000|((cs&15)<<8)]+words)
 messages[name]=(*message(y),cs&15)
 if name=='MATARI':messages['MATARI_LOGO']=(*message(0xd0),cs&15)
 if name in ('MPLAYR','MPRMOV','MPRFIR'):
  messages[name+'_ENTRY']=(*message({'MPLAYR':0xc0,'MPRMOV':0xa6,'MPRFIR':0x9c}[name]),cs&15)
initials=tuple(''.join(chr(65+v) if v<26 else ' ' for v in mem[syms['SCOINI']+i:syms['SCOINI']+i+3][::-1]) for i in range(21,-1,-3))
out.write_text('"""Original ALVROM/ALLANG vector artwork, extracted by tools/extract_attract.py."""\n'+ 'PICTURES = '+repr(shapes)+'\nMESSAGES = '+repr(messages)+'\nINITIALS = '+repr(initials)+'\n')
print(initials,[(k,len(v[0]),v[1],v[2]) for k,v in messages.items()]);print(out.stat().st_size)
