"""Native attract executive (ALEXEC, ALWELG, ALSCO2). No runtime ROM/CPU.
The display clock uses the existing native logic cadence; absolute QFRAME
phase, POKEY random sequence and combat lifecycle are not yet MAME locked.
"""
from random import Random
from .game import Game, IRQS_PER_UPDATE
from .sound import Sequencer
from .geometry import Segment, Well, FAR
from .hud import Pen, digits, score_segments, message_segments, hud_segments, FIX
from .attract_tables import PICTURES, MESSAGES, INITIALS
from .highscore import Scores, InitialsEntry, Celebration, DEFAULT_LADDER
from .skill import SkillSelection, maximum_index

PALETTE=Well(1).palette

class SilentSequencer(Sequencer):
    def start(self,name,playing=True):
        super().start(name,playing=False)

def stored_lane(enemy):
    # INVAl1 is the pivot during a Flipper jump, not its departing lane.
    return enemy.pivot if getattr(enemy,'angle',None) is not None and hasattr(enemy,'pivot') else enemy.lane

def auto_delta(position,enemies,open_well):
    """AUTOCU: descending slot scan, strictly smallest nonzero INVAY; POLDEL."""
    best=min((e for e in enemies if 0<e.depth<255),key=lambda e:(e.depth,-e.slot),default=None)
    if best is None:return 0
    d=stored_lane(best)-(position>>4)
    if not open_well:d=((d+8)&15)-8
    return -9 if d>0 else 9 if d<0 else 0

def next_position(position,delta,open_well):
    return max(0,min(0xef,position-delta)) if open_well else (position-delta)&255

def auto_fire(lane,enemies,shots,dropping=False):
    # FIREPC uses absolute (not circular) lane difference < 2.
    return dropping or any(e.depth and abs(stored_lane(e)-lane)<2 for e in (*enemies,*shots))

class DemoGame(Game):
    def begin(self):
        super().begin();self.sound=SilentSequencer();self.lives=1
        self.mode='ready';self.phase_timer=20
    def move_player(self):
        self.accum=auto_delta(self.position,self.combat.enemies,self.well.open) if self.combat else 0
        super().move_player()
    def logic(self,fire=False,zap=False):
        # ANALYZ: on the last life the camera recedes by $20 per update
        # until the high byte of its signed position reaches $FA. The
        # inherited combat engine still clears live charges on death.
        if self.mode=='dying' and self.death.age+1>=self.death.duration:
            self.tick+=1;self.death.age+=1
            self.combat.advance_bursts()
            if self.combat.bursts:return
            for e in self.combat.enemies:e.fp+=15*256
            self.combat.enemies=[e for e in self.combat.enemies if e.depth<FAR]
            self.well.eye_y-=0x20
            if (self.well.eye_y>>8)&255==0xfa:self.mode='gameover';self.death=None
            return
        if self.combat:
            delta=auto_delta(self.position,self.combat.enemies,self.well.open)
            lane=next_position(self.position,delta,self.well.open)>>4
            fire=auto_fire(lane,self.combat.enemies,self.combat.shots,self.mode=='drop')
        super().logic(fire,False)
        # UPSCOR does not score in attract. NEWAV2 ends demo on arrival.
        if self.combat:self.combat.score=0
    def award_bonus(self,old_score):pass
    def segments(self):
        if self.mode=='dying' and self.death.age>=self.death.duration:
            return self.well.segments()+self.combat.spike_segments(self.well)+self.combat.segments(self.well,self.tick)
        return super().segments()


def lines_from(data,palette):
    return [Segment((x/FIX,y/FIX),(X/FIX,Y/FIX),palette[c],z) for x,y,X,Y,c,z in data]

def literal(name,palette=PALETTE,number=None,width=2,language='english'):
    if language=='english' and name in MESSAGES:data,end,scale=MESSAGES[name]
    else:
        from .language_tables import LITERALS
        data,end,scale=LITERALS[language][name]
    lines=lines_from(data,palette)
    if number is not None:
        p=Pen();p.x,p.y=(v/FIX for v in end);p.scale=scale
        p.color=palette[data[-1][4]];p.text(digits(number,width));lines+=p.lines
    return lines

