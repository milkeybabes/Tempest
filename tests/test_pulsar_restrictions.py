import unittest
from tempest.game import Game
from tempest.combat import FirstWave, Pulsar, Flipper, Tanker, Spiker, Fuseball
from tempest.geometry import WHITE, NEAR

class PulsarRestrictions(unittest.TestCase):
    def test_only_pulsars_set_flags(self):
        w=FirstWave(level=17)
        w.enemies=[Flipper(2),Tanker(3),Spiker(4),Fuseball(5)]
        self.assertEqual(w.spoke_flags(),[0]*16)
    def test_dormant_and_active(self):
        w=FirstWave(level=17);e=Pulsar(15,fp=100*256);w.enemies=[e]
        for phase,depth,expected in [(-1,100,1),(0,160,1),(0,159,3)]:
            w.pulse_phase=phase;e.fp=depth*256
            f=w.spoke_flags();self.assertEqual((f[15],f[0]),(0x80|expected,expected))
            self.assertFalse(any(f[1:15]))
    def test_flip_pivot_only(self):
        w=FirstWave(level=17);w.pulse_phase=3
        for direction in (-1,1):
            e=Pulsar(4,fp=100*256,direction=direction);e.begin_jump();w.enemies=[e]
            f=w.spoke_flags();self.assertEqual(f[e.pivot],0x81);self.assertEqual(sum(f),0x81)
    def test_overlapping_pulsars(self):
        w=FirstWave(level=17);w.pulse_phase=3
        w.enemies=[Pulsar(3,fp=100*256),Pulsar(4,fp=200*256)]
        self.assertEqual(w.spoke_flags()[3:6],[0x83,0x83,1])
    def test_cross_dormant_gap(self):
        g=Game(17);g.begin();w=g.combat;w.nymphs=[];w.pulse_phase=-30
        w.enemies=[Pulsar(3,fp=100*256)];g.position=0x2f;g.accum=-16
        g.logic();self.assertEqual(g.position>>4,3);self.assertEqual(g.mode,'combat')
    def test_cross_active_gap(self):
        for invincible in (False,True):
            g=Game(17,invincible=invincible);g.begin();w=g.combat;w.nymphs=[];w.pulse_phase=3
            w.enemies=[Pulsar(3,fp=100*256)];g.position=0x2f;g.accum=-16
            g.logic();self.assertEqual(g.position>>4,3);self.assertEqual(g.mode,'combat' if invincible else 'dying')
            if not invincible:self.assertEqual(g.death.kind,'pulsar')
    def test_palette_and_rim(self):
        g=Game(17);g.begin();w=g.combat;w.enemies=[Pulsar(3,fp=100*256)]
        rim=g.well.segments()[19];w.pulse_phase=3
        for tick,color in [(0,WHITE),(1,g.well.claw_color)]:
            g.tick=tick;lines=g.segments();self.assertEqual([s.color for s in lines[3:5]],[color]*2);self.assertNotIn(rim,lines)
    def test_rim_arrival_electrical_death(self):
        g=Game(17);g.begin();w=g.combat;w.nymphs=[];w.pulse_phase=3
        w.enemies=[Pulsar(3,fp=(NEAR+1)*256)];g.position=0x30;g.logic()
        self.assertEqual(g.mode,'dying');self.assertEqual(g.death.kind,'pulsar')
