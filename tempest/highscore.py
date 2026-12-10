"""ALSCO2 HISCHK / GETINI / GINICO and ALWELG PRBOOM.
EAROM is represented by an atomic JSON file (only three scores are nonvolatile).
"""
from pathlib import Path
import json
from .attract_tables import INITIALS
from .geometry import Segment,project,UNIT

LETTERS='ABCDEFGHIJKLMNOPQRSTUVWXYZ '
DEFAULT_LADDER=tuple((name,10101) for name in INITIALS)

class Scores:
    def __init__(self,path=None):
        self.path=Path(path) if path is not None else None
        self.error=None
        self.reset()
    def reset(self):
        self.error=None
        self.rows=list(DEFAULT_LADDER)
        self.ranks=[score for _,score in self.rows]+[0]*91
        if self.path is not None:
            try:
                doc=json.loads(self.path.read_text(encoding='utf-8'))
                rows=doc['top_three']
                if not isinstance(rows,list) or len(rows)!=3:raise ValueError('expected three entries')
                if not all(isinstance(row,list) and len(row)==2 and isinstance(row[0],str) and len(row[0])==3 and all(c in LETTERS for c in row[0]) and type(row[1]) is int and 0<=row[1]<=999999 for row in rows):raise ValueError('invalid high-score entry')
                if not rows[0][1]>=rows[1][1]>=rows[2][1]>=10101:raise ValueError('invalid score order')
                self.rows[:3]=[tuple(row) for row in rows]
                self.ranks[:3]=[score for _,score in self.rows[:3]]
            except FileNotFoundError:pass
            except (OSError,ValueError,TypeError,KeyError) as exc:self.error=str(exc)
    def qualify(self,score):
        score=int(score)%1000000
        # HISCHK uses descending packed BCD slots. At the precision boundary
        # Y=$52 shares its low byte with the next slot's high byte; reproduce
        # the source's byte order, including that overlap.
        offsets=[253-i*3 for i in range(58)]+[80-i*2 for i in range(41)]
        packed=bytearray(256)
        def bcd(n):return bytes(int(f'{n:06d}'[i:i+2],16) for i in (4,2,0))
        def unpack(off):
            vals=packed[off:off+3] if off>=82 else bytes([0])+packed[off+1:off+3]
            return int(''.join(f'{v:02x}' for v in vals[::-1]))
        for off,v in zip(offsets,self.ranks):
            low,mid,high=bcd(v);packed[off+1:off+3]=bytes([mid,high])
            if off>=82:packed[off]=low
        low,mid,high=bcd(score)
        rank=next((i for i,off in enumerate(offsets[:-1]) if (high,mid,low if off>=82 else 0)>(packed[off+2],packed[off+1],packed[off] if off>=82 else 0)),None)
        if rank is None:
            self.ranks=[unpack(off) for off in offsets];return 98
        for off in offsets[rank:-1]:
            packed[off+1],mid=mid,packed[off+1]
            packed[off+2],high=high,packed[off+2]
            if off>=82:packed[off],low=low,packed[off]
        self.ranks=[unpack(off) for off in offsets]
        if rank<8:
            self.rows.insert(rank,('A  ',score));self.rows.pop()
        return rank+1
    def qualify_pair(self,score1,score2):
        # HISCHK inserts P2 first, then P1. Adjust P2 rank for the second insertion.
        r2=self.qualify(score2);r1=self.qualify(score1)
        if r1<=r2<99:r2+=1
        return r1,r2
    def set_letter(self,rank,index,letter):
        name,score=self.rows[rank-1]
        self.rows[rank-1]=(name[:index]+letter+name[index+1:],score)
    def save(self):
        if self.path is None:return True
        tmp=self.path.with_suffix(self.path.suffix+'.tmp')
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            tmp.write_text(json.dumps({'top_three':self.rows[:3]},indent=2)+'\n',encoding='utf-8')
            tmp.replace(self.path);self.error=None;return True
        except OSError as exc:
            self.error=str(exc);return False

def signed(v):
    v &=255
    return v-256 if v&128 else v

def ginico(letter,phase,counts):
    """GINICO, including ASL truncation and carry from ADC CURSPO."""
    counts=signed(counts)
    total=phase+((counts<<3)&255)
    value=letter+(total>>8)-(counts<0)
    return (26 if value<0 else 0 if value>=27 else value),total&255

class InitialsEntry:
    def __init__(self,scores,rank,phase=0):
        self.scores=scores;self.rank=rank;self.index=0;self.phase=phase&255
        self.timer=0x60;self.counts=0;self.pending=0;self.done=False;self.completed=False
    def spin(self,counts):self.pending=max(-240,min(240,self.pending+int(counts)))
    def sample(self):
        step=max(-7,min(7,self.pending));self.pending-=step;self.counts=signed(self.counts+step)
    def update(self,tick,confirm=False):
        if self.done:return
        if tick&31==0:
            self.timer-=1
            if self.timer<=0:self.done=True;return
        name=self.scores.rows[self.rank-1][0]
        value,self.phase=ginico(LETTERS.index(name[self.index]),self.phase,self.counts)
        self.counts=0
        self.scores.set_letter(self.rank,self.index,LETTERS[value])
        if confirm:
            self.index+=1
            if self.index==3:
                self.done=self.completed=True
                if self.rank<=3:self.scores.save()
            else:self.scores.set_letter(self.rank,self.index,'A')

class Celebration:
    """INBOOM / PRBOOM / TIMLAU / UPARPO / DECPAR. Host RNG replaces POKEY reads."""
    def __init__(self,rng,eye_z,palette):
        self.rng=rng;self.eye_z=eye_z;self.palette=palette
        self.timer=0x20;self.particles=[None]*16;self.fraction=[[0,0,0] for _ in range(16)]
        self.done=False
    def update(self,tick,sound):
        active=bool(self.timer)
        for i in range(15,-1,-1):
            p=self.particles[i]
            if p is None:
                if self.timer:
                    v=[]
                    for axis in range(3):
                        low=self.rng.randrange(256);high=self.rng.randrange(8)
                        if low&1:high=-high
                        if axis==1 and high>=0:high=-high
                        v.append(high*256+low)
                    self.particles[i]=([128*256+f for f in self.fraction[i]],v)
                    sound.start('EX')
                continue
            active=True;pos,vel=p
            for a in range(3):
                pos[a]=(pos[a]+vel[a])&65535
                self.fraction[i][a]=pos[a]&255
                vel[a]=max(0,vel[a]-0x20) if vel[a]>=0 else min(0,vel[a]+0x20)
            if any(not 0x10<=p>>8<0xf0 for p in pos) or not any(vel):self.particles[i]=None
        if not tick&1 and self.timer:self.timer-=1
        self.done=not active
    def segments(self):
        lines=[]
        for i in range(15,-1,-1):
            p=self.particles[i]
            if p is None:continue
            x,y,z=(n>>8 for n in p[0]);X,Y=project(x,z,y,-32,self.eye_z,0)
            # CALMAG sets binary scale based on the depth nibble; zero-length VGDOT.
            binary=3 if y>>4 else 2
            scale=255/(256*(2**binary));pt=(X*scale,-Y*scale)
            lines.append(Segment(pt,pt,self.palette[0 if i&7==7 else i&7],10))
        return lines
