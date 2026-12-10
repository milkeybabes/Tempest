"""Native medium-difficulty parameters for the later ALWELG CONTOUR records.
The 6502 arithmetic wraps each byte before TIMES8 sign extension.
"""
from dataclasses import dataclass

def velocity(raw):
    return ((raw & 255)-256)*8

@dataclass(frozen=True)
class Contour:
    level:int
    speed:int
    shot_speed:int
    spiker_speed:int
    hit_range:int
    fire_delay:int
    max_shots:int
    nymphs:int
    spike_tip:int
    minima:tuple
    maxima:tuple
    carriers:tuple
    pulse_range:int
    pulse_step:int
    pulse_chase:int
    pulsars_fire:bool
    fuse_frequency:int
    fuse_flags:int
    rim_steps:int

def late_contour(level):
    assert 33<=level<=98
    raw=(-108-3*(level-33) if level<=39 else -110-(level-40) if level<=48 else -120-(level-49) if level<=64 else -160 if level%2 else -191)
    speed=velocity(raw)
    nymphs=27 if level<=39 else 29+level-40 if level<=48 else 31+level-49 if level<=64 else 35+level-65 if level<=80 else 43+level-81
    return Contour(level,speed,velocity(raw-64),velocity(raw-(40 if level<=48 else 48)),(~(speed>>8)+13)//2,20 if level<=64 else 10,3 if level<=64 else 4,nymphs,(0,0,0,0xe0,0xd8,0xd4,0xd0,0xc8,0xc0,0xb8,0xb0,0xa8,0xa0,0xa0,0xa0,0xa8)[(level-1)&15],(0,1,1,int(35<=level<=39 or level>=44),1),(5,3,2 if level<=44 else 3,int(level>=43),4 if level<=39 else 3),('flipper','flipper','fuseball' if level<=40 else 'pulsar','flipper' if level<=48 else 'fuseball'),0xa0 if level<=64 else 0xc0,4 if level<=48 else 6 if level<=64 else 8,20-(level-33) if level<=39 else 20 if level%2==0 else 10,level>=60,192 if level<=39 else 192+level-40 if level<=64 else 230,(0x40 if level%2 else 0xc0) if level<=48 else 0xc0,3)
