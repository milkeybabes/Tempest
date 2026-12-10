"""Host input sensitivity, separate from Atari's original spinner limits."""
from dataclasses import dataclass
import math

SENSITIVITIES=(0.25,0.5,0.75,1,1.25,1.5,2,2.5,3,4,5,6,8,10,12,16,20,24,32,48,64)


def sensitivity(value):
    value=float(value)
    if not math.isfinite(value) or not SENSITIVITIES[0]<=value<=SENSITIVITIES[-1]:
        raise ValueError('spinner sensitivity must be between 0.25 and 64')
    return value


def step_sensitivity(value,direction):
    if direction>0:
        return next((s for s in SENSITIVITIES if s>value),SENSITIVITIES[-1])
    if direction<0:
        return next((s for s in reversed(SENSITIVITIES) if s<value),SENSITIVITIES[0])
    return value


@dataclass
class SpinnerInput:
    mouse_fraction:float=0.0
    key_fraction:float=0.0

    def counts(self,dx=0,wheel=0,direction=0,dt=0,mouse_speed=1.0,key_speed=8.0):
        # Wheel retains the original 16-count/notch default. Both mouse
        # input paths share the multiplier; keyboard speed is independent.
        self.mouse_fraction+=(dx-wheel*16)*mouse_speed
        self.key_fraction+=direction*key_speed*60*dt
        mouse=int(self.mouse_fraction); self.mouse_fraction-=mouse
        key=int(self.key_fraction); self.key_fraction-=key
        return mouse+key

    def reset(self):
        self.mouse_fraction=self.key_fraction=0.0
