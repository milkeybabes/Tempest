import unittest
from tempest.combat import FirstWave,Flipper,EnemyShot,Fuseball
from tempest.enemy_explosion import Burst
from tempest.game import Shot
from tempest.geometry import Well,NEAR

class EnemyExplosionTests(unittest.TestCase):
    def test_original_stages(self):
        w=Well(1);b=Burst(3,NEAR)
        widths=[]
        for age in (3,6,9,12,15):
            b.age=age;segments=b.segments(w);self.assertEqual(len(segments),8)
            widths.append(max(p[0] for s in segments for p in (s.a,s.b))-min(p[0] for s in segments for p in (s.a,s.b)))
        for a,c in zip(widths,[widths[0],2*widths[0],4*widths[0],8*widths[0],8*widths[0]]):self.assertAlmostEqual(a,c)
        b.age=18;self.assertFalse(b.segments(w))
    def test_depth_scaling(self):
        w=Well(1)
        def width(depth):
            points=[p[0] for s in Burst(3,depth,12).segments(w) for p in (s.a,s.b)]
            return max(points)-min(points)
        self.assertGreater(width(NEAR),width(80));self.assertGreater(width(80),width(240))
    def test_both_rim_flip_directions(self):
        for lane,direction in ((3,1),(4,-1),(15,1),(0,-1)):
            w=FirstWave();e=w.make_flipper(lane,6,fp=NEAR*256,direction=direction);e.begin_jump();w.enemies=[e]
            self.assertTrue(w.collide_shot(Shot(lane)));self.assertEqual((w.bursts[0].lane,w.bursts[0].depth),(lane,NEAR))
    def test_bullet_interception(self):
        w=FirstWave();w.shots=[EnemyShot(3,100*256)];self.assertTrue(w.collide_shot(Shot(3,100)))
        self.assertEqual((w.bursts[0].kind,w.bursts[0].depth),(0,100))
    def test_slot_replacement(self):
        w=FirstWave()
        for i in range(8):w.add_burst(i,100)
        w.bursts[-1].age=12;w.add_burst(10,100)
        self.assertEqual(len(w.bursts),8);self.assertEqual((w.bursts[-1].slot,w.bursts[-1].lane),(0,10))
    def test_fuse_score_picture(self):
        w=FirstWave(level=11);f=Fuseball(3,100*256,goal=4,progress=3);w.enemies=[f];w.kill(f)
        b=w.bursts[0];self.assertEqual(b.kind,2+(w.score-250)//250)
        self.assertEqual(b.limit,32);self.assertTrue(b.segments(Well(11)))
        for _ in range(10):w.advance_bursts()
        self.assertTrue(w.bursts);w.advance_bursts();self.assertFalse(w.bursts)
