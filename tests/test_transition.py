import unittest
from tempest.game import Game
from tempest.geometry import Well,NEAR
from tempest.combat import Flipper
from tempest.transition import Starfield,center_step

class TransitionTests(unittest.TestCase):
    def cleared(self):
        g=Game();g.begin();g.combat.nymphs.clear();g.logic();return g
    def test_camera_travel(self):
        g=self.cleared();self.assertEqual(g.mode,'drop');n=0
        while g.mode=='drop':
            g.logic();n+=1
            if g.mode=='drop':self.assertEqual(g.well.eye_y,-24+g.claw_depth-NEAR)
            g.segments()
            self.assertLess(n,100)
        self.assertEqual((n,g.mode,g.level,g.well.eye_y),(47,'approach',2,-1536))
        self.assertTrue(any(g.stars.planes))
        for _ in range(62):g.logic();self.assertEqual(g.mode,'approach');g.segments()
        g.logic();self.assertEqual(g.mode,'combat')
        w=Well(2);self.assertEqual((g.well.eye_y,g.well.center_z),(w.eye_y,w.center_z))
        self.assertEqual(g.combat.tick,0)
    def test_stars(self):
        s=Starfield();s.start();self.assertEqual(s.planes,[0]*7+[240])
        for _ in range(4):s.update()
        self.assertEqual(s.planes[-2:],[240,212]);self.assertTrue(s.segments(Well(1)))
        s.growing=False
        for _ in range(40):s.update()
        self.assertFalse(any(s.planes))
    def test_center(self):self.assertEqual(center_step(-192,-224),-128)
    def test_zap_colours(self):
        g=Game();g.begin();g.combat.zap_timer=1;g.tick=7
        self.assertTrue(all(s.color==g.well.claw_color for s in g.segments()[:16]))
        g.tick=8;lines=g.segments();self.assertEqual(sum(s.color==g.well.claw_color for s in lines[:16]),2)
        self.assertTrue(all(s.color==g.well.color for s in lines[16:48]))
        g.combat.enemies=[Flipper(0)];g.tick=7;self.assertEqual(g.segments()[0].color,g.well.claw_color)
    def test_zap_inhibits_nymphs(self):
        g=Game();g.begin();w=g.combat;before=[n.count for n in w.nymphs];w.superzap(True);w.move_nymphs();self.assertEqual(before,[n.count for n in w.nymphs])
