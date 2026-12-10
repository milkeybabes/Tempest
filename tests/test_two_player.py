import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from tempest.attract import ArcadeSession
from tempest.game import Game
from tempest.highscore import DEFAULT_LADDER,Scores

def direct_session(*args,**kwargs):
    return ArcadeSession(*args,skill_select=False,**kwargs)

class TwoPlayerTests(unittest.TestCase):
    def session(self,lives=3,**kw):
        s=direct_session(Game(initial_lives=lives,**kw),seed=3);s.coin();s.coin();self.assertTrue(s.start(2));self.advance(s,'player');return s
    def advance(self,s,phase,limit=2500):
        for _ in range(limit):
            if s.phase==phase:return
            s.frame()
        self.fail((phase,s.phase))
    def kill(self,s):
        self.assertEqual(s.phase,'player');s.game.start_death('bullet')
        for _ in range(250):
            s.frame()
            if s.phase!='player' or s.game.mode=='ready':return
        self.fail('death did not complete')
    def test_two_credits_and_freeplay(self):
        s=direct_session(Game());s.coin();self.assertFalse(s.start(2));self.assertEqual(s.credits,1);s.coin();self.assertTrue(s.start(2));self.assertEqual(s.credits,0);self.assertFalse(s.start(2))
        s=direct_session(Game(freeplay=True));self.assertTrue(s.start(2));self.assertEqual(s.credits,0)
    def test_death_alternates_and_saves_wave(self):
        s=self.session();a,b=s.players
        a.set_level(4);a.combat=__import__('tempest.combat',fromlist=['FirstWave']).FirstWave(level=4,remaining=7,score=1650,zap_uses=1);a.mode='combat';a.combat.spikes[2]=173
        self.kill(s);self.assertEqual(s.player_index,1);self.assertEqual((a.level,a.lives),(4,2));self.assertEqual((b.level,b.lives,b.combat.score,b.combat.zap_uses),(1,3,0,0))
        s.coin();self.advance(s,'player');self.kill(s);self.assertEqual(s.player_index,0);self.assertEqual((a.level,a.lives,a.combat.score,a.combat.zap_uses,len(a.combat.nymphs),a.combat.spikes[2]),(4,2,1650,1,7,173));self.assertEqual(s.credits,1);self.assertEqual(b.lives,2)
        self.assertFalse(a.combat.enemies);self.assertFalse(a.shots)
    def test_last_life_skip_dead_player(self):
        s=self.session(2);a,b=s.players;a.lives=1;self.kill(s);self.assertEqual(s.phase,'player_over');self.assertEqual(s.player_index,0);self.assertEqual(s.scores.rows,list(DEFAULT_LADDER));self.advance(s,'handover');self.assertEqual(s.player_index,1);self.advance(s,'player');self.kill(s);self.assertEqual(s.player_index,1);self.assertEqual(b.lives,1);self.assertEqual(s.phase,'player');self.kill(s);self.assertEqual(s.phase,'ladder');self.assertEqual(a.lives,0)
    def test_two_highscores_order(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'scores.json';s=direct_session(Game(initial_lives=1),seed=3,score_path=path);s.coin();s.coin();s.start(2);self.advance(s,'player');s.game.combat.score=25000;self.kill(s);self.assertEqual(s.scores.rows,list(DEFAULT_LADDER));self.advance(s,'player');s.game.combat.score=30000;self.kill(s);self.assertEqual(s.phase,'boom');self.assertEqual(s.player_index,1);self.assertEqual(s.ranks,(2,1));self.advance(s,'initials');self.assertTrue(s.segments())
            for _ in range(3):s.entry.update(1,True)
            s.next_entry();self.assertEqual(s.player_index,0);self.assertEqual(s.rank,2);self.advance(s,'initials');s.entry.scores.set_letter(2,0,'B')
            for _ in range(3):s.entry.update(1,True)
            s.next_entry();self.assertEqual(s.phase,'ladder');self.assertEqual(Scores(path).rows[:2],[('AAA',30000),('BAA',25000)]);self.assertTrue(s.segments())
    def test_handover_does_not_sample_controls(self):
        s=direct_session(Game());s.coin();s.coin();s.start(2);g=s.game;pos=g.position
        for _ in range(50):s.spin(100);s.frame(True,True)
        self.assertEqual((g.position,g.pending,g.accum,g.combat.zap_uses),(pos,0,0,0));self.assertTrue(s.hud());self.assertTrue(s.segments())
    def test_reset_and_single_player_after_two(self):
        s=self.session();s.reset();self.assertEqual((s.phase,len(s.players)),('demo',1));s.coin();s.start();self.assertFalse(s.game.defer_respawn);self.assertEqual(len(s.players),1)
    def test_equal_scores_player_two_first(self):
        s=Scores();self.assertEqual(s.qualify_pair(25000,25000),(2,1))
