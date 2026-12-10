import unittest
from tempest.combat import FirstWave,Flipper,Spiker,Fuseball
from tempest.game import Game,Shot
from tempest.geometry import NEAR

class RimTests(unittest.TestCase):
    def flipper(self,w,lane,direction,depth=NEAR):
        e=w.make_flipper(lane,6,fp=depth*256,direction=direction)
        e.begin_jump();w.enemies=[e];return e
    def test_both_adjacent_lanes_and_directions(self):
        for level in (1,4,8,16):
            for lane,direction in ((3,1),(4,-1)):
                for shot_lane in (3,4):
                    w=FirstWave(level=level);self.flipper(w,lane,direction)
                    self.assertTrue(w.collide_shot(Shot(shot_lane)))
                    self.assertEqual(w.score,150)
    def test_wrap_and_open_boundary(self):
        w=FirstWave();self.flipper(w,15,1)
        self.assertTrue(w.collide_shot(Shot(0)))
        w=FirstWave(level=8);e=self.flipper(w,14,1)
        self.assertEqual(e.goal,13)
        self.assertFalse(w.collide_shot(Shot(0)))
    def test_wrong_lane_and_crouched_flipper(self):
        w=FirstWave();e=self.flipper(w,3,1)
        self.assertFalse(w.collide_shot(Shot(5)))
        e.angle=None
        self.assertFalse(w.collide_shot(Shot(3)))
        self.assertEqual(w.score,0)
    def test_launch_before_flip_lands(self):
        for level in (1,4,11):
            g=Game(level);g.begin();w=g.combat
            e=self.flipper(w,3,1);g.position=4*16
            # Arrange for a moving claw to enter the neighbouring lane at fire.
            g.position=5*16;g.accum=16
            g.logic(fire=True)
            self.assertNotIn(e,w.enemies);self.assertEqual(w.score,150)
            self.assertEqual(g.lives,3);self.assertFalse(g.shots)
    def test_mid_climb_spiker_and_fuseball(self):
        w=FirstWave(level=4);s=Spiker(3,100*256);w.enemies=[s];w.spikes[3]=100
        self.assertTrue(w.collide_shot(Shot(3,99)))
        self.assertEqual((w.score,w.spikes[3]),(50,100))
        w=FirstWave(level=11);f=Fuseball(3,100*256);w.enemies=[f]
        self.assertFalse(w.collide_shot(Shot(3,100)))
        f.goal=4;f.progress=3
        self.assertTrue(w.collide_shot(Shot(3,100)))
        self.assertIn(w.score,(250,500,750))
    def test_fuseball_still_invulnerable_at_rim(self):
        w=FirstWave(level=11);w.enemies=[Fuseball(3,NEAR*256,goal=4,progress=3)]
        self.assertFalse(w.collide_shot(Shot(3)))
