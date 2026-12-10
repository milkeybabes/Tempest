import unittest
from tempest.game import Game
from tempest.combat import EnemyShot,Flipper
from tempest.geometry import NEAR

class InvincibleTests(unittest.TestCase):
    def test_enemy_bullet(self):
        for flag in (False,True):
            g=Game(invincible=flag);g.begin()
            g.combat.shots=[EnemyShot(g.position>>4,(NEAR+1)*256)]
            g.logic()
            self.assertEqual((g.mode,g.lives),('combat',3) if flag else ('dying',2))
            self.assertEqual(g.combat.shots,[])
            if flag:
                old=g.combat.tick;g.logic();self.assertEqual(g.combat.tick,old+1)
    def test_flipper(self):
        for flag in (False,True):
            g=Game(invincible=flag);g.begin()
            g.combat.enemies=[Flipper(g.position>>4,NEAR*256)]
            g.logic()
            self.assertEqual((g.mode,g.lives),('combat',3) if flag else ('dying',2))
    def test_descent_and_next_wave(self):
        g=Game(4,invincible=True);g.begin();g.combat.nymphs.clear();g.logic()
        g.combat.spikes[g.position>>4]=40
        for _ in range(200):
            g.logic()
            if g.level==5 and g.mode=='combat':break
        self.assertEqual((g.level,g.mode,g.lives,g.invincible),(5,'combat',3,True))
    def test_reset(self):
        g=Game(invincible=True);g.begin();g.reset();g.begin();self.assertTrue(g.invincible)
    def test_clear_after_contact(self):
        g=Game(invincible=True);g.begin();g.combat.nymphs.clear()
        g.combat.shots=[EnemyShot(g.position>>4,(NEAR+1)*256)]
        g.logic();self.assertEqual((g.mode,g.lives),('drop',3))
