"""Audition the original sound envelopes without playing a game."""
import argparse
from .sound import Sequencer,EFFECTS
from .pokey import Synth
import numpy as np

NAMES={'LO':'Claw movement','EX':'Enemy explosion','LA':'Player fire','PU':'Pulsation','WP':'Special score / bonus','DI':'Player death','T2':'Tube descent','T3':'Space travel','ES':'Enemy shot','EL':'Spike trimming','SL':'Slam switch','S3':'Three-second warning','PO':'Pulsation off'}

def main():
    p=argparse.ArgumentParser();p.add_argument('effect',nargs='?',choices=tuple(EFFECTS));a=p.parse_args()
    import pygame
    pygame.mixer.init(44100,-16,1,512,allowedchanges=0)
    try:
        for name in ([a.effect] if a.effect else EFFECTS):
            print(f'{name}: {NAMES[name]}',flush=True)
            seq=Sequencer();seq.start(name);synth=Synth();regs=[]
            for tick in range(1200):
                if name=='PU' and tick==40:seq.start('PO')
                if name=='T2' and tick==100:seq.start('T3')
                regs.append(seq.step())
                if not any(seq.channels):break
            regs.extend([tuple(seq.registers)]*30)
            pcm=synth.render(regs);snd=pygame.sndarray.make_sound(np.ascontiguousarray((np.clip(pcm,-1,1)*32767).astype(np.int16)));ch=snd.play()
            while ch and ch.get_busy():pygame.time.wait(10)
            pygame.time.wait(250)
    finally:pygame.mixer.quit()

if __name__=='__main__':main()
