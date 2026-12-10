import unittest
from types import SimpleNamespace as Obj
from tempest.attract import ArcadeSession,DemoGame,Logo,auto_delta,auto_fire,next_position,DEFAULT_LADDER,ladder_segments,PALETTE
from tempest.game import Game

def direct_session(*args,**kwargs):
    return ArcadeSession(*args,skill_select=False,**kwargs)

class AttractTests(unittest.TestCase):
    def test_autocu_slot_priority_and_depth(self):
        es=[Obj(depth=60,lane=3,slot=0),Obj(depth=60,lane=15,slot=4),Obj(depth=80,lane=3,slot=6)]
        self.assertEqual(auto_delta(0,es,False),9)
        self.assertEqual(auto_delta(0,es,True),-9)
        self.assertEqual(auto_delta(0,[],False),0)
        self.assertEqual(auto_delta(0,[Obj(depth=10,lane=8,slot=0)],False),9)
    def test_fire_no_circular_wrap(self):
        es=[Obj(depth=50,lane=15)]
        self.assertFalse(auto_fire(0,es,[]))
        self.assertTrue(auto_fire(14,es,[]))
        self.assertTrue(auto_fire(0,[],[],True))
        self.assertFalse(auto_fire(0,[],[]))
    def test_open_position(self):
        self.assertEqual(next_position(0,9,True),0)
        self.assertEqual(next_position(0,9,False),247)
        self.assertEqual(next_position(239,-9,True),239)
    def test_logo_counters(self):
        logo=Logo();self.assertEqual((logo.near,logo.far),(24,25))
        self.assertEqual(len(logo.segments())-50,4)
        while logo.kind=='VORBOX':logo.advance()
        self.assertEqual((logo.near,logo.far),(160,165))
        for _ in range(223-logo.age):logo.advance()
        self.assertEqual((logo.near,logo.far),(47,47))
        self.assertGreater(len(logo.segments()),50)
    def test_initial_table(self):
        self.assertEqual(DEFAULT_LADDER[0],('EJD',10101))
        self.assertEqual(DEFAULT_LADDER[-1],('BEH',10101))
        self.assertGreater(len(ladder_segments()),100)
    def test_power_on_credit_and_reset(self):
        g=Game();s=direct_session(g,seed=3)
        self.assertEqual(s.demo.level,4);self.assertEqual(s.demo.lives,1)
        self.assertFalse(s.start());s.coin();self.assertEqual(g.credits,1)
        self.assertTrue(s.start());self.assertFalse(s.attract)
        self.assertEqual((g.level,g.lives,g.credits),(1,3,0));self.assertFalse(s.start())
        s.reset();self.assertTrue(s.attract)
    def test_demo_death_recedes(self):
        g=DemoGame(1);g.begin();g.start_death('bullet');g.death.age=g.death.duration-1
        eye=g.well.eye_y;g.logic();self.assertEqual(g.well.eye_y,eye-32)
        for _ in range(50):
            if g.mode=='gameover':break
            g.logic()
        self.assertEqual(g.mode,'gameover')
        self.assertEqual((g.well.eye_y>>8)&255,0xfa)
    def test_demo_cycle_and_silence(self):
        s=direct_session(Game(),seed=3);seen={s.phase}
        for _ in range(5000):
            s.frame();seen.add(s.phase)
            self.assertTrue(all(row==(0,)*16 for row in s.audio_frame))
            if _%100==0:s.segments()
        self.assertEqual(seen,{'demo','ladder','logo'})
        self.assertEqual(s.game.credits,0);self.assertEqual(s.demo.combat.score,0)
    def test_press_start(self):
        s=direct_session(Game(),seed=0);s.coin();s.spin(2)
        self.assertEqual(s.phase,'press_start');self.assertTrue(s.start())
