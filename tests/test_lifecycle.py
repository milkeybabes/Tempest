import unittest
from tempest.game import Game
from tempest.combat import FirstWave,Flipper,EnemyShot
from tempest.geometry import NEAR,FAR

class LifecycleTests(unittest.TestCase):
    def test_second_wave(self):
        w=FirstWave(level=2)
        self.assertEqual((len(w.nymphs),w.speed,w.shot_speed,w.fire_delay),(12,-392,-904,77))
        e=Flipper(0,direction=1,mid_flip=True,well_id=w.well_id,speed=w.speed)
        for _ in range(8):e.move(15,[e])
        d=e.fp;e.move(15,[e]);self.assertIsNotNone(e.angle)
        for _ in range(16):
            if e.angle is None:break
            e.move(15,[e]);self.assertEqual(e.fp,d)
        self.assertEqual(e.lane,1);self.assertIsNone(e.angle)
    def test_zap(self):
        w=FirstWave();w.enemies=[Flipper(i,slot=i) for i in range(4)]
        w.superzap(True)
        for _ in range(3):w.superzap(False)
        self.assertEqual([e.slot for e in w.enemies],[0,1,2]);self.assertEqual(w.score,150)
        for _ in range(20):w.superzap(False)
        self.assertFalse(w.enemies);self.assertEqual(w.score,600)
        w.enemies=[Flipper(i,slot=i) for i in range(3)]
        w.superzap(True)
        for _ in range(10):w.superzap(False)
        self.assertEqual(len(w.enemies),2);self.assertEqual(w.zap_uses,2)
        w.superzap(True);self.assertEqual(w.zap_timer,0)
    def test_respawn(self):
        g=Game();g.begin();w=g.combat
        w.score=450;w.zap_uses=1;w.nymphs=w.nymphs[:3];w.enemies=[Flipper(0)]
        w.shots=[EnemyShot(15,(NEAR+1)*256)];g.logic()
        self.assertEqual((g.lives,g.mode),(2,'dying'))
        for _ in range(60):
            if g.mode!='dying':break
            g.logic()
        self.assertEqual((g.mode,len(g.combat.nymphs),g.combat.score,g.combat.zap_uses),('ready',4,450,1))
        for _ in range(20):g.logic()
        self.assertEqual(g.mode,'combat')
    def test_progress(self):
        g=Game();g.begin();g.combat.score=900;g.combat.zap_uses=2;g.combat.nymphs=[]
        g.logic();self.assertEqual(g.mode,'drop')
        for _ in range(120):g.logic()
        self.assertEqual(g.level,2);self.assertEqual(g.combat.score,900);self.assertEqual(g.lives,3);self.assertEqual(g.combat.zap_uses,0)
    def test_game_over(self):
        g=Game(initial_lives=2);g.begin();g.lives=1;g.combat.shots=[EnemyShot(15,(NEAR+1)*256)]
        g.logic()
        for _ in range(60):
            if g.mode!='dying':break
            g.logic()
        self.assertEqual((g.lives,g.mode),(0,'gameover'))
    def test_short_zap_press(self):
        g=Game();g.begin();g.frame(zap=True);g.frame();g.frame()
        self.assertEqual(g.combat.zap_uses,1)
    def test_bonus(self):
        g=Game();g.begin();w=g.combat;w.score=19950;w.nymphs=[];w.enemies=[Flipper(0,slot=0)];w.zap_uses=1;w.zap_timer=3
        g.logic();self.assertEqual(g.lives,4)
