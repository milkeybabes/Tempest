"""Native ALSCO2/ALVROM score template and ALLANG English messages.
Original vector artwork stored as fixed-point line data, no runtime AVG.
The arcade executive supplies the current high score and initials; standalone
development games use the original initialized table entry.
"""
from .geometry import Segment,UNIT
from .hud_tables import GLYPHS,MESSAGES
from .skill_tables import BONUSES,BONUS_PICTURES
FIX=65536
DEFAULT_HIGH_SCORE=10101
DEFAULT_INITIALS='EJD'

def digits(value,width):
    return str(value%10**width).rjust(width,' ')

class Pen:
    def __init__(self):self.x=self.y=0.;self.scale=1;self.color=0;self.lines=[]
    def move(self,x,y):
        scale=UNIT*(2 if self.scale==0 else 1)
        self.x+=x*scale;self.y-=y*scale
    def text(self,text):
        for c in text:
            advance,lines=GLYPHS[self.scale,c]
            for x,y,X,Y,z in lines:
                self.lines.append(Segment((self.x+x/FIX,self.y+y/FIX),(self.x+X/FIX,self.y+Y/FIX),self.color,z))
            self.x+=advance/FIX
    def lives(self,count):
        for i in range(6):
            if i<count:self.text('*')
            else:self.x+=GLYPHS[self.scale,'*'][0]/FIX

def score_segments(score,lives,level,palette,high_score=DEFAULT_HIGH_SCORE,initials=DEFAULT_INITIALS,score_scale=0,second=None,active=0):
    # SCORES vector template; UPSCLI enlarges the current player's score and
    # removes the currently controlled claw from the spare-life count.
    p=Pen();p.color=palette[5];p.move(-0x1c0,0x16c);p.scale=score_scale
    p.text(digits(score,6));p.move(-0x90,0);p.scale=1;p.move(0,-0x10)
    p.color=palette[1];p.lives(max(0,min(6,lives-int(active==0))))
    p.move(-0x30,0x30);p.color=palette[5];p.text(digits(high_score,6))
    p.move(0,-0x24);p.color=palette[7];p.text(digits(level,2) if level else '  ')
    p.color=palette[5];p.move(-0x18,0x24);p.text(initials)
    if second is not None:
        score2,lives2=second
        p.scale=1;p.move(0x28,-0x20);p.scale=0 if active==1 else 1
        p.text(digits(score2,6));p.move(-0x90,0);p.scale=1;p.move(0,-0x10)
        p.color=palette[1];p.lives(max(0,min(6,lives2-int(active==1))))
    return p.lines

def message_segments(name,palette,y_override=None,language='english'):
    if language!='english':
        from .language_tables import LITERALS
        data,_,_=LITERALS[language][name]
        shift=0 if y_override is None else -(y_override-MESSAGES[name][2])*UNIT
        return [Segment((x/FIX,y/FIX+shift),(X/FIX,Y/FIX+shift),palette[c],z) for x,y,X,Y,c,z in data]
    text,x,y,scale,slot=MESSAGES[name];p=Pen();p.move(x,y if y_override is None else y_override);p.scale=scale;p.color=palette[slot];p.text(text);return p.lines

def hud_segments(game,high_score=DEFAULT_HIGH_SCORE,initials=DEFAULT_INITIALS,players=None,active=0):
    if not game.combat:return []
    palette=game.well.palette
    # Native death code decrements lives at the hit rather than after the
    # death display. The spare count is already the remaining reserves then.
    lives=game.lives+int(game.mode=='dying')
    lines=score_segments(game.combat.score,lives,game.level if game.mode!='gameover' else 0,palette,high_score=high_score,initials=initials)
    if players is not None:
        a,b=players
        def data(g):return (g.combat.score if g.combat else 0,g.lives+int(g.mode=='dying'))
        score1,lives1=data(a)
        lines=score_segments(score1,lives1,game.level if game.mode!='gameover' else 0,palette,high_score,initials,0 if active==0 else 1,data(b),active)
    if game.mode=='spike_warning':lines+=message_segments('MSPIKE',palette,language=game.language)
    elif game.mode=='approach':
        if game.arrival_bonus:
            pictures=BONUS_PICTURES
            if game.language!='english':
                from .language_tables import BONUS
                pictures=BONUS[game.language]
            lines += [Segment((x/FIX,y/FIX),(X/FIX,Y/FIX),palette[c],z) for x,y,X,Y,c,z in pictures[BONUSES.index(game.arrival_bonus)]]
        lines+=message_segments('MSUPZA',palette,language=game.language)+message_segments('MAPROA',palette,language=game.language)
    elif game.mode=='gameover':lines+=message_segments('MGAMOV',palette,language=game.language)
    return lines
