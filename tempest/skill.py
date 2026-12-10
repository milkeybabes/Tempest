"""ALWELG INIRA0/INIRAT/PRORAT and ALSCO2 GETCUR/RQRDSP.
The static beam data is extracted from the original assembled display routine.
"""
from .skill_tables import LEVELS,BONUSES,HEADS,WINDOWS,TIMES,CURSORS
from .geometry import Segment
from .highscore import signed

SECOND=20 # original TIMHIS reload (DEC then negative test)

def maximum_index(last_completed=0,high_score=0,score_unlock=False,sales=False):
    minimum=4+sum(high_score>=n for n in (300000,500000,700000)) if score_unlock else 4
    if sales:minimum=27
    return max(minimum,max((i for i,level in enumerate(LEVELS) if level<=last_completed),default=0))

class SkillSelection:
    def __init__(self,maximum=4):
        self.maximum=maximum;self.index=0;self.left=0;self.phase=0
        self.pending=self.counts=0;self.seconds=10;self.fraction=SECOND-1
        self.done=False
    @property
    def level(self):return LEVELS[self.index]
    @property
    def bonus(self):return BONUSES[self.index]
    def spin(self,counts):self.pending=max(-240,min(240,self.pending+int(counts)))
    def sample(self):
        step=max(-7,min(7,self.pending));self.pending-=step;self.counts=signed(self.counts+step)
    def update_cursor(self):
        counts=signed(self.counts);total=self.phase+((counts<<3)&255)
        self.index=max(0,min(self.maximum,self.index+(total>>8)-(counts<0)))
        self.phase=total&255;self.counts=0
    def scroll(self):
        # RQRDSP moves the five-column window one step on reaching an edge.
        # At HIRATE itself the original can expose one additional (unselectable) column.
        if self.index<=self.left and self.left>0:self.left-=1
        elif self.left+4<=self.maximum and self.index>=self.left+4:self.left+=1
    def update(self,confirm=False,sound=None,start=False):
        self.fraction-=1
        if self.fraction<0:
            self.fraction=SECOND;self.seconds-=1
            if self.seconds==3 and sound:sound.start('S3')
        self.update_cursor()
        if self.seconds<0 or confirm or (start and self.seconds<8):self.done=True
        self.scroll()
    def segments(self,player,palette,language='english'):
        if language=='english':heads,windows,times=HEADS,WINDOWS,TIMES
        else:
            from .language_tables import SKILL
            heads,windows,times=SKILL[language]
        data=heads[player]+windows[self.left]+times[max(0,self.seconds)]+CURSORS[self.index-self.left]
        return [Segment((x/65536,y/65536),(X/65536,Y/65536),palette[c],z) for x,y,X,Y,c,z in data]
