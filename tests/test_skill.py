import unittest
from tempest.skill import SkillSelection,maximum_index,LEVELS,BONUSES
from tempest.attract import ArcadeSession,PALETTE
from tempest.game import Game
from tempest.hud import hud_segments

class SkillTests(unittest.TestCase):
    def session(self,players=1):
        s=ArcadeSession(Game(),seed=3)
        for _ in range(players):s.coin()
        self.assertTrue(s.start(players));self.assertEqual(s.phase,'skill');return s
    def advance(self,s,phase,limit=800):
        for _ in range(limit):
            if s.phase==phase:return
            s.frame()
        self.fail((phase,s.phase))
    def choose(self,s,index):
        s.skill.index=index;s.skill.scroll();s.confirm_pending=True;self.advance(s,'player')
    def test_default_and_source_table(self):
        s=self.session();self.assertEqual(LEVELS[:5],(1,3,5,7,9));self.assertEqual(BONUSES[:5],(0,6000,16000,32000,54000));self.assertEqual(s.skill.maximum,4);self.assertGreater(len(s.segments()),500);self.assertFalse(s.hud());self.assertEqual(s.credits,0)
    def test_spinner_scrolling(self):
        s=SkillSelection(4);s.spin(32)
        for _ in range(5):s.sample()
        # 32 counts in a single sample window wrap per GINICO; normal two 16-count steps.
        s=SkillSelection(4)
        for _ in range(8):
            s.spin(16)
            for i in range(3):s.sample()
            s.update()
        self.assertEqual((s.index,s.left),(4,1));self.assertEqual(s.level,9);self.assertTrue(s.segments(0,PALETTE))
        for _ in range(10):
            s.spin(-16)
            for i in range(3):s.sample()
            s.update()
        self.assertEqual((s.index,s.left),(0,0))
    def test_timeout(self):
        s=self.session();s.skill.index=2;s.skill.seconds=0;s.skill.fraction=0;self.advance(s,'player');self.assertEqual((s.game.level,s.game.start_bonus,s.game.combat.score),(5,16000,0))
    def test_confirmation_buttons_and_unlock(self):
        s=self.session();s.skill.index=3
        for _ in range(4):s.frame(zap=True)
        self.assertEqual(s.phase,'player');self.assertEqual(s.game.level,7)
        self.assertEqual([maximum_index(x) for x in (0,9,10,11,81,99)],[4,4,4,5,27,27]);self.assertEqual(maximum_index(0,700000,True),7)
    def test_bonus_after_descent_once(self):
        s=self.session();self.choose(s,3);g=s.game;self.assertEqual(g.combat.score,0);self.assertEqual(g.start_bonus,32000)
        g.mode='combat';g.combat.nymphs.clear();g.combat.spikes=[0]*16;g.logic();self.assertEqual(g.mode,'drop');self.assertEqual(g.combat.score,0)
        for _ in range(120):
            g.logic()
            if g.mode=='approach':break
        self.assertEqual((g.level,g.combat.score,g.start_bonus,g.arrival_bonus,g.lives),(8,32000,0,32000,4));self.assertTrue(hud_segments(g))
        for _ in range(100):g.logic()
        self.assertEqual(g.arrival_bonus,0)
    def test_two_player_separate_choices(self):
        s=self.session(2);self.choose(s,1);a,b=s.players;self.assertEqual(a.start_bonus,6000);self.assertIsNone(b.combat)
        a.start_death('bullet');self.advance(s,'skill');self.assertEqual(s.player_index,1);self.assertEqual(s.skill.index,0);self.choose(s,3);self.assertEqual((a.level,b.level,b.start_bonus),(3,7,32000))
        b.start_death('bullet');self.advance(s,'handover');self.assertEqual(s.player_index,0);self.assertEqual(a.start_bonus,6000);self.assertEqual(a.level,3)
    def test_reset_clears_unlock(self):
        s=self.session();self.choose(s,0);s.game.level=18;s.game.combat.score=10;s.end_game();self.assertEqual(s.last_completed,17);s.coin();s.start();self.assertEqual(s.skill.maximum,8);s.reset();s.coin();s.start();self.assertEqual(s.skill.maximum,4)
