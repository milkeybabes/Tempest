"""Compare native two-player HISCHK sorting and initials-entry order."""
from pathlib import Path
exec((Path(__file__).with_name('compare_highscores.py')).read_text())
for _ in range(120):
 s=Scores();s.ranks=sorted([r.randrange(1000000) for _ in range(99)],reverse=True);s.ranks[58:]=[v//100*100 for v in s.ranks[58:]];s.rows=[('ABC',v) for v in s.ranks[:8]]
 for i,(off,v) in enumerate(zip(offsets,s.ranks)):
  x=bcd(v);m[base+off+1:base+off+3]=x[1:]
  if i<58:m[base+off]=x[0]
 for i in range(8):m[inital+21-i*3:inital+24-i*3]=bytes([2,1,0])
 a=r.randrange(1000000);d=r.choice([a,r.randrange(1000000),0,999999]);last=r.randrange(2)
 for sym,score in (('LSCORL',a),('RSCORL',d)):m[syms[sym]:syms[sym]+3]=bcd(score)
 m[syms['OPTIN1']]=0;m[syms['NUMPLA']]=1;m[syms['PLAYUP']]=last
 run('HISCHK',syms['INTLDR']);ranks=s.qualify_pair(a,d)
 assert tuple(m[syms['RANKS']:syms['RANKS']+2])==ranks,(a,d,ranks,tuple(m[syms['RANKS']:syms['RANKS']+2]))
 order=m[syms['FLGNHI']];assert (order&3,(order>>2)&3)==(last+1,2-last),(last,order)
 for i,off in enumerate(offsets):
  actual=from_bcd(m[base+off:base+off+3] if i<58 else bytes([0])+m[base+off+1:base+off+3]);assert actual==s.ranks[i],(i,actual,s.ranks[i])
 for i,(name,v) in enumerate(s.rows):
  actual=''.join(LETTERS[x] for x in m[inital+21-i*3:inital+24-i*3][::-1]);assert actual==name,(i,actual,name)
print('120 two-player ranking tables and entry orders exact')
