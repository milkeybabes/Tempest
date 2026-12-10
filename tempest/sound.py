"""Native translation of ALSOUN SNDON/MODSND. No processor or ROM state."""
from dataclasses import dataclass
from .sound_tables import EFFECTS

@dataclass
class Envelope:
    groups:tuple
    index:int=-1
    frames:int=1
    count:int=1
    value:int=0

class Sequencer:
    def __init__(self):
        self.channels=[None]*16
        self.registers=[0]*16
    def start(self,name,playing=True):
        if not playing and name!='SL':return
        for index,groups in EFFECTS[name].items():
            self.channels[index]=Envelope(groups,value=self.registers[index])
    def step(self):
        """One MODSND call per hardware interrupt, descending half-channel order."""
        for i in range(15,-1,-1):
            e=self.channels[i]
            if e is None:continue
            e.frames=(e.frames-1)&255
            if e.frames:continue
            e.count=(e.count-1)&255
            if not e.count:
                e.index+=1
                if e.index==len(e.groups):
                    self.registers[i]=0;self.channels[i]=None;continue
                e.value,e.frames,_,e.count=e.groups[e.index]
            else:
                _,e.frames,delta,_=e.groups[e.index]
                value=(e.value+delta)&255
                e.value=(e.value&0xf0)|(value&15) if i&1 else value
            self.registers[i]=e.value
        return tuple(self.registers)
