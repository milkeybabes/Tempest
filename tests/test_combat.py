import unittest
from tempest.combat import FirstWave,Flipper,EnemyShot,FLIPPER_SPEED,MAX_FLIPPERS
from tempest.game import Game,Shot
from tempest.geometry import Well,NEAR,FAR

class CombatTests(unittest.TestCase):
    def test_init(self):
        w=FirstWave(); self.assertEqual(len(w.nymphs),10)
        for n in w.nymphs:self.assertEqual(n.count,(n.slot*16|n.lane) or 15)
    def test_climb(self):
        e=Flipper(0);e.move(8,[e]);self.assertEqual(e.fp,FAR*256+FLIPPER_SPEED)
        for _ in range(162):e.move(8,[e])
        self.assertTrue(e.at_rim)
        self.assertEqual(e.direction,1)
        for _ in range(8):e.move(8,[e])
        self.assertEqual(e.lane,1);self.assertIsNone(e.angle)
    def test_flipper_shape(self):
        w=Well(1);a,b=w.edge(3,80);lines=w.flipper(a,b)
        self.assertEqual(len(lines),8);self.assertEqual(lines[0].a,lines[-1].b)
    def test_hit(self):
        w=FirstWave();w.nymphs=[];w.enemies=[Flipper(2,100*256)]
        shots=[Shot(2,98)];w.update(1,shots)
        self.assertEqual(w.score,150);self.assertEqual(w.status,'playing');self.assertFalse(shots)
        for _ in range(5):w.update(1,[])
        self.assertEqual(w.status,'cleared')
    def test_caps_and_death(self):
        w=FirstWave()
        for _ in range(500):
            w.update(15,[])
            self.assertLessEqual(len(w.enemies),MAX_FLIPPERS);self.assertLessEqual(len(w.shots),2)
        self.assertEqual(w.status,'hit')
    def test_start_and_preview(self):
        g=Game();self.assertIsNone(g.combat);g.coin();g.start();self.assertIsNotNone(g.combat)
        g.set_level(2);self.assertIsNone(g.combat)
    def test_enemy_shot(self):
        w=FirstWave();w.shots=[EnemyShot(3,(NEAR+1)*256)]
        w.update(3,[]);self.assertEqual(w.status,'hit')
if __name__=='__main__':unittest.main()
