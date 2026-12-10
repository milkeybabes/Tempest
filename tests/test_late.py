import unittest
from random import Random
from tempest.game import Game
from tempest.combat import FirstWave,Tanker,Flipper,Pulsar,Fuseball
from tempest.geometry import Well,NEAR,WHITE
from tempest.contours import late_contour

class LateWaves(unittest.TestCase):
    def test_contours(self):
        for level in range(33,99):
            w=FirstWave(level=level);c=late_contour(level)
            self.assertEqual((w.speed,w.shot_speed,w.spiker_speed,w.max_shots,len(w.nymphs)),(c.speed,c.shot_speed,c.spiker_speed,c.max_shots,c.nymphs))
            self.assertEqual(w.spikes[0],c.spike_tip)
        self.assertEqual(late_contour(35).maxima[3],0) # source literal 35 is hexadecimal
        self.assertEqual(late_contour(65).speed,-1280)
        self.assertEqual(late_contour(66).speed,-1528)
    def test_palette(self):
        for level,col in ((33,4),(49,3),(65,15),(81,7),(99,7)):
            well=Well(level);self.assertEqual(well.color,col);self.assertTrue(all(x.color==col for x in well.segments()))
    def test_carriers(self):
        for level,kind,cls in ((33,'fuseball',Fuseball),(41,'pulsar',Pulsar),(49,'fuseball',Fuseball),(49,'flipper',Flipper)):
            w=FirstWave(level=level);e=Tanker(4,100*256,contents=kind);w.enemies=[e];w.kill(e)
            self.assertEqual(len(w.enemies),2);self.assertTrue(all(type(x) is cls for x in w.enemies));self.assertEqual([x.lane for x in w.enemies],[3,5]);self.assertEqual(w.score,100)
            e=Tanker(4,100*256,contents=kind);w.enemies=[e];w.kill(e,zapped=True);self.assertFalse(w.enemies)
    def test_carrier_art(self):
        w=Well(49);base=w.tanker(4,100);self.assertEqual(len(w.tanker(4,100,'fuseball')),len(base)+4);self.assertEqual(len(w.tanker(4,100,'pulsar')),len(base)+4)
    def test_pulsar_range(self):
        for level,depth,expected in ((64,170,False),(65,170,True),(65,192,False)):
            w=FirstWave(level=level);w.pulse_phase=1;e=Pulsar(3,depth*256);self.assertEqual(e.potent(w),expected)
        self.assertFalse(FirstWave(level=59).pulsars_fire);self.assertTrue(FirstWave(level=60).pulsars_fire)
    def test_progression(self):
        g=Game(32,invincible=True,wave_rng=Random(10));g.begin();seen=set()
        for expected in list(range(32,99))+[99]*16:
            self.assertEqual(g.level,expected);self.assertEqual(g.mode,'combat');self.assertEqual(g.well.id,g.combat.well_id)
            if expected==99:
                self.assertTrue(65<=g.contour_level<=96);seen.add(g.well.id)
            g.combat.enemies.clear();g.combat.nymphs.clear();g.combat.spikes=[0]*16;g.logic()
            for _ in range(220):
                g.logic();g.segments()
                if g.mode=='combat':break
        self.assertEqual(g.level,99);self.assertGreater(len(seen),1)
    def test_respawn_99(self):
        g=Game(99,wave_rng=Random(9));g.begin();shape=g.well.id;c=g.contour_level;g.respawn();self.assertEqual((g.well.id,g.combat.well_id,g.contour_level),(shape,shape,c))
    def test_smoke(self):
        for level in (33,35,39,40,41,43,48,49,59,60,64,65,66,80,81,96,97,98,99):
            g=Game(level,invincible=True,wave_rng=Random(7));g.begin()
            for i in range(900):
                g.spin(3 if i//100%2 else -3);g.frame(fire=True,zap=i in (300,700));g.segments()
                self.assertTrue(all(0<=e.lane<(16 if isinstance(e,Fuseball) else g.well.lanes) for e in g.combat.enemies))
                self.assertLessEqual(len(g.combat.enemies),7)
