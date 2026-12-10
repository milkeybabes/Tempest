import unittest
from tempest.combat import FirstWave,Fuseball,Spiker,Tanker
from tempest.geometry import Well,NEAR,FAR
from tempest.game import Game,Shot

class FuseTests(unittest.TestCase):
    def test_contours(self):
        for level,n,s,tip in zip(range(11,17),(27,24,26,28,30,27),(-672,-672,-704,-736,-768,-768),(176,168,160,160,160,168)):
            w=FirstWave(level=level)
            self.assertEqual((len(w.nymphs),w.speed,w.spikes[0],w.max_shots),(n,s,tip,3))
            for i in range(10):w.spawn(i%w.lanes)
            f=[e for e in w.enemies if isinstance(e,Fuseball)]
            self.assertEqual(len(f),1);self.assertEqual(f[0].speed,s*2)
            self.assertLessEqual(sum(isinstance(e,Spiker) for e in w.enemies),3)
            self.assertLessEqual(sum(isinstance(e,Tanker) for e in w.enemies),2)
    def test_spoke_and_crossing(self):
        w=FirstWave(level=11);f=Fuseball(2,100*256)
        self.assertFalse(f.occupied());f.begin_cross(w,2)
        self.assertEqual(len(f.occupied()),1);depth=f.depth;goal=f.goal
        for _ in range(28):f.move(w,9)
        self.assertEqual((f.lane,f.depth,f.goal,f.descending),(goal,depth,None,True))
        self.assertFalse(f.occupied())
    def test_scores(self):
        w=FirstWave(level=11);f=Fuseball(2,100*256);w.enemies=[f];w.kill(f)
        self.assertIn(w.score,(250,500,750));self.assertFalse(w.enemies)
        w.score=0;w.enemies=[f];w.kill(f,zapped=True);self.assertEqual(w.score,150)
    def test_no_fire(self):
        w=FirstWave(level=11);w.nymphs=[];w.enemies=[Fuseball(3,180*256)]
        for _ in range(100):w.update(0,[],invincible=True)
        self.assertFalse(w.shots)
    def test_rim_collision(self):
        w=FirstWave(level=11);f=Fuseball(2,NEAR*256,goal=3,progress=2,delay=3)
        self.assertTrue(f.move(w,2))
    def test_open_edge(self):
        for level in range(11,17):
            w=FirstWave(level=level)
            if w.lanes==15:
                for vertex,goal in ((0,1),(15,14)):
                    f=Fuseball(vertex);f.begin_cross(w,vertex)
                    self.assertEqual(f.goal,goal)
    def test_artwork(self):
        w=Well(11);poses=[w.fuseball(3,80,None,0,i) for i in range(4)]
        self.assertEqual(len(set(tuple(p) for p in poses)),4)
        for p in poses:self.assertEqual(len({s.color for s in p}),5)
        self.assertNotEqual(w.fuseball(3,80,4,4,0),poses[0])
    def test_live_smoke(self):
        for level in range(11,17):
            g=Game(level,invincible=True);g.begin()
            for i in range(1800):
                g.spin(3 if i//120%2 else -3);g.frame(fire=True,zap=i in (300,900));g.segments()
                if g.combat:
                    for e in g.combat.enemies:
                        if isinstance(e,Fuseball):self.assertIn(e.lane,range(16))
                if g.mode=='milestone':break
