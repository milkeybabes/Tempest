"""Optional development oracle: python tools/compare_sound.py /path/to/tempest_py."""
import importlib.util,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tempest.sound import Sequencer,EFFECTS
root=Path(sys.argv[1]);spec=importlib.util.spec_from_file_location('atari_cpu',root/'tempest/cpu6502.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Bus:
    def __init__(self):
        self.mem=bytearray(65536);self.mem[0x9000:0xe000]=(root/'build/program_9000_dfff.bin').read_bytes()
    def read(self,a,cyc):return self.mem[a]
    def write(self,a,v,cyc):self.mem[a]=v
    def is_io(self,a):return False
    def is_ram(self,a):return True

def run(c,addr):
    c.pc=addr;c.s=0xfd;c.d=0;c.i=1;c.mem[0x1fe]=0xff;c.mem[0x1ff]=0x7f
    for _ in range(10000):
        if c.pc==0x8000:return
        c.step()
    raise AssertionError(hex(c.pc))

def check(schedule,ticks,playing=True):
    b=Bus();c=mod.CPU(b);b.mem[5]=0x80 if playing else 0;b.mem[0xbf]=255
    native=Sequencer();count=0
    for t in range(ticks):
        for key in schedule.get(t,()):
            c.a=list(EFFECTS).index(key)*16+15;run(c,0xccc7 if key=='SL' else 0xccc3);native.start(key,playing)
        run(c,0xcd0a);actual=tuple(b.mem[0x60c0:0x60c8]+b.mem[0x60d0:0x60d8]);expected=native.step()
        assert actual==expected,(t,actual,expected);count+=16
    return count
n=sum(check({0:[k]},1200) for k in EFFECTS)
from random import Random
r=Random(123);n+=check({t:[r.choice(list(EFFECTS))] for t in range(0,3000,7)},3000)
n+=check({0:['LA','EX','SL']},1200,False)
print('MODSND register comparisons:',n)
