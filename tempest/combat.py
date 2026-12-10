"""Native ALWELG combat for levels 1–99: ININYM, MOVNYM, NOJUMP, TOPPER, FIREIC, COLLIS.
Native object state; the RNG, death/restart and some graphics are provisional.
"""
from dataclasses import dataclass
from random import Random
from .geometry import NEAR,FAR,RED,WHITE,Segment,beam,Well,GREEN,YELLOW,CYAN
from .tables import LANE_ANGLES
from .dips import adjust_contour
from .contours import late_contour
from .enemy_explosion import Burst

# CONTOUR wave 1, medium difficulty: original signed 8.8 velocities.
NYMPH_COUNT=10
MAX_FLIPPERS=4
MAX_ENEMIES=7
FLIPPER_SPEED=-44*8
ENEMY_SHOT_SPEED=(-44-64)*8
FIRE_DELAY=80
MAX_ENEMY_SHOTS=2
FLIPPER_HIT_RANGE=7  # TIMES8: ((~signed high byte) + PCVELO+1+1+2)//2
SHOT_HIT_RANGE=8
JUMP_X=(44,40,31,16,0,-16,-31,-40,-44,-40,-31,-16,0,16,31,40)
JUMP_Z=(0,16,31,40,44,40,31,16,0,-16,-31,-40,-44,-40,-31,-16)

@dataclass
class Nymph:
    lane:int
    count:int
    slot:int

@dataclass
class Flipper:
    lane:int
    fp:int=FAR*256
    slot:int=0
    fire_timer:int=0
    direction:int=0
    wait:int=4
    angle:int|None=None
    pivot:int=0
    goal:int=0
    climb_steps:int=0
    speed:int=FLIPPER_SPEED
    well_id:int=0
    mid_flip:bool=False
    spiral:bool=False
    alternating:bool=False
    jumps:int=0
    jump_run:int=2
    open_well:bool=False
    cam:str=""
    rim_steps:int=2
    @property
    def depth(self): return self.fp>>8
    @property
    def at_rim(self): return self.fp==NEAR*256
    def occupied(self):
        return (self.lane,) if self.angle is None else (self.lane,self.goal)
    def begin_jump(self):
        # OKTOJM: reverse direction at either edge of planar wells.
        if self.open_well:
            if self.lane==0 and self.direction<0:self.direction=1
            elif self.lane==14 and self.direction>0:self.direction=-1
        self.goal=(self.lane+self.direction)&15
        self.pivot=(self.lane+1)&15 if self.direction==1 else self.lane
        self.angle=(LANE_ANGLES[self.well_id][self.lane]+(8 if self.direction==1 else 0))&15
    def advance_jump(self,steps):
        target=(LANE_ANGLES[self.well_id][self.goal]+(0 if self.direction==1 else 8))&15
        for _ in range(steps):
            self.angle=(self.angle-self.direction)&15
            if self.angle==target:
                self.lane=self.goal;self.angle=None;self.wait=4;self.climb_steps=0
                if self.alternating and not self.at_rim:
                    self.jumps+=1
                    if self.jumps>=self.jump_run:
                        self.direction=-self.direction;self.jumps=0;self.jump_run=5-self.jump_run
                break
    def enter_rim(self,player_lane,others):
        chasers=[e for e in others if e is not self and isinstance(e,Flipper) and e.at_rim]
        d=(player_lane-self.lane)&15
        shortest=(1 if player_lane>=self.lane else -1) if self.open_well else (1 if d<=8 else -1)
        self.direction=-chasers[0].direction if len(chasers)==1 else shortest
        self.wait=4
    def move_special(self,player_lane,others,spikes):
        # COWJM2: move straight while standing on a spike; otherwise move/flip.
        # AVOIDR: flip away from cursor, then climb for four updates.
        # Native update boundaries approximate the original CAM EXIT positions.
        if self.angle is not None:
            self.advance_jump(1)
            if self.cam=='avoid' or self.angle is None or self.climb_steps==1:
                self.fp=max((NEAR+1)*256 if self.angle is not None else NEAR*256,self.fp+self.speed)
            if self.angle is None:self.climb_steps=4 if self.cam=='avoid' else 0
            elif self.cam=='cow':self.climb_steps=0
        elif self.cam=='avoid':
            if self.climb_steps:
                self.fp=max(NEAR*256,self.fp+self.speed);self.climb_steps-=1
            else:
                d=(player_lane-self.lane)&15
                self.direction= - (1 if player_lane>=self.lane else -1) if self.open_well else (-1 if d<=8 else 1)
                self.begin_jump()
        else:
            self.fp=max(NEAR*256,self.fp+self.speed)
            if self.fp>NEAR*256 and (not spikes or not spikes[self.lane] or spikes[self.lane]>=self.depth):
                self.begin_jump();self.climb_steps=1
        if self.at_rim:self.enter_rim(player_lane,others)
        return False
    def move(self,player_lane,others,spikes=None):
        if not self.at_rim:
            if self.cam:return self.move_special(player_lane,others,spikes)
            if self.angle is not None:
                self.advance_jump(1)
                if self.spiral:
                    # SPIRAL executes VJUMPM and VSMOVE on the same update.
                    self.fp=max((NEAR+1)*256 if self.angle is not None else NEAR*256,self.fp+self.speed)
                    if self.at_rim:self.enter_rim(player_lane,others)
                return False
            if self.spiral and self.climb_steps>=1:
                self.begin_jump();return False
            if self.mid_flip and self.climb_steps>=8:
                self.begin_jump();return False
            self.fp=max(NEAR*256,self.fp+self.speed);self.climb_steps+=1
            if self.at_rim:
                self.enter_rim(player_lane,others)
            return False
        if self.angle is None:
            if self.lane==player_lane: return True
            self.wait-=1
            if self.wait>0: return False
            self.begin_jump();return False
        self.advance_jump(self.rim_steps)
        return False

