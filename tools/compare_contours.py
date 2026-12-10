"""Compare the later native contour tables against the original assembled CONTOUR.
Usage: python tools/compare_contours.py /path/to/tempest_py
Reference CPU is development-only, not part of the native game.
"""
import importlib.util, pathlib, sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from tempest.contours import late_contour
root=pathlib.Path(sys.argv[1]);spec=importlib.util.spec_from_file_location('atari_cpu',root/'tempest/cpu6502.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Bus:
    def __init__(self):
        self.mem=bytearray(65536);self.mem[0x9000:0xe000]=(root/'build/program_9000_dfff.bin').read_bytes()
    def read(self,a,cyc):return self.mem[a]
    def write(self,a,v,cyc):self.mem[a]=v
    def is_io(self,a):return False
    def is_ram(self,a):return True

def read(level,random=0,option=0):
    bus=Bus();m=bus.mem;c=mod.CPU(bus);m[0x9f]=level-1;m[0x60da]=random;m[0x16a]=option
    c.pc=0x92c5;c.s=0xfd;c.d=0;c.i=1;m[0x1fe]=0xff;m[0x1ff]=0x7f
    for _ in range(30000):
        if c.pc==0x8000:break
        c.step()
    else:raise AssertionError(hex(c.pc))
    def signed(lo,hi):return m[lo]+256*(m[hi]-256)
    return dict(speed=signed(0x160,0x165),shot_speed=signed(0x120,0x118),spiker_speed=signed(0x163,0x168),hit_range=m[0x151],fire_delay=m[0x119],max_shots=m[0x11a]+1,nymphs=m[0x15b],spike_tip=m[0x15a],minima=tuple(m[0x129:0x12e]),maxima=tuple(m[0x12e:0x133]),carriers=tuple(('', 'flipper','pulsar','fuseball')[x] for x in m[0x149:0x14d]),pulse_range=m[0x157],pulse_step=m[0x147],pulse_chase=m[0xb2],pulsars_fire=bool(m[0x16d]),fuse_frequency=m[0x15f],fuse_flags=m[0x159],rim_steps=m[0xb3])
if __name__=='__main__':
    n=0
    for display,level,random in [(i,i,0) for i in range(33,99)]+[(99,i,i-65) for i in range(65,97)]:
        native=late_contour(level);actual=read(display,random)
        for k,v in actual.items():
            assert getattr(native,k)==v,(display,level,k,getattr(native,k),v)
            n+=1
    print(f'{n} contour parameter comparisons passed')
