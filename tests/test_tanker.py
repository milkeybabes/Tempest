import unittest
from tempest.combat import FirstWave,Flipper,Tanker
from tempest.game import Game,Shot
from tempest.geometry import Well,NEAR,FAR,RED,BLUE

class TankerTests(unittest.TestCase):
    def test_contour(self):
        w=FirstWave(level=3)
        self.assertEqual((len(w.nymphs),w.speed,w.shot_speed,w.fire_delay),(15,-432,-944,74))
        self.assertTrue(w.spawn(2));self.assertIsInstance(w.enemies[0],Tanker)
        self.assertTrue(w.spawn(3));self.assertTrue(w.spawn(4));self.assertFalse(w.spawn(5))
    def test_shot_splits(self):
        w=FirstWave(level=3);w.nymphs=[];w.enemies=[Tanker(0,100*256,slot=6)]
        shots=[Shot(0,98)];w.update(8,shots)
        self.assertEqual(w.score,100);self.assertFalse(shots)
        self.assertEqual([(e.lane,e.direction) for e in w.enemies],[(15,-1),(1,1)])
        self.assertTrue(all(e.spiral for e in w.enemies));self.assertEqual(len({e.slot for e in w.enemies}),2)
    def test_near_rim_split(self):
        w=FirstWave(level=3);w.nymphs=[];w.enemies=[Tanker(4,32*256)]
        w.update(8,[])
        self.assertEqual(w.score,0);self.assertEqual([e.lane for e in w.enemies],[3,5]);self.assertTrue(all(not e.spiral for e in w.enemies))
    def test_zap_no_split(self):
        w=FirstWave(level=3);w.enemies=[Tanker(4,100*256)];w.superzap(True)
        for _ in range(3):w.superzap(False)
        self.assertEqual(w.score,100);self.assertFalse(w.enemies)
    def test_spiral(self):
        w=FirstWave(level=3);e=w.make_flipper(3,0,direction=1)
        e.move(8,[e]);e.move(8,[e]);self.assertIsNotNone(e.angle)
        depth=e.fp;e.move(8,[e]);self.assertEqual(e.fp,depth+w.speed)
        for _ in range(400):
            e.move(8,[e])
            if e.at_rim:break
        self.assertTrue(e.at_rim)
    def test_tanker_art(self):
        lines=Well(3).tanker(2,80);self.assertEqual(len(lines),17);self.assertTrue(all(s.color==RED&BLUE for s in lines))
    def test_progression(self):
        g=Game(2);g.begin();g.combat.nymphs=[];g.logic()
        for _ in range(130):g.logic()
        self.assertEqual((g.level,g.mode),(3,'combat'))
        self.assertEqual(len(g.combat.nymphs)+len(g.combat.enemies),15)
    def test_progression_to_four(self):
        g=Game(3);g.begin();g.combat.nymphs=[];g.logic()
        for _ in range(130):g.logic()
        self.assertEqual((g.level,g.mode),(4,'combat'))
