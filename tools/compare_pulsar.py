"""Optional source oracle for the supplied original Tempest reference build.
Run: python tools/compare_pulsar.py /path/to/tempest_py
The original CPU and assembled program are used ONLY by this development tool.
"""
import importlib.util
import pathlib
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from tempest.game import Game
from tempest.combat import FirstWave, Pulsar, Flipper, Tanker, Spiker, Fuseball

root=pathlib.Path(sys.argv[1]);spec=importlib.util.spec_from_file_location('atari_cpu',root/'tempest/cpu6502.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Bus:
    def __init__(self):
        self.mem=bytearray(65536);self.mem[0x9000:0xe000]=(root/'build/program_9000_dfff.bin').read_bytes()
    def read(self,a,cyc):return self.mem[a]
    def write(self,a,v,cyc):self.mem[a]=v
    def is_io(self,a):return False
    def is_ram(self,a):return True
bus=Bus();m=bus.mem;c=mod.CPU(bus)
def run(start,stop=0x8000,skip_sound=False,trap=None):
    c.pc=start;c.s=0xfd;c.d=0;c.i=1;m[0x1fe]=0xff;m[0x1ff]=0x7f
    for _ in range(10000):
        if c.pc==stop:return False
        if c.pc==trap:return True
        if skip_sound and c.pc==0x97b3:c.pc=0x97b6;continue
        c.step()
    raise AssertionError(hex(c.pc))

# MOVCUR: exact native movement against assembled original, without SBOING.
n=0
for level in (17,24):
    g=Game(level);g.begin();m[5]=0x80;m[0x111]=0x80 if g.well.open else 0
    for pos in range(240 if g.well.open else 256):
        for delta in [-128,-127,-64,-32,*range(-31,32),32,64,127]:
            m[0x50]=delta&255;m[0x51]=pos;m[0x200]=pos>>4;m[0x201]=((pos>>4)+1)&15
            run(0x9749,skip_sound=True)
            g.position=pos;g.accum=delta;g.move_player()
            assert (g.position,g.position>>4,((g.position>>4)+1)&15)==(m[0x51],m[0x200],m[0x201]),(level,pos,delta,g.position,m[0x51])
            n+=1
print('MOVCUR cases:',n)

# DSPWEL: run the actual SPOKST-building block B37E..B3D5.
n=0;w=FirstWave(level=17);m[0x106]=0;m[0x11c]=0;m[0x157]=0xa0
for lane in range(16):
    for kind,cls in enumerate((Flipper,Pulsar,Tanker,Spiker,Fuseball)):
        for phase in (-1,0,15):
            for depth in (0,16,159,160,240):
                for direction in (-1,0,1) if cls is Pulsar else (0,):
                    e=cls(lane,fp=depth*256);w.enemies=[e];w.pulse_phase=phase
                    m[0x148]=phase&255;m[0x2df]=depth;m[0x283]=kind;m[0x2b9]=lane;m[0x2cc]=(lane+1)&15
                    if direction:
                        e.direction=direction;e.begin_jump();m[0x283]|=0x80;m[0x2b9]=e.pivot;m[0x2cc]=0x80|e.angle
                    run(0xb37e,0xb3d6)
                    assert w.spoke_flags()==list(m[0x425:0x435]),(lane,kind,phase,depth,direction)
                    n+=1
print('DSPWEL flag cases:',n)

# JPULMO: stationary (not flipping) invaders away from rim, compare movement,
# direction reversal and the call to INPPSQ, stopping before death side effects.
n=0;w=FirstWave(level=17);w.enemies=[];m[0x202]=16;m[0x157]=0xa0
for phase in (-1,0,15):
    for depth in (32,100,158,159,160,161,162,180,220):
        for frac in (0,127,255):
            for down in (False,True):
                for lane in (3,4):
                    for nymphs in (False,True):
                        w=FirstWave(level=17);w.pulse_phase=phase
                        if not nymphs:w.nymphs.clear()
                        e=Pulsar(3,fp=depth*256+frac,descending=down,chase_left=40);w.enemies=[e]
                        m[0x148]=phase&255;m[0x2df]=depth;m[0x29f]=frac;m[0x283]=1;m[0x28a]=0x80 if down else 0;m[0x2b9]=3;m[0x2cc]=4
                        m[0x3ab]=int(nymphs);m[0x200]=lane;m[0x201]=(lane+1)&15
                        for i,vel in enumerate((w.speed,-352)):m[0x160+i]=vel&255;m[0x165+i]=(vel>>8)&255
                        c.x=0;hit=run(0x9cb6,trap=0xa347)
                        native_hit=e.move_pulse(w,lane)
                        assert (e.fp,e.descending,native_hit)==(m[0x2df]*256+m[0x29f],bool(m[0x28a]&0x80),hit),(phase,depth,frac,down,lane,nymphs)
                        n+=1
print('JPULMO movement and damage cases:',n)