class Logo:
    """LOGINI, BOXPRO, LOGPRO and SCARNG. Draw before advancing counters."""
    def __init__(self):self.near=0x18;self.far=0x19;self.kind='VORBOX';self.age=0
    def advance(self):
        self.age+=1
        if self.kind=='VORBOX':
            if self.far<0xa0:self.far+=0x14
            if self.far>=0x50:
                self.near+=8
                if self.near>=self.far:self.near=0xa0;self.kind='VORLIT'
        else:
            if self.near>=0x30:self.near-=1
            if self.near<0x80:self.far=max(self.near,self.far-1)
    def segments(self,palette=PALETTE):
        result=[];d=self.near
        while True:
            slot=0 if d==self.near else (d>>3)&7
            if slot==7:slot=3
            for x,y,X,Y,z in PICTURES[self.kind][d]:
                result.append(Segment((x/FIX,y/FIX),(X/FIX,Y/FIX),palette[slot],z))
            d+=2
            if d>=self.far:break
        return result+literal('MATARI_LOGO',palette)

def ladder_segments(palette=PALETTE,ladder=DEFAULT_LADDER,highlight=0,language="english"):
    result=literal('MHIGHS',palette,language=language)
    for rank,(name,score) in enumerate(ladder,1):
        p=Pen();p.color=palette[0 if rank==highlight else 7];p.move(-0xc0,(40-(rank-1)*10)*4)
        p.text(digits(rank,2));p.lines.append(Segment((p.x,p.y),(p.x,p.y),p.color,10))
        p.move(32,0);p.text(name);p.move(32,0);p.text(digits(score,6));result+=p.lines
    return result

