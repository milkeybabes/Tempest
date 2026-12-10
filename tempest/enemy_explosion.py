"""Native ALWELG GENEXP/PROEXP and ALDIS2 DSPEXP, SCAPIC.
EXPL1–4 and FUSEX1–3 coordinates from the assembled ALVROM pictures.
No vector ROM or CPU needed at runtime.
"""
from dataclasses import dataclass
from .geometry import NEAR, Segment, beam, perspective_scale
from .tables import EYE_DEPTH

# Eight diameter strokes, in SPOK16 drawing order (screen Y down).
SPOKES=((7,-3,-7,3),(-6,6,6,-6),(3,-7,-3,7),(0,8,0,-8),
        (-3,-7,3,7),(6,6,-6,-6),(-7,-3,7,3),(8,0,-8,0))
# EXPL2 uses short vector encodings for some odd displacements. The
# assembled AVG gives these slightly asymmetric integer endpoints.
EXPL2=((14,-6,-14,4),(-12,10,12,-16),(6,-18,-6,8),(0,10,0,-22),
       (-6,-20,6,6),(12,4,-12,-22),(-14,-16,14,-6),(16,-12,-16,-12))
PICTURES=(SPOKES,EXPL2,tuple(tuple(4*v for v in s) for s in SPOKES),
          tuple(tuple(8*v for v in s) for s in SPOKES))
# FUSEX3/FUSEX2/FUSEX1 explicitly set SCAL 1,$20. Fixed-point line data.
FUSE_SCORE=(((-1027584, -685056, -570880, -685056), (-570880, -685056, -570880, -342528), (-570880, -342528, -1027584, -342528), (-1027584, -342528, -1027584, 0), (-1027584, 0, -570880, 0), (-342528, 0, 114176, 0), (114176, 0, 114176, -342528), (114176, -342528, -342528, -342528), (-342528, -342528, -342528, -685056), (-342528, -685056, 114176, -685056), (342528, 0, 342528, -685056), (342528, -685056, 799232, -685056), (799232, -685056, 799232, 0), (799232, 0, 342528, 0)), ((-1027584, 0, -570880, 0), (-570880, 0, -570880, -342528), (-570880, -342528, -1027584, -342528), (-1027584, -342528, -1027584, -685056), (-1027584, -685056, -570880, -685056), (-342528, 0, -342528, -685056), (-342528, -685056, 114176, -685056), (114176, -685056, 114176, 0), (114176, 0, -342528, 0), (342528, 0, 342528, -685056), (342528, -685056, 799232, -685056), (799232, -685056, 799232, 0), (799232, 0, 342528, 0)), ((-1027584, -685056, -570880, -685056), (-570880, -685056, -570880, 0), (-342528, 0, 114176, 0), (114176, 0, 114176, -342528), (114176, -342528, -342528, -342528), (-342528, -342528, -342528, -685056), (-342528, -685056, 114176, -685056), (342528, 0, 342528, -685056), (342528, -685056, 799232, -685056), (799232, -685056, 799232, 0), (799232, 0, 342528, 0)))

@dataclass
class Burst:
    lane:int
    depth:int
    age:int=0
    kind:int=0
    slot:int=-1
    @property
    def limit(self):return 0x20 if self.kind>=2 else 0x10
    def segments(self,well):
        if self.age>=self.limit or not self.depth:return []
        x,y=beam(well.mid(self.lane,self.depth))
        if self.kind>=2:
            return [Segment((x+a/65536,y+b/65536),(x+c/65536,y+d/65536),well.palette[0],12)
                    for a,b,c,d in FUSE_SCORE[self.kind-2]]
        pose=self.age//4
        binary,linear=(1,0) if self.depth<NEAR else perspective_scale(NEAR+EYE_DEPTH[well.id],self.depth-well.eye_y)
        scale=(255-linear)/(256*(1<<binary))
        # EXPL1 CB=7 (encoded 14); EXPL2–4 CB=$E (encoded 12).
        return [Segment((x+a*scale,y+b*scale),(x+c*scale,y+d*scale),well.palette[0],14 if pose==0 else 12)
                for a,b,c,d in PICTURES[pose]]
