import unittest
from tempest.game import Game
from tempest.geometry import Well,NEAR,FAR,project
from tempest.tables import WELL_SEQUENCE,CLAW_POSES

class NativeTests(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(set(WELL_SEQUENCE),set(range(16)))
        for n in range(1,17):
            w=Well(n)
            self.assertEqual(len(w.vertices),16)
            self.assertEqual(len(w.segments()),16+2*w.lanes)
            for p in range(w.lanes*16): self.assertEqual(len(w.claw(p)),8)
    def test_projection(self):
        self.assertEqual(project(240,128,16,-24,80,-192),(358,-39))
        self.assertEqual(project(16,16,240,-24,80,-192),(-54,-223))
    def test_timing(self):
        g=Game()
        for _ in range(900): g.frame()
        self.assertEqual(g.tick,400);self.assertEqual(g.irq_phase,0)
    def test_spinner(self):
        g=Game();g.position=0;g.spin(16)
        for _ in range(3):g.frame()
        self.assertEqual(g.position,240)
        g.set_level(8);g.position=0;g.spin(16)
        for _ in range(3):g.frame()
        self.assertEqual(g.position,0)
        g.position=239;g.spin(-16)
        for _ in range(3):g.frame()
        self.assertEqual(g.position,239)
    def test_fire(self):
        g=Game()
        g.logic(True);self.assertEqual(g.shots[0].depth,25)
        for _ in range(100):g.logic(True);self.assertLessEqual(len(g.shots),8)
        for _ in range(30):g.logic(False)
        self.assertFalse(g.shots)
    def test_credits(self):
        g=Game();self.assertFalse(g.start());g.coin();self.assertTrue(g.start());self.assertEqual(g.credits,0)
    def test_reset(self):
        g=Game(8);g.coin();g.spin(30);g.frame();g.reset();self.assertEqual((g.level,g.frames,g.pending,g.credits),(8,0,0,0))
if __name__=='__main__':unittest.main()