@dataclass
class Pulsar(Flipper):
    """PULSCH / JPULMO: climb, pulse, chase and return while nymphs remain."""
    descending:bool=False
    chase_left:int=40
    rim_chaser:bool=False

    def potent(self,wave):
        return self.angle is None and self.depth<wave.pulse_range and wave.pulse_on

    def move_pulse(self,wave,player_lane):
        if self.rim_chaser:
            return super().move(player_lane,wave.enemies,wave.spikes)
        if self.angle is not None:
            self.advance_jump(1)
            if self.angle is None:self.chase_left=wave.pulse_chase_delay
            return False
        if self.descending:
            self.fp=min(FAR*256,self.fp+352)
            if self.depth>=wave.pulse_range or not wave.nymphs:self.descending=False
        else:
            # JPULMO uses normal invader speed outside the power zone.
            self.fp=max(NEAR*256,self.fp+(wave.speed if self.depth>=wave.pulse_range else -352))
            if self.at_rim:
                if wave.nymphs:self.descending=True
                else:
                    self.rim_chaser=True;self.enter_rim(player_lane,wave.enemies)
        self.chase_left=max(0,self.chase_left-1)
        hit=self.potent(wave) and self.lane==player_lane
        if not self.rim_chaser and not self.chase_left and not wave.pulse_imminent:
            d=(player_lane-self.lane)&15
            self.direction=(1 if player_lane>=self.lane else -1) if self.open_well else (1 if d<=8 else -1)
            self.begin_jump()
        return hit


@dataclass
class Tanker:
    lane:int
    fp:int=FAR*256
    slot:int=0
    fire_timer:int=0
    speed:int=-432
    angle:None=None
    contents:str="flipper"
    @property
    def depth(self):return self.fp>>8
    @property
    def at_rim(self):return False
    def occupied(self):return (self.lane,)
    def move(self,player_lane,others):
        # NOJUMP CAM / JSMOVE: carrier splits below $20, before the rim.
        self.fp+=self.speed
        return False

@dataclass
class Spiker:
    """ALWELG TRALUP/JSTRAI: climb, lay line, reverse, find shortest line."""
    lane:int
    fp:int=FAR*256
    slot:int=0
    fire_timer:int=0
    speed:int=-472
    descending:bool=False
    angle:None=None
    @property
    def depth(self):return self.fp>>8
    @property
    def at_rim(self):return False
    def occupied(self):return (self.lane,)
    def move(self,wave):
        self.fp+= -self.speed if self.descending else self.speed
        depth=self.depth
        tip=wave.spikes[self.lane]
        if not tip:
            tip=FAR+1;wave.spikes[self.lane]=tip
        if depth<tip:wave.spikes[self.lane]=depth
        if not self.descending and depth<0x20:
            self.fp=0x20*256+(self.fp&255);self.descending=True
        elif self.descending and depth>=0xf2:
            self.fp=FAR*256+(self.fp&255)
            start=wave.rng.randrange(16)
            lanes=[(start-i)&15 for i in range(16) if ((start-i)&15)<wave.lanes]
            self.lane=max(reversed(lanes),key=lambda i:wave.spikes[i] or 255)
            if not wave.nymphs:
                wave.enemies[wave.enemies.index(self)]=Tanker(self.lane,self.fp,self.slot,self.fire_timer,wave.speed)
            else:
                self.descending=False

