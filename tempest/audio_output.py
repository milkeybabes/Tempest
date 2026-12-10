"""Bounded pygame mixer streaming; synth time is driven only by game IRQs."""
from collections import deque
import numpy as np
from .pokey import Synth

class AudioOutput:
    def __init__(self,pygame):
        self.pg=pygame
        if not pygame.mixer.get_init():pygame.mixer.init(44100,-16,1,512)
        rate,size,channels=pygame.mixer.get_init()
        if size!=-16 or channels not in (1,2):raise RuntimeError('Requires signed 16-bit mono or stereo mixer')
        self.rate=rate;self.channels=channels
        self.channel=pygame.mixer.Channel(0);self.pending=deque(maxlen=6);self.synth=Synth(rate)
        self.suspended=False
    def reset(self):
        self.channel.stop();self.pending.clear();self.synth=Synth(self.rate);self.suspended=False
    def push(self,snapshots):
        self.suspended=False
        pcm=self.synth.render(snapshots)
        if not len(pcm):return
        data=(np.clip(pcm,-1,1)*32767).astype(np.int16)
        if self.channels==2:data=np.repeat(data[:,None],2,axis=1)
        self.pending.append(self.pg.sndarray.make_sound(np.ascontiguousarray(data)))
        self.pump()
    def pump(self):
        if not self.pending:return
        if not self.channel.get_busy():self.channel.play(self.pending.popleft())
        if self.pending and self.channel.get_queue() is None:self.channel.queue(self.pending.popleft())
    def suspend(self):
        if not self.suspended:
            self.channel.stop();self.pending.clear();self.suspended=True
