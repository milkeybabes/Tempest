"""Native geometry, combat and per-player wave lifecycle."""
from dataclasses import dataclass,field
from random import Random
from .geometry import Well,NEAR,FAR,Segment,WHITE
from .combat import FirstWave,Burst
from .transition import Starfield,center_step
from .death import PlayerDeath
from .sound import Sequencer
from .dips import CoinMeter

IRQ_HZ=1_512_000/6144
DISPLAY_HZ=IRQ_HZ/4
IRQS_PER_UPDATE=9
MAX_TRANSLATED_WAVE=99

@dataclass
class Shot:
    lane:int
    depth:int=NEAR
    spike_hits:int=0

@dataclass
class Game:
    level:int=1
    freeplay:bool=False
    credits:int=0
    tick:int=0
    frames:int=0
    irq_phase:int=0
    position:int=0xF0
    counter:int=0
    previous_counter:int=0
    pending:int=0
    accum:int=0
    shots:list[Shot]=field(default_factory=list)
    mode:str='preview'
    initial_lives:int=3
    bonus_interval:int=20000
    lives:int=0
    phase_timer:int=0
    claw_depth:int=NEAR
    drop_velocity:int=512
    drop_fp:int=NEAR*256
    zap_latched:bool=False
    last_zap:bool=False
    attempt:int=0
    invincible:bool=False
    start_bonus:int=0
    arrival_bonus:int=0
    difficulty:str="medium1"
    minimum:int=1
    minimum_pending:bool=True
    language:str="english"
    cabinet:str="upright"
    coin_meter:CoinMeter=field(default_factory=CoinMeter)
    defer_respawn:bool=False # arcade executive owns alternating turns
    wave_rng:Random=field(default_factory=Random,repr=False)
    def __post_init__(self):
        self.sound=Sequencer();self.audio_frame=[];self.set_level(self.level)
    def drain_combat_sound(self):
        if self.combat:
            for effect in self.combat.sound_events:self.sound.start(effect)
            self.combat.sound_events.clear()
    def set_level(self,n):
        self.level=max(1,min(99,n)); self.shape_level=self.wave_rng.randrange(1,17) if self.level==99 else self.level; self.contour_level=self.wave_rng.randrange(65,97) if self.level==99 else self.level; self.well=Well(self.level,self.shape_level)
        self.position=0xEF if self.well.open else 0xF0
        self.shots.clear(); self.pending=self.accum=0
        self.combat=None; self.mode='preview';self.claw_depth=NEAR;self.death=None
        self.previous_counter=self.counter
        self.stars=Starfield();self.camera_start=self.well.eye_y
        self.camera_target=self.well.eye_y;self.center_target=self.well.center_z
        self.center_fp=self.well.center_z*256;self.center_velocity=0
        self.zap_latched=False;self.last_zap=False
    def reset(self):
        fresh=Game(self.level,self.freeplay,initial_lives=self.initial_lives,bonus_interval=self.bonus_interval,invincible=self.invincible,difficulty=self.difficulty,minimum=self.minimum,language=self.language,cabinet=self.cabinet,coin_meter=self.coin_meter.fresh()); self.__dict__.update(fresh.__dict__)
    def coin(self,chute="left"):
        if self.freeplay:return
        if self.credits==0:self.minimum_pending=True
        self.credits=min(99,self.credits+self.coin_meter.insert(chute))
        if self.credits>=self.minimum:self.minimum_pending=False
    def can_start(self,players=1):
        if not self.credits:self.minimum_pending=True
        if self.credits>=self.minimum:self.minimum_pending=False
        return self.freeplay or self.credits>=max(players,self.minimum if self.minimum_pending else 1)
    def begin(self):
        self.sound=Sequencer()
        self.set_level(self.level);self.lives=self.initial_lives;self.attempt=0;self.start_bonus=0;self.arrival_bonus=0
        if self.level<=MAX_TRANSLATED_WAVE:
            self.combat=FirstWave(level=self.level,shape_level=self.shape_level,contour_level=self.contour_level,difficulty=self.difficulty);self.mode='combat'
        else:self.mode='practice'
    def start(self):
        if self.can_start():
            if not self.freeplay: self.credits-=1
            self.coin_meter.start();self.begin();return True
        return False
    def spin(self,counts): self.pending=max(-240,min(240,self.pending+int(counts)))
    def input_sample(self):
        step=max(-7,min(7,self.pending)); self.pending-=step
        self.counter=(self.counter+step)&15
        delta=((self.counter-self.previous_counter+8)&15)-8
        self.previous_counter=self.counter
        self.accum+=delta
    def respawn(self):
        self.sound=Sequencer()
        old=self.combat;self.attempt+=1
        remaining=min(63,len(old.nymphs)+len(old.enemies))
        self.combat=FirstWave(seed=self.attempt,level=self.level,remaining=remaining,score=old.score,zap_uses=old.zap_uses,shape_level=self.shape_level,contour_level=self.contour_level,difficulty=self.difficulty)
        self.combat.spikes=old.spikes.copy()
        self.well=Well(self.level,self.shape_level)
        self.position=0xEF if self.well.open else 0xF0;self.claw_depth=NEAR
        self.shots.clear();self.accum=self.pending=0;self.mode='ready';self.phase_timer=20;self.death=None
    def move_player(self):
        delta=max(-31,min(31,self.accum)); self.accum=0
        old_lane=self.position>>4;position=self.position-delta
        self.position=max(0,min(0xEF,position)) if self.well.open else position&255
        if self.combat and old_lane!=self.position>>4:self.sound.start("LO")
    def move_shots(self,fire):
        if fire and len(self.shots)<8:
            self.shots.append(Shot(self.position>>4,self.claw_depth))
            if self.combat:self.sound.start("LA")
        if self.combat:
            self.combat.spike_sparks.clear()
            self.shots=[s for s in self.shots if self.combat.move_player_shot(s)]
        else:
            for s in self.shots:s.depth+=9
            self.shots=[s for s in self.shots if s.depth<FAR]
    def start_death(self,kind):
        if self.invincible or self.mode=='dying':return
        self.drain_combat_sound()
        if kind=="spike":self.sound.start("PO")
        self.sound.start("DI")
        self.lives-=1;self.mode='dying';self.shots.clear()
        self.death=PlayerDeath(kind,self.position>>4,self.claw_depth)
        self.phase_timer=self.death.duration+(FAR-self.claw_depth+14)//15
        self.combat.status='hit';self.combat.death_kind=kind
        self.combat.shots.clear()
    def logic(self,fire=False,zap=False):
        self.tick+=1
        if self.mode in ('gameover','milestone','turn_end'):self.accum=0;return
        if self.mode=='ready':
            self.accum=0;self.phase_timer-=1
            if self.phase_timer<=0:self.mode='combat'
            return
        if self.mode=='dying':
            self.accum=0;self.phase_timer-=1;self.death.age+=1
            self.combat.advance_bursts()
            # ANALYZ: retreat only after the special picture has finished.
            # Existing native respawn lifecycle retained; live charge draining
            # and final-life camera shrink still need full parity work.
            if self.death.age>=self.death.duration:
                self.claw_depth=min(FAR,self.claw_depth+15)
                for enemy in self.combat.enemies:enemy.fp=min(FAR*256,enemy.fp+15*256)
            if self.phase_timer<=0:
                if self.lives<=0:self.mode='gameover';self.death=None
                elif self.defer_respawn:self.mode='turn_end';self.death=None
                else:self.respawn()
            return
        if self.mode=='approach':
            self.stars.update()
            self.well.eye_y=min(self.camera_target,self.well.eye_y+0x18)
            self.center_fp+=self.center_velocity;self.well.center_z=self.center_fp>>8
            if self.well.eye_y>=-1024:self.stars.growing=False
            self.move_player()
            if self.well.eye_y==self.camera_target:
                self.well.center_z=self.center_target
                self.mode='combat';self.stars=Starfield();self.arrival_bonus=0
            return
        if self.mode=='spike_warning':
            self.move_player();self.phase_timer-=1
            if self.phase_timer<=0:self.mode='drop'
            return
        if self.mode=='drop':
            self.stars.update()
            if self.claw_depth==NEAR:self.sound.start("T2")
            self.move_player();self.drop_fp+=self.drop_velocity
            self.drop_velocity+=0x20+min(0x30,(self.level-1)*4)
            self.claw_depth=min(FAR,self.drop_fp>>8)
            self.well.eye_y=self.camera_start+(self.drop_fp>>8)-NEAR
            if self.claw_depth>=0x50 and not any(self.stars.planes):self.stars.start()
            # MOVCUD tests the claw before MOVCHA trims the line.
            tip=self.combat.spikes[self.position>>4]
            if not self.invincible and self.claw_depth<FAR and tip and self.claw_depth>tip:
                self.well=Well(self.level,self.shape_level);self.stars=Starfield()
                self.start_death('spike');return
            old_score=self.combat.score;self.move_shots(fire);self.drain_combat_sound();self.award_bonus(old_score)
            if self.claw_depth>=FAR:
                self.sound.start("T3")
                score=self.combat.score;stars=self.stars;center=self.well.center_z;position=self.position
                # ENDWAV/UPSCOR: one-off start bonus, only after a safe descent.
                self.arrival_bonus=self.start_bonus;self.start_bonus=0
                if self.arrival_bonus:
                    old=score;score=(score+self.arrival_bonus)%1000000
                    if self.bonus_interval and (self.arrival_bonus>=self.bonus_interval or score//self.bonus_interval>old//self.bonus_interval):self.lives=min(6,self.lives+1)
                    self.sound.start('WP')
                self.set_level(self.level+1);self.combat=FirstWave(level=self.level,score=score,shape_level=self.shape_level,contour_level=self.contour_level,difficulty=self.difficulty)
                self.stars=stars;self.position=position if not self.well.open else min(0xef,position)
                self.well.eye_y=-0x600;self.well.center_z=center
                self.center_fp=center*256;self.center_velocity=center_step(center,self.center_target)
                self.mode='approach'
            return
        old_score=self.combat.score if self.combat else 0
        self.move_player()
        # FIREPC checks collisions immediately at the launch depth, before
        # MOVINV advances a rim Flipper and before MOVCHA moves the charge.
        if self.combat and fire and len(self.shots)<8:
            self.sound.start("LA")
            shot=Shot(self.position>>4,self.claw_depth)
            if not self.combat.collide_shot(shot):self.shots.append(shot)
        # Retain the earlier movement cadence for waves 1–3 for now.
        ordered=bool(self.combat and self.level>=4)
        if not ordered:self.move_shots(fire and not self.combat)
        if self.combat:
            self.combat.update(self.position>>4,self.shots,zap,move_charges=ordered,invincible=self.invincible)
            self.drain_combat_sound()
            self.award_bonus(old_score)
            if self.combat.status=='hit':
                self.start_death(self.combat.death_kind or 'bullet')
            elif self.combat.status=='cleared':
                self.mode='spike_warning' if self.level<8 and any(self.combat.spikes) else 'drop';self.phase_timer=30 if self.mode=='spike_warning' else 0;self.drop_fp=NEAR*256;self.drop_velocity=512
                self.camera_start=self.well.eye_y;self.stars=Starfield()
                self.shots.clear();self.combat.shots.clear();self.combat.enemies.clear();self.combat.bursts.clear();self.combat.zap_timer=0
    def award_bonus(self,old_score):
        if self.bonus_interval:
            count=self.combat.score//self.bonus_interval-old_score//self.bonus_interval
            if count and self.lives<6:
                self.lives=min(6,self.lives+count);self.sound.start("WP")
    def frame(self,fire=False,zap=False):
        self.frames+=1;self.audio_frame=[]
        if zap and not self.last_zap:self.zap_latched=True
        self.last_zap=zap
        for _ in range(4):
            self.input_sample(); self.audio_frame.append(self.sound.step()); self.irq_phase+=1
            if self.irq_phase>=IRQS_PER_UPDATE:
                self.irq_phase-=IRQS_PER_UPDATE; self.logic(fire,self.zap_latched);self.zap_latched=False
    def segments(self):
        travelling=self.mode in ('drop','approach')
        lines=self.well.travel_segments() if travelling else self.well.segments()
        if self.combat and self.mode=='combat':
            # ALDIS2 COLOR: original CURCOL flashlight; the zap uses the same
            # yellow palette index for otherwise unoccupied spokes on QFRAME&7=7.
            lane=self.position>>4;flags=self.combat.spoke_flags()
            flash=self.combat.zap_timer and self.tick&7==7
            for i,s in enumerate(lines[:16]):
                # QFRAME & 1 chooses *palette slots* WHITE/CURCOL, not RGB codes.
                if flags[i]&2:
                    lines[i]=Segment(s.a,s.b,self.well.claw_color if self.tick&1 else WHITE,s.intensity)
                elif not flags[i] and (i in (lane,(lane+1)&15) or flash):
                    lines[i]=Segment(s.a,s.b,self.well.claw_color,s.intensity)
            lines=[s for i,s in enumerate(lines) if not (16<=i<16+self.well.lanes and flags[i-16]&0x80)]
        if self.mode not in ('gameover','milestone'):
            if self.claw_depth>self.well.eye_y and (self.mode!='dying' or self.death.show_claw):
                lines.extend(self.well.claw(self.position,self.claw_depth))
        for s in self.shots:
            if s.depth>self.well.eye_y:lines.extend(self.well.shot(s.lane,s.depth,len(self.shots)))
        if self.combat and self.mode!='milestone':
            if self.mode!='approach':lines.extend(self.combat.spike_segments(self.well))
            lines.extend(self.combat.segments(self.well,self.tick))
        if self.mode=='dying':lines.extend(self.death.segments(self.well))
        if travelling:lines.extend(self.stars.segments(self.well))
        return lines
