"""Extract ROM-free vector literals and skill screens from original ALLANG/RQRDSP.
Usage: python tools/extract_languages.py /path/to/tempest_py
"""
from pathlib import Path
import sys
from extract_skill import render, bonus_picture, syms, Bus, avg, prom
import extract_skill as sk
# Reuse exact reference routines with language pointer selected in each bus.
from functools import partial
from itertools import takewhile
orig=sk.Bus
# Construct vector messages directly via MSGS data, same as extract_attract.
import struct
m=Bus().mem
def word(a):return int.from_bytes(m[a:a+2],'little')
def signed(v):return v if v<128 else v-256
def literal(lang,name,y_override=None):
 offset=syms[name];a=word(syms[lang]+offset);cs,y=m[syms['MSGLBS']+offset:syms['MSGLBS']+offset+2];x=m[a]
 if y_override is not None:y=y_override
 words=[0x8040,0x7100,(signed(y)*4)&0x1fff,(signed(x)*4)&0x1fff,0x6800|(cs>>4),0x7000|((cs&15)<<8)]
 while True:
  a+=1;v=m[a];words.append(word(syms['VGMSGA']+(v&127)))
  if v&128:break
 words.append(0x2000);m[0x2000:0x2000+len(words)*2]=struct.pack('<'+'H'*len(words),*words)
 a=avg.AVG(m,prom,tuple(range(16)));a.go();a.run(10000000);assert a.halt
 return tuple(a.last_pass),(a.xpos,a.ypos),cs&15
# Load a variant of the supplied skill extraction function with its language pointer parameter.
import inspect
for f in ('render','bonus_picture'):
 src=inspect.getsource(getattr(sk,f)).replace('syms[\'ENGMSG\']','syms[LANG]')
 exec(src,sk.__dict__)
def prefix(seq):return tuple(x[0] for x in takewhile(lambda x:len(set(x))==1,zip(*seq)))
def suffix(seq):return prefix([x[::-1] for x in seq])[::-1]
messages={};skill={};bonus={}
for lang,label in [('ENGMSG','english'),('FREMSG','french'),('GERMSG','german'),('SPAMSG','spanish')]:
 sk.LANG=lang
 names=('MHIGHS','MATARI','MCREDI','MBOLIF','MCMODE','MCMOD1','MCMOD2','MCMOD3','MENTER','MPRMOV','MPRFIR','MPLAYR','MRANK','MPLYR2','M2GAME','MGAMOV','MPRESS','MINSER','MSPIKE','MSUPZA','MAPROA','MPLAY')
 d={n:literal(lang,n) for n in names}
 for n,y,new in [('MATARI',0xd0,'MATARI_LOGO'),('MPLAYR',0xc0,'MPLAYR_ENTRY'),('MPRMOV',0xa6,'MPRMOV_ENTRY'),('MPRFIR',0x9c,'MPRFIR_ENTRY'),('MGAMOV',0x30,'MGAMOV_HANDOVER'),('MPRESS',0,'MPRESS_CENTER')]:d[new]=literal(lang,n,y)
 messages[label]=d
 if label=='english':continue
 # Strip the cursor (last 4 segments); find shared suffix/prefix using all windows.
 base=[sk.render(left=l)[0][:-4] for l in range(25)]
 tail=suffix(base);head=prefix([x[:-len(tail)] for x in base]);windows=tuple(x[len(head):-len(tail)] for x in base)
 heads=[head];raw=sk.render(player=1)[0][:-4];end=windows[0]+tail;assert raw[-len(end):]==end;heads.append(raw[:-len(end)])
 times=[]
 for t in range(11):
  raw=sk.render(time=t)[0][:-4];p=head+windows[0];assert raw[:len(p)]==p;times.append(raw[len(p):])
 for l in (0,1,4,12,23):
  for p in (0,1):
   for t in (0,3,9):
    raw=sk.render(left=l,player=p,time=t)[0][:-4];assert raw==heads[p]+windows[l]+times[t],(label,l,p,t)
 skill[label]=(tuple(heads),windows,tuple(times));bonus[label]=tuple(sk.bonus_picture(i) for i in range(28))
 print(label,len(head),len(tail),flush=True)
out=Path(__file__).resolve().parents[1]/'tempest'/'language_tables.py'
out.write_text('"""Original ALLANG multilingual vector literals and RQRDSP components."""\n'+f'LITERALS = {messages!r}\nSKILL = {skill!r}\nBONUS = {bonus!r}\n')
print(out.stat().st_size)
