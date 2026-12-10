"""Dual POKEY synthesis adapted from supplied reference sound model.
The native sequencer supplies register snapshots at IRQ boundaries.
Only the AUDCTL=0 modes used by ALSOUN are needed.
"""
import numpy as np

CLOCK = 1_512_000
BASE_DIV = 28                       # 64 kHz base clock


def _poly17():
    mask = 0x1FFFF; lfsr = mask; out = []
    for _ in range(mask):
        in8 = ((lfsr >> 8) ^ (lfsr >> 13)) & 1
        inb = lfsr & 1
        lfsr >>= 1
        lfsr = (lfsr & 0xFF7F) | (in8 << 7)
        lfsr = (inb << 16) | lfsr
        out.append(lfsr)
    return out

def _poly9():
    mask = 0x1FF; lfsr = mask; out = []
    for _ in range(mask):
        inb = ((lfsr >> 0) ^ (lfsr >> 5)) & 1
        lfsr = (lfsr >> 1) | (inb << 8)
        out.append(lfsr)
    return out

POLY17 = _poly17()
POLY9 = _poly9()


def _make_polys():
    def p45(size, xorbit):           # MAME poly_init_4_5
        mask = (1 << size) - 1; lfsr = 0; out = []
        for _ in range(mask):
            lfsr = ((lfsr << 1) | (((lfsr >> (size - 1)) ^ (lfsr >> xorbit) ^ 1) & 1)) & mask
            out.append(lfsr & 1)
        return np.array(out, dtype=np.int8)
    return (p45(4, 2), p45(5, 2),
            np.array([v & 1 for v in POLY9], dtype=np.int8),
            np.array([v & 1 for v in POLY17], dtype=np.int8))


P4, P5, P9, P17 = _make_polys()


class Channel:
    __slots__ = ('audf', 'audc', 'out', 'next_uf')
    def __init__(self):
        self.audf = 0; self.audc = 0; self.out = 0; self.next_uf = 0.0


class Voice:
    """Sound-relevant state of one POKEY."""
    def __init__(self):
        self.ch = [Channel() for _ in range(4)]
        self.skctl = 0
        self.audctl = 0

    def write(self, reg, v):
        if reg < 8:
            c = self.ch[reg >> 1]
            if reg & 1: c.audc = v
            else: c.audf = v
        elif reg == 8: self.audctl = v
        elif reg == 15: self.skctl = v

    def wave(self, c, a, b):
        """Step function (times, levels) of channel c over [a, b); advances its state."""
        vol = c.audc & 15
        if not (self.skctl & 3):                       # chip held in reset: silent, frozen
            return np.array([a]), np.array([0.0])
        period = (c.audf + 1) * BASE_DIV
        if c.next_uf < a:
            c.next_uf = a
        if c.next_uf < b:
            u = np.arange(c.next_uf, b, period)
            c.next_uf = float(u[-1]) + period
        else:
            u = np.empty(0)
        if c.audc & 0x10:                              # volume-only output
            return np.array([a]), np.array([float(vol)])
        level0 = float(vol * c.out)
        if len(u) == 0:
            return np.array([a]), np.array([level0])
        ui = u.astype(np.int64)
        gate = np.ones(len(u), dtype=bool) if (c.audc & 0x80) else P5[ui % 31].astype(bool)
        if c.audc & 0x20:                              # pure tone
            outs = (c.out ^ (np.cumsum(gate) & 1)).astype(np.int8)
        else:
            if c.audc & 0x40: src = P4[ui % 15]
            elif self.audctl & 0x80: src = P9[ui % 511]
            else: src = P17[ui % 131071]
            idx = np.maximum.accumulate(np.where(gate, np.arange(len(u)), -1))
            outs = np.where(idx >= 0, src[np.maximum(idx, 0)], c.out).astype(np.int8)
        c.out = int(outs[-1])
        return np.concatenate(([a], u)), np.concatenate(([level0], outs * float(vol)))


class Synth:
    def __init__(self, rate=44100):
        self.rate=rate; self.cps=CLOCK/rate
        self.voices=[Voice(),Voice()]
        for v in self.voices:v.write(15,7)
        self.t=0.;self.sample_index=0;self.clock=0;self.lp=self.dc=self.dc_in=0.;self.volume=.7
        self.events=[];self.previous=(0,)*16
    def render(self,snapshots):
        for regs in snapshots:
            if regs!=self.previous:
                self.events.append((self.clock,regs));self.previous=regs
            self.clock+=6144
        n=self.clock*self.rate//CLOCK-self.sample_index
        if n<=0:return np.empty(0,dtype=np.float32)
        bounds=(self.sample_index+np.arange(n+1))*self.cps;end=bounds[-1]
        acc=np.zeros(n);cur=self.t
        events=[e for e in self.events if e[0]<end]
        self.events=self.events[len(events):]
        pieces=[[[] for _ in range(4)] for _ in range(2)]
        for stop,regs in [*events,(end,None)]:
            if stop>cur:
                for j,v in enumerate(self.voices):
                    for k,c in enumerate(v.ch):pieces[j][k].append(v.wave(c,cur,stop))
                cur=stop
            if regs is not None:
                for j,v in enumerate(self.voices):
                    for k in range(8):v.write(k,regs[j*8+k])
        for p in pieces:
            for q in p:
                acc+=self._average(np.concatenate([x[0] for x in q]),np.concatenate([x[1] for x in q]),bounds)
        self.t=end;self.sample_index+=n
        return np.tanh(self._filter(acc/30.)*self.volume).astype(np.float32)

    @staticmethod
    def _average(times, levels, bounds):
        """Mean of a piecewise-constant signal over each [bounds[i], bounds[i+1])."""
        seg = np.diff(np.concatenate((times, [bounds[-1]])))
        cum = np.concatenate(([0.0], np.cumsum(levels * seg)))
        idx = np.clip(np.searchsorted(times, bounds, side='right') - 1, 0, len(times) - 1)
        integ = cum[idx] + levels[idx] * (bounds - times[idx])
        return np.diff(integ) / np.diff(bounds)

    def _filter(self, x):
        a = np.exp(-2 * np.pi * 7000 / self.rate)    # one-pole low-pass ~7 kHz
        y = np.empty_like(x); lp = self.lp
        for i in range(len(x)):
            lp = lp * a + x[i] * (1 - a); y[i] = lp
        self.lp = lp
        r = 0.995; z = np.empty_like(y); dci, dco = self.dc_in, self.dc   # DC blocker
        for i in range(len(y)):
            dco = y[i] - dci + r * dco; dci = y[i]; z[i] = dco
        self.dc_in, self.dc = dci, dco
        return z

