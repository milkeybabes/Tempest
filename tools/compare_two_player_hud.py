"""Compare both player HUDs against original assembled vector template."""
from pathlib import Path
import sys
# Existing comparison sets up AVG and checks single-player template first.
exec((Path(__file__).with_name('compare_hud.py')).read_text())
base=[word(i) for i in range(start,syms['SC2END'],2)]+[0x2000]
count=cases=0
for level in (1,17,33,49,65,81,99):
 for active in (0,1):
  for score1,score2 in ((0,0),(150,100),(12345,987654)):
   for l1,l2 in ((3,3),(1,2),(0,4),(5,0)):
    words=base.copy()
    def patch(name,seq):
     off=(syms[name]-start)//2;words[off:off+len(seq)]=seq
    def text(s):return [word(syms['VGMSGA']+2*chars.index(c)) for c in s]
    for i,(score,lives) in enumerate(((score1,l1),(score2,l2))):
     prefix=f'SCP{i+1}'
     patch(prefix+'SA',[0x7000 if i==active else 0x7100]);patch(prefix+'SC',text(digits(score,6)))
     patch(prefix+'LI',[jsr(syms['LIFE1' if j<lives-int(i==active) else 'LIFE0']) for j in range(6)])
    patch('SCHISC',text(digits(10101,6)));patch('SCLEVL',text(digits(level,2)));patch('SCHIIN',text('EJD'))
    palette=Well(level).palette+(0,)*8
    expected=draw(words,palette);actual=encode(score_segments(score1,l1,level,palette,10101,'EJD',0 if active==0 else 1,(score2,l2),active))
    assert expected==actual,(level,active,score1,score2,l1,l2,next(((a,b) for a,b in zip(actual,expected) if a!=b),None),len(actual),len(expected))
    count+=len(actual);cases+=1
print(f'{cases} two-player templates, {count} exact segments')
