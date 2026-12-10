"""ALDIS2 CHPLKI/TSPTIM and ALVROM SPLAT, SHRAP, SPLFU, SPARK.
Native vector pictures; no virtual AVG or CPU. Display advances at the
original main-loop cadence; bullet sequence checked against assembled Atari
code. Exact whole-screen MAME timing and beam rounding pending.
"""
from dataclasses import dataclass
from .geometry import Segment,beam,WHITE,YELLOW,RED,BLUE
from .tables import STAR_PATTERNS

# SCVEC absolute source coordinates before CM (2 for SPLAT, 4 for SHRAP).
SPLAT = ((24, -8, False, 0), (56, 8, True, 0), (32, 12, True, 0), (36, 20, True, 2), (28, 21, True, 2), (34, 32, True, 1), (16, 22, True, 1), (18, 48, True, 0), (4, 40, True, 0), (-10, 45, True, 2), (-12, 18, True, 2), (-46, 24, True, 1), (-28, 0, True, 1), (-38, -8, True, 0), (-32, -10, True, 0), (-38, -23, True, 2), (-13, -14, True, 2), (-16, -34, True, 0), (-12, -32, True, 0), (-8, -44, True, 1), (4, -32, True, 1), (16, -44, True, 2), (18, -24, True, 2), (34, -30, True, 1), (24, -8, True, 1), (0, 0, False, 1))
SHRAP = ((32, -14, False, True), (37, -14, True, False), (37, -19, True, False), (58, -7, True, False), (46, -6, True, False), (48, -8, True, False), (32, -14, True, False), (16, 6, False, True), ('dot',), (18, 30, False, True), (34, 22, True, False), (44, 22, True, False), (18, 30, True, False), (16, 48, False, True), ('dot',), (-4, 48, False, True), (-32, 40, True, False), (-19, 32, True, False), (-21, 36, True, False), (-14, 36, True, False), (-22, 38, True, False), (-4, 48, True, False), (-12, 16, False, True), ('dot',), (-44, 24, False, True), ('dot',), (-40, 4, False, True), (-38, 0, True, False), (-32, -5, True, False), (-24, -4, True, False), (-26, 3, True, False), (-34, 4, True, False), (-40, 4, True, False), (-12, -12, False, True), ('dot',), (-14, -29, False, True), (-13, -32, True, False), (-22, -33, True, False), (-8, -40, True, False), (4, -34, True, False), (5, -30, True, False), (0, -29, True, False), (-8, -32, True, False), (-14, -29, True, False), (24, -36, False, True), ('dot',))
# TSPTIM entries, including repeated shrinking pictures. SCAL binary, linear.
SPLAT_STAGES=((2,2,0x40),(2,2,0),(2,1,0x40),(2,1,0),(2,0,0x40),
              (4,0,0),(3,1,0),(2,2,0),(1,2,0x40))
# ALVROM control entry points in fall-through order (largest first).
SPLAT_SCALES=((0,0),(0,0x40),(1,0),(1,0x40),(2,0),(2,0x40))

def bullet_palette(age):
    # TSPCOD selects ALTCOL for both updates of stage 0, then ROTCOL
    # on every display update of stages 1..7. At stage 8 SETSHR calls
    # INICOL: PDIWHI/PDIYEL/PDIRED are all restored to white.
    if age==19:return (WHITE,WHITE,WHITE)
    colors=(WHITE,YELLOW,RED)
    r=max(0,age-1)%3
    return colors[r:]+colors[:r]

FUSE_STAGES=((5,0,WHITE),(4,0x60,WHITE),(4,0x40,YELLOW),(4,0x20,YELLOW),
             (4,0,RED),(3,0x60,RED),(3,0x40,BLUE))

def scale(binary,linear):return (255-linear)/(256*(1<<binary))

@dataclass
class PlayerDeath:
    kind:str
    lane:int
    depth:int
    age:int=0
    @property
    def duration(self):
        # GENEX2 starts EXPLOS=0; PLAY runs PROEXP before DISPLAY.
        # CPTYPE: TEXINC=1, TEXPDN=$15, so only counts 1..$14 draw.
        return 20 if self.kind=='bullet' else (6 if self.kind=='capture' else 21)
    @property
    def show_claw(self):return self.kind=='capture'
    def segments(self,well):
        if self.age>=self.duration:return []
        x,y=beam(well.mid(self.lane,self.depth));result=[]
        def dot(px,py,c):result.append(Segment((px,py),(px,py),c,14))
        if self.kind=='capture':
            # SPARK1/2: capture retains the claw. SCAPIC normally scales with depth.
            from .geometry import perspective_scale
            from .tables import EYE_DEPTH
            b,l=perspective_scale(16+EYE_DEPTH[well.id],self.depth-well.eye_y)
            r=16*2*scale(b,l)
            for u,v in (((1,0),(-1,0),(0,1),(0,-1)) if self.age<3 else ((1,1),(1,-1),(-1,1),(-1,-1))):dot(x+u*r,y-v*r,YELLOW)
            return result
        if self.kind=='fuseball':
            b,l,c=FUSE_STAGES[min(6,self.age//3)];s=4*scale(b,l)
            for u,v in STAR_PATTERNS[0]+STAR_PATTERNS[1]:dot(x+u*s,y-v*s,c)
            return result
        if self.kind=='bullet':
            # CHPLKI starts at index $ff, SPFTIM=1. The first display
            # decrements the timer, selects index 0, and calls ALTCOL.
            t=self.age
            for n,b,l in SPLAT_STAGES:
                if t<n:break
                t-=n
            # SPLAT1..5 each JSRL SPLAT and fall through to the next
            # smaller scale; SPLAT6 falls straight into SPLAT itself.
            # SETSHR at index 8 restores the ordinary white palette.
            colors=bullet_palette(self.age)
            for ob,ol in SPLAT_SCALES[SPLAT_SCALES.index((b,l)):]:
                s=2*scale(ob,ol);prev=(x,y)
                for u,v,on,c in SPLAT:
                    q=(x+u*s,y-v*s)
                    if on:result.append(Segment(prev,q,colors[c],14))
                    prev=q
            return result
        if self.kind in ('pulsar','spike'):
            if self.age==0:
                s=2*scale(2,0x40);prev=(x,y)
                for u,v,on,c in SPLAT:
                    q=(x+u*s,y-v*s)
                    if on:result.append(Segment(prev,q,(WHITE,YELLOW,RED)[c],14))
                    prev=q
                return result
            shrap_age=self.age-1
        else:return result
        # SHRSCA subtracts $20 from the linear byte, reducing binary on wrap.
        b=4-shrap_age//4;l=0x7f-0x20*(shrap_age%4)
        moving=4*scale(b,l);fixed=4*scale(1,0)
        u0=v0=0;prev=(x,y)
        for cmd in SHRAP:
            if cmd==('dot',):dot(*prev,YELLOW);continue
            u,v,on,variable=cmd;s=moving if variable else fixed
            q=(prev[0]+(u-u0)*s,prev[1]-(v-v0)*s)
            if on:result.append(Segment(prev,q,YELLOW,14))
            prev=q;u0,v0=u,v
        return result