@dataclass
class Fuseball:
    """JFUSEUP / FUSELR: spoke motion, eight-step lateral crossing, no firing."""
    lane:int  # vertex index, not lane midpoint
    fp:int=FAR*256
    slot:int=0
    speed:int=-1344
    descending:bool=False
    goal:int|None=None
    progress:int=0
    delay:int=0
    @property
    def depth(self):return self.fp>>8
    @property
    def at_rim(self):return self.depth==NEAR
    @property
    def angle(self):return self.progress if self.goal is not None else None
    def occupied(self):
        # COLLIS uses the base spoke (lane between the two vertices).
        return () if self.goal is None else ((self.lane if (self.goal-self.lane)&15==1 else self.goal),)
    def begin_cross(self,wave,player_lane,chase=False):
        if chase:
            d=player_lane-self.lane
            direction=(1 if d>=0 else -1) if wave.lanes==15 else (1 if (d&15)<=8 else -1)
        else:direction=wave.rng.choice((-1,1))
        if wave.lanes==15 and (self.lane+direction not in range(16)):direction=-direction
        self.goal=(self.lane+direction)&15;self.progress=1;self.delay=4
    def move(self,wave,player_lane):
        if self.goal is not None:
            self.delay-=1
            if self.delay<=0:
                self.progress+=1;self.delay=4
                if self.progress==8:
                    self.lane=self.goal;self.goal=None;self.progress=0
                    self.descending=not self.descending
                    if not wave.nymphs:
                        self.descending=False
                        if self.at_rim:self.begin_cross(wave,player_lane,True)
        else:
            if self.descending:
                self.fp=min(FAR*256,self.fp-self.speed)
                if self.depth>=0x80:self.begin_cross(wave,player_lane,wave.fuse_chase)
                elif self.depth&0x20 and wave.rng.randrange(256)>=wave.fuse_frequency:self.begin_cross(wave,player_lane,wave.fuse_chase and bool(self.slot&1))
            else:
                self.fp=max(NEAR*256,self.fp+self.speed)
                if self.at_rim or (wave.nymphs and wave.level<=17 and self.depth<0x20):self.begin_cross(wave,player_lane,(not wave.nymphs and self.at_rim) or bool(wave.fuse_flags&0x80))
                elif wave.nymphs and self.depth&0x20 and wave.rng.randrange(256)>=wave.fuse_frequency:self.begin_cross(wave,player_lane,wave.fuse_chase and bool(self.slot&1))
        # Original JFUSKI checks base spoke, including during crossing.
        base=self.occupied()[0] if self.goal is not None else self.lane
        return self.at_rim and base==player_lane

@dataclass
class EnemyShot:
    lane:int
    fp:int
    @property
    def depth(self):return self.fp>>8

