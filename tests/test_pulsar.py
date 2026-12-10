import unittest
from tempest.combat import FirstWave,Pulsar,Spiker,Tanker,Fuseball
from tempest.geometry import Well,NEAR,WHITE,YELLOW
from tempest.game import Game,Shot

class PulsarTests(unittest.TestCase):
    def test_red_contours(self):
        for level,cap in zip(range(17,33),(5,3,2,2,2,2,2,2,2,2,2,2,2,3,4,2)):
            w=FirstWave(level=level)
            self.assertEqual(w.max_pulsars,cap)
            self.assertEqual(len(w.nymphs),20+level-17 if level<=26 else 27)
            self.assertEqual(w.fire_delay,80-3*(level-1) if level<=20 else 20)
            self.assertEqual(w.speed,8*(-81-3*(level-17) if level<=25 else -99-3*(level-26)))
            for i in range(10):w.spawn(i%w.lanes)
            self.assertLessEqual(sum(isinstance(e,Pulsar) for e in w.enemies),cap)
            self.assertEqual(sum(isinstance(e,Tanker) for e in w.enemies),1)
            self.assertEqual(sum(isinstance(e,Fuseball) for e in w.enemies),int(22<=level<=25 or level>=27))
    def test_pulse_timer(self):
        w=FirstWave(level=17);seen=[]
        for _ in range(82):seen.append(w.pulse_phase);w.advance_pulse()
        self.assertEqual((min(seen),max(seen)),(-65,15))
        self.assertEqual(seen[1:11],[3,7,11,15,11,7,3,-1,-5,-9])
    def test_attack(self):
        for invincible,depth,lane,phase,expect in ((False,100,3,3,'hit'),(True,100,3,3,'playing'),(False,180,3,3,'playing'),(False,100,4,3,'playing'),(False,100,3,-15,'playing')):
            w=FirstWave(level=17);w.enemies=[Pulsar(3,fp=depth*256,slot=0,well_id=w.well_id)];w.pulse_phase=phase
            w.update(lane,[],invincible=invincible);self.assertEqual(w.status,expect)
    def test_art(self):
        w=Well(17);a,b=w.edge(3,100)
        poses=[w.pulsar(a,b,p) for p in (-64,-48,-32,-16,0)]
        self.assertEqual(len(set(map(tuple,poses))),5)
        self.assertEqual({s.color for s in poses[0]},{YELLOW});self.assertEqual({s.color for s in poses[-1]},{WHITE})
    def test_score(self):
        w=FirstWave(level=17);e=Pulsar(3,fp=100*256);w.enemies=[e];self.assertTrue(w.collide_shot(Shot(3,100)));self.assertEqual(w.score,200)
    def test_reversal_and_chase(self):
        w=FirstWave(level=17);e=Pulsar(3,fp=(NEAR+1)*256,well_id=w.well_id);w.enemies=[e];e.move_pulse(w,8)
        self.assertTrue(e.descending);self.assertFalse(e.rim_chaser)
        w.nymphs=[];e.move_pulse(w,8);e.move_pulse(w,8);e.move_pulse(w,8);self.assertTrue(e.rim_chaser)
    def test_spokes(self):
        g=Game(17);g.begin();w=g.combat;w.enemies=[Pulsar(3,fp=100*256)];w.pulse_phase=3
        lines=g.segments();self.assertEqual(lines[3].color,WHITE);self.assertEqual(lines[4].color,WHITE)
        w.pulse_phase=-10;self.assertEqual(g.segments()[3].color,g.well.color)
    def test_smoke(self):
        for level in range(17,33):
            g=Game(level,invincible=True);g.begin()
            for i in range(1000):
                g.spin(3 if i//100%2 else -3);g.frame(fire=True,zap=i in (300,700));g.segments()
                for e in g.combat.enemies:
                    self.assertTrue(0<=e.lane<16)
                if g.mode=='milestone':break
