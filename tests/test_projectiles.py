import unittest
from tempest.geometry import Well,NEAR,FAR,WHITE,RED,beam,perspective_scale
from tempest.combat import FirstWave,EnemyShot

class ProjectileTests(unittest.TestCase):
    def test_original_shapes(self):
        w=Well(4)
        poses=[w.enemy_shot(3,NEAR,i) for i in range(4)]
        self.assertEqual(len(set(tuple(p) for p in poses)),4)
        for p in poses:
            self.assertEqual(len(p),8)
            self.assertTrue(all(s.a!=s.b and s.color==WHITE for s in p[:4]))
            self.assertTrue(all(s.a==s.b and s.color==RED for s in p[4:]))
        self.assertEqual(poses[0],w.enemy_shot(3,NEAR,4))
    def test_original_scale(self):
        self.assertEqual(perspective_scale(40,40),(1,1))
        self.assertEqual(perspective_scale(40,80),(2,2))
        self.assertEqual(perspective_scale(40,160),(3,4))
    def test_size(self):
        for level in range(1,17):
            w=Well(level)
            def radius(depth):
                cx,cy=beam(w.mid(2,depth))
                return max(abs(x-cx) for s in w.enemy_shot(2,depth,0) for x,y in (s.a,s.b))
            self.assertGreater(radius(NEAR),8)
            self.assertGreater(radius(NEAR),radius(80))
            self.assertGreater(radius(80),radius(FAR))
    def test_combat_renders_original_bullet(self):
        c=FirstWave();c.nymphs=[];c.enemies=[];c.shots=[EnemyShot(2,80*256)]
        w=Well(1)
        self.assertEqual(c.segments(w,3),w.enemy_shot(2,80,3))