class FirstWave:
    def __init__(self,seed=0,level=1,remaining=None,score=0,zap_uses=0,shape_level=None,contour_level=None,difficulty="medium1"):
        if not 1<=level<=99:raise ValueError('Level must be 1–99')
        self.rng=Random(seed)
        self.level=level;self.shape_level=shape_level if shape_level is not None else (self.rng.randrange(1,17) if level==99 else level);self.contour_level=contour_level if contour_level is not None else (self.rng.randrange(65,97) if level==99 else level);well=Well(level,self.shape_level);self.well_id=well.id;self.lanes=well.lanes
        self.spike_sparks=set()
        shape=(self.contour_level-1)%16
        self.spikes=[(0,0,0,0xe0,0xd8,0xd4,0xd0,0xc8,0xc0,0xb8,0xb0,0xa8,0xa0,0xa0,0xa0,0xa8)[shape] if i<self.lanes else 0 for i in range(16)]
        self.fuse_frequency=220 if level<=16 else 192
        self.fuse_chase=level>=17 and level%2==0
        self.pulse_phase=-1;self.pulse_step=4
        self.pulse_chase_delay=40 if level==17 or (level>=19 and level%2==0) else 20
        self.max_pulsars=(5,3,2,2,2,2,2,2,2,2,2,2,2,3,4,2)[level-17] if 17<=level<=32 else 0
        self.max_shots=(2,2,2,3,4,3,3,4,4,3,3,3,3,3,3,3)[level-1] if level<=16 else 3
        # ALWELG CONTOUR: TNYMMX, TINVIN, TCHARFR, TCHARIN.
        self.speed=((-44-5*(level-1)) if level<=8 else (-81,-84,-84,-84,-88,-92,-96,-96)[level-9] if level<=16 else -81-3*(level-17) if level<=25 else -99-3*(level-26))*8
        self.spiker_speed=self.speed-(48*8 if level>=21 else 0)
        self.shot_speed=self.speed-64*8
        self.fire_delay=80-3*(level-1) if level<=20 else 20
        self.hit_range=(~(self.speed>>8)+13)//2
        self.pulse_range=0xa0;self.pulsars_fire=False;self.rim_steps=2;self.fuse_flags=0x40 if self.fuse_chase else 0
        self.contour=None
        if level>=33:
            c=self.contour=late_contour(self.contour_level)
            self.speed=c.speed;self.shot_speed=c.shot_speed;self.spiker_speed=c.spiker_speed;self.hit_range=c.hit_range;self.fire_delay=c.fire_delay;self.max_shots=c.max_shots
            self.pulse_range=c.pulse_range;self.pulse_step=c.pulse_step;self.pulse_chase_delay=c.pulse_chase;self.max_pulsars=c.maxima[1];self.pulsars_fire=c.pulsars_fire;self.rim_steps=c.rim_steps;self.fuse_frequency=c.fuse_frequency;self.fuse_flags=c.fuse_flags;self.fuse_chase=bool(c.fuse_flags&0x40)
        self.zap_uses=zap_uses;self.zap_timer=0
        self.nymphs=[]
        count=(10,12,15,17,20,22,20,24,27,29,27,24,26,28,30,27)[level-1] if level<=16 else 20+level-17 if level<=26 else 27
        if self.contour:count=self.contour.nymphs
        self.difficulty=difficulty
        self.speed,self.max_shots,count,self.rim_steps,self.pulsars_fire=adjust_contour(self.speed,self.max_shots,count,self.rim_steps,self.pulsars_fire,level,difficulty)
        self.hit_range=(~(self.speed>>8)+13)//2
        for i in reversed(range(count if remaining is None else remaining)):
            lane=self.rng.randrange(self.lanes)
            self.nymphs.append(Nymph(lane,((i*16|lane)&255) or 15,i))
        self.enemies=[]; self.shots=[]; self.bursts=[]; self.sound_events=[]
        self.tick=0;self.score=score;self.status='playing';self.death_kind=None
    @property
    def pulse_on(self):return self.pulse_phase>=0
    @property
    def pulse_imminent(self):return self.pulse_on or self.pulse_phase+4*self.pulse_step>=0
    def spoke_flags(self):
        """ALDIS2 DSPWEL: only Pulsars contribute to SPOKST.

        Bit 7 hides the outer rung at the base leg; bit 0 marks a Pulsar
        spoke; bit 1 marks a potent, non-flipping Pulsar during its pulse.
        A flipping Pulsar marks only its pivot leg.
        """
        flags=[0]*16
        for e in self.enemies:
            if not isinstance(e,Pulsar) or not e.depth:continue
            mask=1|(2 if e.potent(self) else 0)
            if e.angle is None:
                flags[(e.lane+1)&15]|=mask
                flags[e.lane]|=mask|0x80
            else:flags[e.pivot]|=mask|0x80
        return flags
    def advance_pulse(self):
        self.pulse_phase+=self.pulse_step
        if self.pulse_phase>=15 or self.pulse_phase < -63:self.pulse_step=-self.pulse_step
    def make_flipper(self,lane,slot,fp=FAR*256,direction=None,straight=False):
        if direction is None:direction=self.rng.choice((-1,1)) if self.level>1 else 0
        pattern=(self.contour_level-1)%16+1
        return Flipper(lane,fp=fp,slot=slot,speed=self.speed,well_id=self.well_id,
                       rim_steps=self.rim_steps,mid_flip=pattern in (2,6) and not straight,spiral=pattern in (3,4,7,8,11,12,16) and not straight,
                       alternating=pattern in (4,7,11,16) and not straight,direction=direction,open_well=self.lanes==15,
                       cam= (('cow' if pattern in (5,9,13) else 'avoid' if pattern in (10,15) else '') if not straight else ''))
    def next_slot(self):
        return max(set(range(MAX_ENEMIES))-{e.slot for e in self.enemies},default=-1)
    def spawn(self,lane):
        # NYMCHA: satisfy type minima first; Tankers reserve two Flipper slots.
        slot=self.next_slot()
        if slot<0:return False
        if self.lanes==15 and lane==15:lane=self.rng.randrange(0,15,2)
        if self.contour:return self.spawn_late(lane,slot)
        if self.level>=17:return self.spawn_red(lane,slot)
        if self.level>=5:return self.spawn_blue(lane,slot)
        f=sum(isinstance(e,Flipper) for e in self.enemies)
        t=sum(isinstance(e,Tanker) for e in self.enemies)
        if self.level==4:
            sp=sum(isinstance(e,Spiker) for e in self.enemies)
            if sp<2 and (sp==0 or f>=1):
                self.enemies.append(Spiker(lane,slot=slot,speed=self.spiker_speed));return True
        if self.level==3 and t==0 and f<MAX_FLIPPERS:
            self.enemies.append(Tanker(lane,slot=slot,speed=self.speed));return True
        if f+2*t<MAX_FLIPPERS:
            self.enemies.append(self.make_flipper(lane,slot));return True
        return False
    def spawn_blue(self,lane,slot):
        # NYMCHA, WFLIMI=0: Flippers enter via Tanker splits, not direct nymph launch.
        f=sum(isinstance(e,Flipper) for e in self.enemies)
        t=sum(isinstance(e,Tanker) for e in self.enemies)
        sp=sum(isinstance(e,Spiker) for e in self.enemies)
        if self.level>=11 and not any(isinstance(e,Fuseball) for e in self.enemies):
            self.enemies.append(Fuseball(lane,slot=slot,speed=self.speed*2));return True
        can_sp=sp<(3 if self.level==5 or self.level>=11 else 4)
        can_t=t<(1 if self.level==5 else 2) and f+2*t<5
        # Original type minima checked high to low (Spiker, Tanker, Flipper).
        if can_sp and sp<2:kind=Spiker
        elif can_t and t<1:kind=Tanker
        elif can_sp and can_t:kind=Tanker if self.spikes[lane] and self.spikes[lane]<0xcc else Spiker
        elif can_sp:kind=Spiker
        elif can_t:kind=Tanker
        else:return False
        self.enemies.append(kind(lane,slot=slot,speed=self.spiker_speed if kind is Spiker else self.speed));return True
    def spawn_red(self,lane,slot):
        # CONTOUR maxima and minima. Native prioritization approximates NYMCHA.
        p=sum(isinstance(e,Pulsar) for e in self.enemies)
        f=sum(type(e) is Flipper for e in self.enemies)
        t=sum(isinstance(e,Tanker) for e in self.enemies)
        sp=sum(isinstance(e,Spiker) for e in self.enemies)
        fu=sum(isinstance(e,Fuseball) for e in self.enemies)
        spmax=0 if self.level<=19 else 2 if self.level<=25 else (1,2,2,2,1,1,2)[self.level-26]
        fumax=int(22<=self.level<=25 or self.level>=27)
        fmax=3 if self.level<=19 else 4 if self.level<=25 else 5
        can_t=t<1 and f+2*t<fmax
        if fu<fumax:kind=Fuseball
        elif sp<min(1,spmax):kind=Spiker
        elif t<1 and can_t:kind=Tanker
        elif p<self.max_pulsars:kind=Pulsar
        elif sp<spmax:kind=Spiker
        elif can_t:kind=Tanker
        else:return False
        if kind is Pulsar:
            e=self.make_pulsar(lane,slot)
        else:e=kind(lane,slot=slot,speed=self.speed*2 if kind is Fuseball else self.spiker_speed if kind is Spiker else self.speed)
        self.enemies.append(e);return True
    def make_pulsar(self,lane,slot,fp=FAR*256,direction=0):
        return Pulsar(lane,fp=fp,slot=slot,speed=-352,well_id=self.well_id,open_well=self.lanes==15,chase_left=self.pulse_chase_delay,direction=direction,rim_steps=self.rim_steps)
    def spawn_late(self,lane,slot):
        # NYMCHA: type minima, reserved carrier contents, smart spawn, random fallback.
        c=self.contour;classes=(Flipper,Pulsar,Tanker,Spiker,Fuseball)
        counts=[sum(type(e) is cls for e in self.enemies) for cls in classes]
        openings=[max(0,m-n) for m,n in zip(c.maxima,counts)]
        mapping={'flipper':0,'pulsar':1,'fuseball':4}
        for e in self.enemies:
            if isinstance(e,Tanker):openings[mapping[e.contents]]=max(0,openings[mapping[e.contents]]-2)
        openings=[min(v,MAX_ENEMIES-len(self.enemies)) for v in openings]
        def launch(kind):
            if not openings[kind]:return False
            if kind==2:
                start=self.rng.randrange(4)
                for i in range(1,5):
                    contents=c.carriers[(start-i)&3]
                    if openings[mapping[contents]]:
                        self.enemies.append(Tanker(lane,slot=slot,speed=self.speed,contents=contents));return True
                return False
            if kind==0:e=self.make_flipper(lane,slot)
            elif kind==1:e=self.make_pulsar(lane,slot)
            elif kind==3:e=Spiker(lane,slot=slot,speed=self.spiker_speed)
            else:e=Fuseball(lane,slot=slot,speed=self.speed*2)
            self.enemies.append(e);return True
        if sum(v>0 for v in openings)==1:
            return any(launch(i) for i in range(4,-1,-1) if c.minima[i])
        for i in range(4,-1,-1):
            if counts[i]<c.minima[i] and launch(i):return True
        if openings[2] and openings[3]:
            if launch(2 if self.spikes[lane] and self.spikes[lane]<0xcc else 3):return True
        start=self.rng.randrange(1,5)
        return any(launch(i) for i in ((start-j)%5 for j in range(5)) if c.minima[i])
    def move_nymphs(self):
        # D70MSK followed by D07MSK: opposite mirrored lanes share a bit.
        occupied=set(); blocked=len(self.enemies)>=MAX_ENEMIES or bool(self.zap_timer)
        for n in self.nymphs[:]:
            if not blocked:
                n.count-=1
                if n.count==0:
                    if self.spawn(n.lane):
                        self.nymphs.remove(n);continue
                    n.count=1;blocked=True
                elif n.count==0x3f and min(n.lane,15-n.lane) in occupied:
                    n.count+=1
            if n.count>=0x40 and self.tick%2==0:n.lane=(n.lane+1)&15
            elif 0x20<=n.count<0x40:occupied.add(min(n.lane,15-n.lane))
    def split(self,e):
        # KILINV / SPLCHA: clear parent then allocate highest free slots.
        self.enemies.remove(e)
        for offset,direction in ((-1,-1),(1,1)):
            slot=self.next_slot()
            if slot<0:break
            lane=max(0,min(14,e.lane+offset)) if self.lanes==15 else (e.lane+offset)&15
            if e.contents=='pulsar':child=self.make_pulsar(lane,slot,fp=e.depth*256,direction=direction)
            elif e.contents=='fuseball':child=Fuseball(lane,fp=e.depth*256,slot=slot,speed=self.speed*2)
            else:child=self.make_flipper(lane,slot,fp=e.depth*256,direction=direction,straight=e.depth<0x20)
            self.enemies.append(child)
    def kill(self,e,zapped=False):
        self.sound_events.append("EX")
        kind=0
        if isinstance(e,Fuseball) and not zapped:
            roll=self.rng.randrange(8);roll=roll if roll<3 else 0;self.score+=(250,500,750)[roll];kind=2+roll
        else:self.score+=200 if isinstance(e,Pulsar) else 50 if isinstance(e,Spiker) else 100 if isinstance(e,Tanker) else 150
        # INCISQ: the base leg of a rotating CCW invader is one spoke
        # higher than its explosion lane; INCFS2 instead uses INVAL1.
        lane=e.lane
        if isinstance(e,Flipper) and e.angle is not None:
            lane=(e.pivot-int(e.direction==1))&15
        elif isinstance(e,Fuseball) and e.goal is not None and not zapped:
            lane=e.occupied()[0]
        self.add_burst(lane,e.depth,kind)
        # KILENE clears carrier flags before destroying a zapped Tanker.
        if isinstance(e,Tanker) and not zapped:self.split(e)
        else:self.enemies.remove(e)
    def add_burst(self,lane,depth,kind=0):
        # GENEXP: eight slots; use highest vacant slot, or replace oldest
        # (lowest slot on equal sequence counters).
        used={b.slot for b in self.bursts}
        slot=next((i for i in range(7,-1,-1) if i not in used),None)
        if slot is None:
            old=max(self.bursts,key=lambda b:(b.age,-b.slot));slot=old.slot
            self.bursts.remove(old)
        self.bursts.append(Burst(lane,depth,kind=kind,slot=slot))
    def advance_bursts(self):
        for b in self.bursts:b.age+=3
        self.bursts=[b for b in self.bursts if b.age<b.limit]
    def superzap(self,pressed):
        # PROSUZ: activation at 1; KILENE scans descending slots at even
        # timer values >=3. TIMAX = 19 for first use, 5 for second.
        if self.zap_timer:
            self.zap_timer+=1
            if self.zap_timer >= (19 if self.zap_uses==1 else 5):
                self.zap_timer=0
            elif self.zap_timer>=3 and self.zap_timer%2==0:
                if self.enemies:self.kill(max(self.enemies,key=lambda e:e.slot),zapped=True)
                else:self.zap_timer=0
        elif pressed and self.zap_uses<2:
            self.zap_uses+=1;self.zap_timer=1
    def move_player_shot(self,shot):
        """MOVCHA/LIFECT: speed reduced after first contact; two contacts max."""
        shot.depth+=9-(4 if shot.spike_hits else 0)
        tip=self.spikes[shot.lane]
        if tip and shot.depth>=tip:
            self.spikes[shot.lane]=0 if shot.depth>=FAR else shot.depth
            shot.spike_hits+=1;self.score+=1;self.sound_events.append("EL")
            if self.spikes[shot.lane]:self.spike_sparks.add(shot.lane)
        return shot.depth<FAR and shot.spike_hits<2
    def shot_hits_enemy(self,shot,e):
        """COLCHK: a rotating Flipper has a shared base leg, even at the rim."""
        limit=6 if isinstance(e,Fuseball) else FLIPPER_HIT_RANGE if self.level==1 else 8 if self.level==2 else self.hit_range
        if abs(shot.depth-e.depth)>=limit:return False
        if isinstance(e,Flipper) and e.angle is not None:
            # INVAL1 is the pivot spoke; CHARL1/2 are both shot lane edges.
            return e.pivot in (shot.lane,(shot.lane+1)&15)
        return not e.at_rim and shot.lane in e.occupied()
    def collide_shot(self,shot):
        """FIREPC calls COLCHK at launch, and COLLIS repeats after movement."""
        target=next((e for e in sorted(self.enemies,key=lambda e:e.slot,reverse=True) if self.shot_hits_enemy(shot,e)),None)
        if target is not None:
            self.kill(target);return True
        target=next((s for s in self.shots if s.lane==shot.lane and abs(shot.depth-s.depth)<SHOT_HIT_RANGE),None)
        if target is not None:
            self.shots.remove(target);self.add_burst(target.lane,target.depth);self.sound_events.append("EX");return True
        return False
    def mark_hit(self,kind):
        # Preserve the first lethal contact in the original update order.
        if self.status=='playing':self.status='hit';self.death_kind=kind
    def update(self,player_lane,player_shots,zap=False,move_charges=False,invincible=False):
        if self.status!='playing':return
        self.tick+=1
        self.superzap(zap)
        self.move_nymphs()
        for e in sorted(self.enemies,key=lambda e:e.slot,reverse=True):
            if isinstance(e,Pulsar):
                was_chaser=e.rim_chaser
                if e.move_pulse(self,player_lane) and not invincible:self.mark_hit('capture' if was_chaser else 'pulsar')
                continue
            if isinstance(e,Spiker):e.move(self);continue
            if isinstance(e,Fuseball):
                if e.move(self,player_lane) and not invincible:self.mark_hit('fuseball')
                continue
            hit=e.move(player_lane,self.enemies,self.spikes) if isinstance(e,Flipper) else e.move(player_lane,self.enemies)
            if hit and not invincible:self.mark_hit('capture')
            if isinstance(e,Tanker) and e.depth<0x20:self.split(e)
        was_pulse=self.pulse_on;self.advance_pulse()
        if was_pulse and not self.pulse_on:self.sound_events.append("PO")
        elif not was_pulse and self.pulse_on and any(isinstance(e,Pulsar) for e in self.enemies) and self.status=="playing":self.sound_events.append("PU")
        if move_charges:
            self.spike_sparks.clear()
            player_shots[:]=[s for s in player_shots if self.move_player_shot(s)]
        # MOVCHA moves old enemy shots before FIREIC allocates new ones.
        for s in self.shots:s.fp+=self.shot_speed
        for s in self.shots[:]:
            if s.fp<=NEAR*256:
                if s.lane==player_lane and not invincible:self.mark_hit('bullet')
                self.shots.remove(s)
        for e in sorted(self.enemies,key=lambda e:e.slot,reverse=True):
            if isinstance(e,Fuseball) or (isinstance(e,Pulsar) and not self.pulsars_fire) or e.depth<NEAR+0x20:continue
            if e.fire_timer>0:e.fire_timer-=1
            else:
                chance=(0,0xe0,0xf0,0xfa,0xff)[len(self.shots)]
                if e.angle is None and len(self.shots)<self.max_shots and self.rng.randrange(256)>=chance:
                    self.shots.append(EnemyShot(e.lane,e.depth*256));e.fire_timer=self.fire_delay;self.sound_events.append("ES")
        for shot in player_shots[:]:
            if self.collide_shot(shot):player_shots.remove(shot)
        self.advance_bursts()
        if self.status=='playing' and not self.nymphs and not self.bursts and all(e.at_rim and (not isinstance(e,Pulsar) or e.rim_chaser) for e in self.enemies):self.status='cleared'
    def spike_segments(self,well):
        result=[]
        if well.eye_y>=FAR:return result
        for lane,tip in enumerate(self.spikes[:well.lanes]):
            if not tip:continue
            tip=max(tip,min(FAR,well.eye_y+15)) if well.eye_y>=0 and tip-well.eye_y<12 else tip
            a=beam(well.mid(lane,FAR));b=beam(well.mid(lane,tip))
            result.append(Segment(a,b,well.spiker_color,10))
            if lane in self.spike_sparks:
                radius=16*2*(NEAR-well.eye_y)/max(1,tip-well.eye_y)*0.498
                offsets=((1,1),(1,-1),(-1,1),(-1,-1)) if self.tick&1 else ((1,0),(-1,0),(0,1),(0,-1))
                for x,y in offsets:
                    p=(b[0]+x*radius,b[1]+y*radius);result.append(Segment(p,p,well.claw_color,14))
            else:result.append(Segment(b,b,WHITE,12))
        return result
    def segments(self,well,frame=None):
        result=[]
        # DSPNYM: rotate dots about the vanishing point, with the original scale fields.
        center=beam((0,well.center_z));skip=False
        for n in self.nymphs:
            if skip:skip=False;continue
            skip=n.count>=0x50
            p=beam(well.points(FAR)[n.lane]);scale=(255-(n.count&63))/255/(2**(n.count>>6))
            q=tuple(c+(v-c)*scale for c,v in zip(center,p));result.append(Segment(q,q,well.nymph_color,10))
        for e in self.enemies:
            if isinstance(e,Fuseball):
                result.extend(well.fuseball(e.lane,e.depth,e.goal,e.progress,self.tick if frame is None else frame));continue
            if isinstance(e,Spiker):
                result.extend(well.spiker(e.lane,e.depth,self.tick));continue
            if isinstance(e,Tanker):
                result.extend(well.tanker(e.lane,e.depth,e.contents));continue
            if e.angle is None:a,b=well.edge(e.lane,e.depth)
            else:
                x,z=well.vertices[e.pivot];a=well.project(x,z,e.depth)
                b=well.project(max(0,min(255,x+JUMP_X[e.angle])),max(0,min(255,z+JUMP_Z[e.angle])),e.depth)
            result.extend(well.pulsar(a,b,self.pulse_phase) if isinstance(e,Pulsar) else well.flipper(a,b))
        for s in self.shots:
            result.extend(well.enemy_shot(s.lane,s.depth,self.tick if frame is None else frame))
        for burst in sorted(self.bursts,key=lambda b:b.slot,reverse=True):
            result.extend(burst.segments(well))
        return result
