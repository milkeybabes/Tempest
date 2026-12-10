"""Native INSTAR / PRSTAR / DSTARF and NEWAV2 camera arithmetic.
No CPU, register or display-list state. Star sizes use continuous-equivalent
CASCAL ratios, not the AVG's exact binary/linear rounding.
"""
from .geometry import BLUE,Segment,beam,project,UNIT
from .tables import STAR_PATTERNS

class Starfield:
    def __init__(self):
        self.planes=[0]*8
        self.growing=False
    def start(self):
        self.planes=[0]*7+[0xf0]
        self.growing=True
    def update(self):
        # PRSTAR iterates backwards and reads the already-updated previous plane.
        for i in range(7,-1,-1):
            d=self.planes[i]
            if d:
                d-=7
                if d<0x10:d=0xf0 if self.growing else 0
            elif self.growing and 0<self.planes[(i+1)%8]<0xd5:
                d=0xf0
            self.planes[i]=d
    def segments(self,well):
        result=[]
        for i in range(7,-1,-1):
            d=self.planes[i]
            if not d:continue
            x,y=beam(project(128,128,d,-24,well.eye_z,well.center_z))
            scale=4*UNIT*40/(d+24)
            # SCAPI2 selects brightness by binary scale; approximate its 10–12 range.
            for u,v in STAR_PATTERNS[i&3]:
                p=(x+u*scale,y-v*scale)
                result.append(Segment(p,p,BLUE,10))
        return result


def center_step(old,new):
    """INIWLS: signed byte of delta / 16; NEWAV2 divides it by 4 in 8.8."""
    delta=((new-old)&0xffff)>>4
    signed=((delta+128)&255)-128
    return signed*64
