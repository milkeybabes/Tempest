"""Native ALDIS2 geometry: world bytes -> signed projected coordinates -> beam lines."""
from dataclasses import dataclass
from .tables import *

NEAR, FAR = 0x10, 0xF0
# AVG SCAL binary=1, linear=0; verified against the reference AVG.
UNIT = 255 / 512
BLUE, RED, YELLOW, WHITE, GREEN, CYAN = 11,12,4,0,7,3

@dataclass(frozen=True)
class Segment:
    a: tuple[float,float]
    b: tuple[float,float]
    color: int = BLUE
    intensity: int = 12


def rgb(color, intensity=12):
    r = (0 if color & 2 else 243) + (0 if color & 1 else 12)
    g = 0 if color & 8 else 243
    b = 0 if color & 4 else 243
    return tuple(v*intensity//15 for v in (r,g,b))



# ALVROM ESHOT1–4: absolute picture coordinates (decimal here),
# four disconnected white strokes followed by four red dots.
ENEMY_SHOT_POSES = (
    (((-11,11),(-17,17),(-17,-11),(-11,-17),(17,-17),(11,-11),(11,17),(17,11)),
     ((6,6),(-6,6),(-6,-6),(6,-6))),
    (((-18,18),(-18,4),(-8,-14),(-8,-22),(18,-12),(18,-4),(8,14),(8,22)),
     ((-3,7),(-7,3),(3,-7),(7,3))),
    (((-17,3),(-23,-3),(-3,-23),(3,-17),(17,-3),(23,3),(3,23),(-3,23)),
     ((0,8),(-8,0),(0,-8),(8,0))),
    (((-22,-8),(-14,-8),(4,-18),(12,-18),(14,8),(22,8),(-4,18),(-12,18)),
     ((-7,3),(-3,-7),(7,3),(3,7))),
)


# ALVROM FUSE0–3: SCVEC absolute coordinates with CM=2.
FUSE_POSES = (((-8, 12, 12, 14), (2, 24, 12, 14), (-10, 28, 12, 14), (2, 36, 12, 14), (-2, 48, 12, 14), (16, 46, 4, 0), (20, 40, 4, 14), (24, 32, 4, 14), (12, 24, 4, 14), (16, 16, 4, 14), (0, 0, 4, 14), (20, 4, 7, 14), (16, -12, 7, 14), (28, -12, 7, 14), (16, -24, 7, 14), (24, -38, 7, 14), (32, -38, 7, 14), (-8, -52, 8, 0), (-8, -40, 8, 14), (-20, -40, 8, 14), (-14, -26, 8, 14), (-18, -12, 8, 14), (-6, -16, 8, 14), (0, 0, 8, 14), (-16, -4, 3, 14), (-20, 6, 3, 14), (-28, -2, 3, 14), (-32, 8, 3, 14), (-56, -8, 3, 14)), ((-2, 16, 12, 14), (-10, 16, 12, 14), (-10, 20, 12, 14), (-20, 18, 12, 14), (-14, 32, 12, 14), (-24, 32, 12, 14), (-28, 24, 12, 14), (40, 32, 4, 0), (28, 36, 4, 14), (18, 26, 4, 14), (20, 14, 4, 14), (12, 16, 4, 14), (0, 0, 4, 14), (2, -2, 7, 14), (18, 0, 7, 14), (22, -10, 7, 14), (32, -12, 7, 14), (28, -20, 7, 14), (40, -22, 7, 14), (-16, -44, 8, 0), (-16, -36, 8, 14), (-8, -24, 8, 14), (-16, -24, 8, 14), (-12, -12, 8, 14), (0, 0, 8, 14), (-16, 0, 3, 14), (-24, -8, 3, 14), (-32, -4, 3, 14), (-48, -12, 3, 14)), ((0, 14, 12, 14), (6, 18, 12, 14), (2, 26, 12, 14), (12, 32, 12, 14), (8, 40, 12, 14), (16, 56, 12, 14), (48, 28, 4, 0), (36, 28, 4, 14), (32, 12, 4, 14), (20, 4, 4, 14), (16, 12, 4, 14), (0, 0, 4, 14), (8, -8, 7, 14), (16, -8, 7, 14), (18, -16, 7, 14), (32, -18, 7, 14), (34, -32, 7, 14), (48, -32, 7, 14), (-24, -48, 8, 0), (-16, -40, 8, 14), (-24, -24, 8, 14), (-10, -20, 8, 14), (0, 0, 8, 14), (-8, 4, 3, 14), (-16, 0, 3, 14), (-20, 4, 3, 14), (-36, 0, 3, 14), (-44, -12, 3, 14)), ((-8, 8, 12, 14), (-6, 20, 12, 14), (-12, 28, 12, 14), (-24, 28, 12, 14), (-24, 36, 12, 14), (32, 32, 4, 0), (20, 28, 4, 14), (26, 22, 4, 14), (16, 16, 4, 14), (20, 8, 4, 14), (0, 0, 4, 14), (16, -6, 7, 14), (18, -14, 7, 14), (28, -8, 7, 14), (36, -8, 7, 14), (40, -28, 7, 14), (0, -48, 8, 0), (-8, -40, 8, 14), (0, -32, 8, 14), (-8, -24, 8, 14), (4, -16, 8, 14), (0, 0, 8, 14), (-18, -8, 3, 14), (-20, -2, 3, 14), (-28, -2, 3, 14), (-30, -14, 3, 14), (-42, -18, 3, 14)))


def perspective_scale(unit_depth, depth_delta):
    """ALDIS2 CASCAL: integer divide, normalization, AVG binary/linear scale.

    The 25-step Math Box division returns the low 16 bits of a 16.16
    fractional quotient. Native arithmetic replaces the coprocessor operation.
    """
    q = ((unit_depth << 16) // max(1, depth_delta)) & 0xffff
    hi, lo = ((q >> 8) - 1) & 255, q & 255
    if hi == 0: hi = 1
    for binary in range(1, 17):
        carry = hi >> 7
        hi, lo = ((hi << 1) | (lo >> 7)) & 255, (lo << 1) & 255
        if carry:
            return binary & 7, ((hi >> 1) ^ 127) + 1
    raise AssertionError('scale normalization did not terminate')


def project(x,z,depth,eye_y,eye_z,center_z,eye_x=128,center_x=0):
    """WORSCR: unsigned magnitude divide then signed displacement and saturation.
    Normal positive depth range; the Math Box's 16 iterations return floor(128*delta/d).
    """
    d=max(1, depth-eye_y)
    def axis(value,eye,offset):
        delta=value-eye
        q=(abs(delta)*128)//d
        return max(-32768,min(32767,offset + (-q if delta<0 else q)))
    return axis(x,eye_x,center_x),axis(z,eye_z,center_z)


def beam(point):
    # Upright original OUT0 has Y flip set; match reference screen orientation.
    return (point[0]*UNIT,-point[1]*UNIT)


class Well:
    def __init__(self, level=1, shape_level=None):
        self.level=level
        self.id=WELL_SEQUENCE[((level if shape_level is None else shape_level)-1)%16]
        i=self.id
        self.name=WELL_NAMES[i]
        self.open=OPEN_WELLS[i]
        self.vertices=tuple(zip(WELL_X[i],WELL_Z[i]))
        self.eye_y=-EYE_DEPTH[i]; self.eye_z=EYE_Z[i]; self.center_z=CENTER_Z[i]
        cycle=min((level-1)//16,5)
        self.color=(BLUE,RED,YELLOW,CYAN,15,GREEN)[cycle]
        self.claw_color=(YELLOW,GREEN,BLUE,BLUE,YELLOW,RED)[cycle]
        # ALDIS2 COLTAB slots 0–7, high nibble of slot 4 is NYMCOL.
        self.palette=((0,4,8,12,3,7,11,11),(0,7,11,8,4,3,12,12),(0,11,3,7,8,12,4,4),(0,11,8,7,4,12,3,3),(0,4,8,12,3,7,15,11),(0,12,8,4,3,11,7,7))[cycle]
        self.nymph_color=RED
        self.flipper_color=self.palette[3] if level>=33 else RED
        self.tanker_color=self.palette[2] if level>=33 else RED&BLUE
        self.pulsar_color=self.palette[4]
        self.spiker_color=self.palette[5] if level>=33 else GREEN
    @property
    def lanes(self): return 15 if self.open else 16
    def project(self,x,z,depth): return project(x,z,depth,self.eye_y,self.eye_z,self.center_z)
    def points(self,depth): return tuple(self.project(x,z,depth) for x,z in self.vertices)
    def edge(self,lane,depth):
        a=self.vertices[lane]; b=self.vertices[(lane+1)%16]
        return self.project(*a,depth),self.project(*b,depth)
    def mid(self,lane,depth):
        a=self.vertices[lane]; b=self.vertices[(lane+1)%16]
        return self.project((a[0]+b[0]+1)//2,(a[1]+b[1]+1)//2,depth)
    def segments(self):
        front,back=self.points(NEAR),self.points(FAR)
        result=[Segment(beam(a),beam(b),self.color) for a,b in zip(front,back)]
        for ring in (front,back):
            result.extend(Segment(beam(ring[i]),beam(ring[(i+1)%16]),self.color) for i in range(self.lanes))
        return result
    def travel_segments(self):
        """BLDWEL / CALOUT / CHKDEP: near plane follows the moving eye;
        suppress the rim when any vertex lies outside the original ±1024 range.
        Clamp off-screen near endpoints, suppress the well when the far rim is off.
        """
        near=NEAR
        if self.eye_y>=0 and near-self.eye_y<12:
            near=min(FAR,self.eye_y+15)
        front,back=self.points(near),self.points(FAR)
        def visible(points):return all(-1024<=v<1024 for p in points for v in p)
        if not visible(back):return []
        def limit(p):return tuple(max(-1023,min(1023,v)) for v in p)
        lines=[Segment(beam(limit(a)),beam(b),self.color) for a,b in zip(front,back)]
        for ring in (front,back):
            if visible(ring):
                lines.extend(Segment(beam(ring[i]),beam(ring[(i+1)%16]),self.color) for i in range(self.lanes))
        return lines
    def claw(self,position,depth=NEAR):
        """DSPCUR / ONELIN: eight original relative vector lists, in lane basis."""
        lane=position>>4; pose=(position>>1)&7
        a,b=self.edge(lane,depth)
        dx=max(-255,min(255,b[0]-a[0])); dz=max(-255,min(255,b[1]-a[1]))
        # Relative vectors use binary scale 4, three shifts below base scale 1.
        x,z=a; result=[]
        for u,v,brightness in CLAW_POSES[pose]:
            q=(x+(u*dx-v*dz)/8,z+(u*dz+v*dx)/8)
            if brightness: result.append(Segment(beam((x,z)),beam(q),self.claw_color,12 if brightness==1 else brightness>>4))
            x,z=q
        return result
    def flipper(self,a,b):
        """ALDIS2 INVA1S, original eight red relative vectors."""
        dx=max(-255,min(255,b[0]-a[0])); dz=max(-255,min(255,b[1]-a[1]))
        x,z=a;result=[]
        for u,v in ((4,1),(4,-1),(-2,1),(1,1),(-3,-1),(-3,1),(1,-1),(-2,-1)):
            q=(x+(u*dx-v*dz)/8,z+(u*dz+v*dx)/8)
            result.append(Segment(beam((x,z)),beam(q),self.flipper_color,12));x,z=q
        return result
    def pulsar(self,a,b,phase):
        """ALDIS2 PULS0S–PULS4S: five original lane-relative pictures."""
        poses=(((1,0,0),(6,0,1)),((1,0,0),(2,-1,1),(2,2,1),(2,-1,1)),
               ((1,0,0),(1,-1,1),(1,2,1),(1,-2,1),(1,2,1),(1,-2,1),(1,1,1)),
               ((1,0,0),(1,-2,1),(1,4,1),(1,-4,1),(1,4,1),(1,-4,1),(1,2,1)),
               ((2,-3,1),(1,6,1),(1,-6,1),(1,6,1),(1,-6,1),(2,3,1)))
        index=((phase+64)&255)>>4
        if index>=5:index=0
        dx=max(-255,min(255,b[0]-a[0]));dz=max(-255,min(255,b[1]-a[1]))
        x,z=a;result=[]
        for u,v,visible in poses[index]:
            q=(x+(u*dx-v*dz)/8,z+(u*dz+v*dx)/8)
            if visible:result.append(Segment(beam((x,z)),beam(q),WHITE if phase>=0 else self.pulsar_color,12))
            x,z=q
        return result
    def tanker(self,lane,depth,contents="flipper"):
        """ALVROM TANKR / GENTNK: absolute SCVEC coordinates, CM=2.
        SCAPIC projects the lane midpoint; CASCAL scales the screen-aligned picture.
        Continuous-equivalent scaling pending AVG rounding parity.
        """
        cx,cz=self.mid(lane,depth)
        scale=2*(NEAR-self.eye_y)/max(1,depth-self.eye_y)
        points=((32,0),(0,32),(0,12),(32,0),(12,0),(0,12),(-12,0),(0,32),(-32,0),(-12,0),(0,-12),(-32,0),(0,-32),(0,-12),(12,0),(0,-32),(32,0),(12,0))
        points=[beam((cx+x*scale,cz+z*scale)) for x,z in points]
        result=[Segment(a,b,self.tanker_color,12) for a,b in zip(points,points[1:])]
        # TANKP / TANKF prepend an interior pictogram, then jump into GENTNK.
        if contents=='pulsar':
            p=[beam((cx+x*scale,cz+z*scale)) for x,z in ((-5,-2),(-3,6),(0,-6),(3,6),(5,-2))]
            result=[Segment(a,b,self.palette[4],12) for a,b in zip(p,p[1:])]+result
        elif contents=='fuseball':
            for x,z,slot in ((-12,0,6),(0,12,3),(0,-12,5),(12,0,1)):
                result.insert(0,Segment(beam((cx,cz)),beam((cx+x*scale,cz+z*scale)),self.palette[slot],12))
        return result
    def spiker(self,lane,depth,tick):
        """ALVROM SPIRA1–4 / ALDIS2 TRAPIC, four rotating original poses."""
        cx,cz=self.mid(lane,depth)
        scale=2*(NEAR-self.eye_y)/max(1,depth-self.eye_y)
        points=[beam((cx+x*scale,cz+z*scale)) for x,z in ((0,0),)+SPIKER_POSES[tick&3]]
        return [Segment(a,b,self.spiker_color,12) for a,b in zip(points,points[1:])]
    def fuseball(self,vertex,depth,goal,progress,tick):
        """FUSPIC / DELTA8: interpolate a crossing in world coordinates."""
        x,z=self.vertices[vertex]
        if goal is not None:
            a,b=self.vertices[goal]
            x+=(a-x)*progress//8;z+=(b-z)*progress//8
        cx,cz=beam(self.project(x,z,depth))
        binary,linear=perspective_scale(NEAR+EYE_DEPTH[self.id],depth-self.eye_y)
        scale=(255-linear)/(256*(1<<binary))
        result=[];prev=(cx,cz)
        for x,z,color,intensity in FUSE_POSES[tick&3]:
            point=(cx+x*scale,cz-z*scale)
            if intensity:result.append(Segment(prev,point,self.palette[{12:3,4:1,7:5,8:2,3:4}[color]] if self.level>=33 else color,intensity))
            prev=point
        return result
    def enemy_shot(self,lane,depth,frame):
        """DSPCHG / SCAPIC / ESHOT1–4. A new pose each original game update."""
        depth=max(NEAR,depth)
        x,z=beam(self.mid(lane,depth))
        binary,linear=perspective_scale(NEAR+EYE_DEPTH[self.id],depth-self.eye_y)
        scale=(255-linear)/(256*(1<<binary))
        strokes,dots=ENEMY_SHOT_POSES[frame&3]
        def point(p): return (x+p[0]*scale,z-p[1]*scale)
        result=[Segment(point(a),point(b),WHITE,12) for a,b in zip(strokes[::2],strokes[1::2])]
        result.extend(Segment(point(p),point(p),self.palette[3] if self.level>=33 else RED,12) for p in dots)
        return result
    def shot(self,lane,depth,active_count):
        # DIARA2-inspired dot diamond. Depth scale is native; dot layout is provisional.
        x,z=beam(self.mid(lane,depth)); scale=(NEAR-self.eye_y)/(depth-self.eye_y)
        result=[]
        for radius,color in ((2.0,RED if active_count>=8 else BLUE if active_count>=6 else YELLOW),(4.0,YELLOW)):
            r=radius*scale
            for dx,dz in ((r,0),(r*.707,r*.707),(0,r),(-r*.707,r*.707),(-r,0),(-r*.707,-r*.707),(0,-r),(r*.707,-r*.707)):
                p=(x+dx,z+dz); result.append(Segment(p,p,color,12))
        return result
