import unittest
from tempest.combat import FirstWave, Flipper, Tanker, Spiker
from tempest.game import Game
from tempest.geometry import FAR,NEAR

class BlueWaves(unittest.TestCase):
    def test_contours(self):
        for level,n,s,shots,tip in zip(range(5,11),(20,22,20,24,27,29),(-512,-552,-592,-632,-648,-672),(4,3,3,4,4,3),(216,212,208,200,192,184)):
            w=FirstWave(level=level)
            self.assertEqual((len(w.nymphs),w.speed,w.max_shots,w.spikes[0],w.fire_delay),(n,s,shots,tip,80-3*(level-1)))
            self.assertTrue(all(1<=x.count<=255 for x in w.nymphs))
            for i in range(10):w.spawn(i%w.lanes)
            self.assertEqual(sum(isinstance(e,Spiker) for e in w.enemies),3 if level==5 else 4)
            self.assertEqual(sum(isinstance(e,Tanker) for e in w.enemies),1 if level==5 else 2)
    def test_cow(self):
        w=FirstWave(level=5);e=w.make_flipper(2,0,fp=150*256,direction=1)
        w.spikes[2]=100;e.move(9,[e],w.spikes);self.assertIsNone(e.angle)
        w.spikes[2]=0;e.move(9,[e],w.spikes);self.assertIsNotNone(e.angle)
    def test_avoid(self):
        w=FirstWave(level=10);e=w.make_flipper(5,0,direction=1)
        e.move(8,[e],w.spikes);self.assertEqual((e.direction,e.goal),(-1,4))
        for _ in range(100):
            e.move(8,[e],w.spikes)
            if e.angle is None:break
        self.assertEqual(e.climb_steps,4)
    def test_open_edges(self):
        for level in (8,9,10):
            w=FirstWave(level=level)
            self.assertEqual(w.lanes,15)
            for lane,direction,goal in ((0,-1,1),(14,1,13)):
                e=w.make_flipper(lane,0,direction=direction);e.begin_jump();self.assertEqual(e.goal,goal)
            for lane,expected in ((0,[0,1]),(14,[13,14])):
                t=Tanker(lane,100*256);w.enemies=[t];w.split(t);self.assertEqual([e.lane for e in w.enemies],expected)
            w.enemies=[];w.spawn(15);self.assertLess(w.enemies[0].lane,15)
    def test_progression(self):
        g=Game(4);g.begin()
        for level in range(4,33):
            self.assertEqual(g.level,level);self.assertEqual(g.mode,'combat')
            g.combat.nymphs=[];g.combat.enemies=[];g.combat.spikes=[0]*16
            g.logic()
            for _ in range(200):
                g.logic();g.segments()
                if g.mode in ('combat','milestone'):break
            self.assertEqual(g.level,level+1)
        self.assertEqual(g.mode,'combat')
    def test_full_motion_smoke(self):
        for level in range(5,11):
            g=Game(level,initial_lives=5);g.begin()
            for frame in range(3000):
                g.spin(2 if frame//110%2==0 else -2)
                g.frame(fire=True,zap=frame in (300,900));g.segments()
                if g.combat and g.level>=8:
                    self.assertTrue(all(0<=e.lane<g.well.lanes for e in g.combat.enemies))
                if g.mode=='gameover':g.begin()