class ArcadeSession:
    """Frontend executive. Demo is isolated from credit and real-game state."""
    def __init__(self,game,seed=None,score_path=None,skill_select=True,score_unlock=False):
        self.game=game;self.start_level=game.level;self.rng=Random(seed)
        self.skill_select=skill_select;self.score_unlock=score_unlock;self.last_completed=0;self.skill=None;self.skill_max=4;self.start_pending=False
        self._frames=0;self._tick=0;self.irq_phase=0;self.audio_frame=[]
        self.last_score=0;self.phase='demo';self.timer=0;self.logo=None
        self.demo=None;self.scores=Scores(score_path);self.rank=0;self.entry=None;self.celebration=None
        self.last_confirm=False;self.confirm_pending=False;self.players=[game];self.player_index=0;self.entry_queue=[];self.ranks=[];self.final_scores=None;self.new_demo()
    @property
    def attract(self):return self.phase not in ('player','boom','initials','handover','player_over','skill')
    @property
    def active(self):return self.demo if self.attract else self.game
    def __getattr__(self,name):return getattr(self.active,name)
    @property
    def frames(self):return self._frames
    @property
    def tick(self):return self._tick
    @property
    def credits(self):return self.game.credits
    @property
    def freeplay(self):return self.game.freeplay
    @freeplay.setter
    def freeplay(self,value):self.game.freeplay=value
    @property
    def invincible(self):return self.game.invincible if not self.attract else False
    def new_demo(self):
        self.phase='demo';self.rank=0;self.demo=DemoGame(self.rng.randrange(1,9),bonus_interval=0,difficulty=self.game.difficulty,language=self.game.language)
        self.demo.begin();self.timer=0
    def show_ladder(self):
        self.phase='ladder';self.timer=0xa0
    def show_logo(self):
        self.phase='logo';self.timer=0xdf;self.logo=Logo();self.logo_frame=self.logo.segments()
    def coin(self,chute="left"):self.game.coin(chute)
    def start(self,players=1):
        if players not in (1,2):return False
        if not self.attract:
            if self.phase=='skill':
                if self.skill.seconds<8:self.start_pending=True
                return False
            return self.game.start() if players==1 and self.phase=='player' and self.game.mode=='preview' else False
        if not (self.game.can_start(players)):return False
        self.game.set_level(self.start_level)
        if not self.game.start():return False
        if players==2 and not self.freeplay:self.game.credits-=1
        self.players=[self.game];self.player_index=0;self.ranks=[];self.entry_queue=[];self.final_scores=None
        self.game.defer_respawn=players==2
        if players==2:
            other=Game(self.start_level,self.freeplay,initial_lives=self.game.initial_lives,bonus_interval=self.game.bonus_interval,invincible=self.game.invincible,defer_respawn=True,difficulty=self.game.difficulty,minimum=self.game.minimum,language=self.game.language,cabinet=self.game.cabinet,coin_meter=self.game.coin_meter)
            other.lives=other.initial_lives # first turn not initialized until selected
            self.players.append(other)
        self.phase='player';self.rank=0;self.game.irq_phase=self.irq_phase
        if self.skill_select:
            self.skill_max=maximum_index(self.last_completed,self.scores.rows[0][1],self.score_unlock)
            self.last_completed=0
            self.begin_skill()
        elif players==2:
            self.game.mode='ready';self.game.phase_timer=20
            self.phase='handover';self.timer=80
        return True
    def begin_skill(self):
        self.skill=SkillSelection(self.skill_max);self.phase='skill';self.confirm_pending=False;self.start_pending=False
        self.game.sound=Sequencer()
    def accept_skill(self,zap=False):
        self.game.set_level(self.skill.level);self.game.begin();self.game.start_bonus=self.skill.bonus
        self.game.mode='ready';self.game.phase_timer=20;self.game.irq_phase=self.irq_phase;self.game.last_zap=bool(zap)
        self.phase='player';self.confirm_pending=False;self.start_pending=False
    def reset(self):
        freeplay=self.freeplay;self.game=self.players[0];self.game.freeplay=freeplay;self.game.set_level(self.start_level);self.game.reset();self.last_score=0
        self.players=[self.game];self.player_index=0;self.ranks=[];self.entry_queue=[];self.final_scores=None
        self._frames=self._tick=self.irq_phase=0;self.audio_frame=[];self.last_completed=0;self.skill=None;self.start_pending=False;self.scores.reset();self.entry=None;self.celebration=None;self.confirm_pending=self.last_confirm=False;self.new_demo()
    def select_player(self,index):
        # Cabinet credits/freeplay belong to the executive, not the saved player.
        credits,freeplay,meter,pending=self.credits,self.freeplay,self.game.coin_meter,self.game.minimum_pending
        self.player_index=index;self.game=self.players[index]
        self.game.credits=credits;self.game.freeplay=freeplay;self.game.coin_meter=meter;self.game.minimum_pending=pending;self.game.irq_phase=self.irq_phase
        self.game.pending=self.game.accum=0;self.game.zap_latched=False
    def handover(self):
        other=1-self.player_index
        if self.players[other].lives:
            self.select_player(other)
            if self.game.combat is None:
                if self.skill_select:self.begin_skill();return
                self.game.begin();self.game.mode='ready';self.game.phase_timer=20
            else:self.game.respawn()
            self.phase='handover';self.timer=80
        elif self.game.lives:
            self.game.respawn();self.phase='player'
        else:self.end_game()
    def end_turn(self):
        if len(self.players)==1:self.end_game();return
        if self.game.lives==0 and self.players[1-self.player_index].lives:
            self.phase='player_over';self.timer=40
        else:self.handover()
    def set_level(self,n):
        if len(self.players)==2 and not self.attract:return
        self.start_level=max(1,min(99,n));self.game.set_level(self.start_level)
        self.game.defer_respawn=False;self.players=[self.game];self.player_index=0;self.final_scores=None;self.ranks=[]
        self.phase='player'
    def spin(self,counts):
        if self.phase=='skill':self.skill.spin(counts)
        elif self.phase=='initials':self.entry.spin(counts)
        elif self.phase=='player':self.game.spin(counts)
        elif self.phase in ('boom','handover','player_over'):return
        elif counts and self.game.can_start() and self.phase not in ('press_start',):
            # PROCRE: knob movement with a credit requests the center prompt.
            self.phase='press_start';self.timer=0x20
    def end_game(self):
        self.last_score=self.game.combat.score
        if not self.game.invincible:self.last_completed=max(g.level-1 for g in self.players)
        if len(self.players)==2:
            self.final_scores=tuple(g.combat.score for g in self.players)
            self.ranks=self.scores.qualify_pair(*self.final_scores) if not self.game.invincible else (0,0)
            # FLGNHI: last player up first, then the other player.
            self.entry_queue=[i for i in (self.player_index,1-self.player_index) if 1<=self.ranks[i]<=8]
            self.next_entry();return
        self.rank=self.scores.qualify(self.last_score) if not self.game.invincible else 0
        if 1<=self.rank<=8:self.begin_entry()
        else:self.show_ladder()
    def begin_entry(self):
        self.entry=InitialsEntry(self.scores,self.rank,self.game.position)
        self.celebration=Celebration(self.rng,self.game.well.eye_z,self.game.well.palette)
        self.phase='boom';self.confirm_pending=False
    def next_entry(self):
        if self.entry_queue:
            self.select_player(self.entry_queue.pop(0));self.rank=self.ranks[self.player_index]
            self.last_score=self.game.combat.score;self.begin_entry()
        else:
            self.rank=0;self.last_score=self.final_scores[0];self.show_ladder()
    def frame(self,fire=False,zap=False):
        self._frames+=1;self.audio_frame=[]
        pressed=bool(fire or zap)
        if self.phase in ('initials','skill') and pressed and not self.last_confirm:self.confirm_pending=True
        self.last_confirm=pressed
        was_player=self.phase=='player' 
        for _ in range(4):
            if self.phase=='initials':self.entry.sample()
            elif self.phase=='skill':self.skill.sample()
            if self.phase in ('boom','initials','skill'):self.audio_frame.append(self.game.sound.step())
            else:self.audio_frame.append((0,)*16)
            self.irq_phase+=1
            if self.irq_phase>=IRQS_PER_UPDATE:
                self.irq_phase-=IRQS_PER_UPDATE;self._tick+=1
                if self.phase=='demo':
                    old=self.demo.mode;self.demo.logic()
                    if self.demo.mode=='gameover' or old=='approach' and self.demo.mode=='combat':self.show_ladder()
                elif self.phase=='ladder':
                    if not (self._tick&1):self.timer-=1
                    if self.timer<=0:self.show_logo()
                elif self.phase=='logo':
                    self.logo_frame=self.logo.segments();self.logo.advance();self.timer-=1
                    if self.timer<=0:self.new_demo()
                elif self.phase=='skill':
                    self.skill.update(self.confirm_pending,self.game.sound,self.start_pending);self.confirm_pending=False;self.start_pending=False
                    if self.skill.done:self.accept_skill(zap)
                elif self.phase=='boom':
                    self.celebration.update(self._tick,self.game.sound)
                    if self.celebration.done:self.phase='initials';self.confirm_pending=False
                elif self.phase=='initials':
                    self.entry.update(self._tick,self.confirm_pending);self.confirm_pending=False
                    if self.entry.done:
                        if len(self.players)==2 and self.entry.completed:self.next_entry()
                        else:self.show_ladder()
                elif self.phase in ('handover','player_over'):
                    self.timer-=1
                    if self.timer<=0:
                        if self.phase=='player_over':self.handover()
                        else:
                            self.phase='player';self.game.irq_phase=self.irq_phase;self.game.last_zap=bool(zap)
                elif self.phase=='press_start':
                    self.timer-=1
                    if self.timer<=0:self.show_ladder()
        if was_player:
            self.game.frame(fire,zap);self.audio_frame=self.game.audio_frame
            if self.game.mode in ('gameover','turn_end'):
                self.end_turn()
    def localized(self,name,palette=PALETTE,number=None,width=2):
        return literal(name,palette,number,width,language=self.game.language)
    def cabinet_info(self,palette):
        name='MCMODE' if self.freeplay else {'1c1c':'MCMOD2','2c1c':'MCMOD3','1c2c':'MCMOD1','free':'MCMODE'}[self.game.coin_meter.coinage]
        lines=self.localized(name,palette)
        if self.game.minimum==2 and not self._tick&32:lines+=self.localized('M2GAME',palette)
        elif self.game.bonus_interval:lines+=self.localized('MBOLIF',palette,self.game.bonus_interval,6)
        return lines+self.localized('MATARI',palette)+self.localized('MCREDI',palette,2 if self.freeplay else min(40,self.credits))
    def info_segments(self):
        palette=PALETTE
        name,score=self.scores.rows[0]
        lines=score_segments(self.final_scores[0] if self.final_scores else self.last_score,0,0,palette,high_score=score,initials=name,score_scale=1,second=(self.final_scores[1],0) if self.final_scores and self.final_scores[1] else None,active=-1)
        name='MGAMOV' if self._tick&0x20 else 'MPRESS' if self.game.can_start() else 'MINSER'
        lines+=message_segments(name,palette,language=self.game.language)
        lines+=self.cabinet_info(palette)
        return lines
    def segments(self):
        if self.phase=='player':return self.game.segments()
        if self.phase=='skill':return self.skill.segments(self.player_index,PALETTE,self.game.language)
        if self.phase in ('handover','player_over'):
            palette=self.game.well.palette
            lines=message_segments('MPLAY' if self.phase=='handover' else 'MGAMOV',palette,y_override=None if self.phase=='handover' else 0xc0,language=self.game.language)
            return lines+self.localized('MPLAYR',palette,self.player_index+1,1)+self.cabinet_info(palette)
        if self.phase=='boom':return self.celebration.segments()
        if self.phase=='initials':
            palette=self.game.well.palette;name,score=self.scores.rows[0]
            lines=score_segments(self.final_scores[0] if self.final_scores else self.last_score,0,self.game.level,palette,high_score=score,initials=name,score_scale=0 if self.player_index==0 else 1,second=(self.final_scores[1],0) if self.final_scores else None,active=self.player_index)
            lines+=self.localized('MPLAYR_ENTRY',palette,self.player_index+1,1 if self.final_scores else 2)
            for msg in ('MENTER','MPRMOV_ENTRY','MPRFIR_ENTRY','MATARI'):lines+=self.localized(msg,palette)
            return lines+ladder_segments(palette,self.scores.rows,self.rank,self.game.language)
        if self.phase=='logo':return self.logo_frame
        if self.phase=='ladder':
            lines=self.info_segments()+ladder_segments(PALETTE,self.scores.rows,language=self.game.language)
            ranks=self.ranks if self.final_scores else [self.rank]
            if any(ranks):
                lines+=self.localized('MRANK',PALETTE,99,2)
                for i,rank in enumerate(ranks):
                    if not rank:continue
                    p=Pen();p.color=PALETTE[3];p.move(-0xc0,-0x100-0x40*i);p.text(digits(min(99,rank),2));p.lines.append(Segment((p.x,p.y),(p.x,p.y),p.color,10));p.move(64,0);p.color=PALETTE[0];p.text(f'{dict(english="PLAYER",french="JOUEUR",german="SPIELER",spanish="JUGADOR")[self.game.language]} {i+1}');lines+=p.lines
            return lines
        if self.phase=='press_start':return self.info_segments()+message_segments('MPRESS',PALETTE,0,self.game.language)
        lines=self.demo.segments()+self.info_segments()
        if self.demo.mode=='spike_warning':lines+=message_segments('MSPIKE',PALETTE,language=self.game.language)
        return lines
    def hud(self):
        name,score=self.scores.rows[0]
        if self.phase in ('handover','player_over'):
            a,b=self.players
            return score_segments(a.combat.score if a.combat else 0,a.lives,0,self.game.well.palette,score,name,0 if self.player_index==0 else 1,(b.combat.score if b.combat else 0,b.lives),self.player_index)
        return hud_segments(self.game,high_score=score,initials=name,players=self.players if len(self.players)==2 else None,active=self.player_index) if self.phase=='player' else []
