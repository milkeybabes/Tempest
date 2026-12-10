import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tempest.highscore import Scores,InitialsEntry,ginico,DEFAULT_LADDER
from tempest.attract import ArcadeSession
from tempest.game import Game

def direct_session(*args,**kwargs):
    return ArcadeSession(*args,skill_select=False,**kwargs)

class HighScoreTests(unittest.TestCase):
    def test_default_and_ties(self):
        s=Scores();self.assertEqual(s.rows,list(DEFAULT_LADDER))
        self.assertEqual(s.qualify(10101),9);self.assertEqual(s.rows,list(DEFAULT_LADDER))
        self.assertEqual(s.qualify(10102),1);self.assertEqual(s.rows[0],('A  ',10102))
        self.assertEqual(s.qualify(10102),2)
    def test_earom_top_three_only(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'scores.json';s=Scores(p)
            for n,score in enumerate((50000,40000,30000,20000),1):
                rank=s.qualify(score);self.assertEqual(rank,n)
                e=InitialsEntry(s,rank)
                for _ in range(3):e.update(1,True)
                self.assertTrue(e.completed)
            self.assertEqual(Scores(p).rows[:4],[('AAA',50000),('AAA',40000),('AAA',30000),DEFAULT_LADDER[3]])
    def test_timeout_does_not_write(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'scores.json';s=Scores(p);rank=s.qualify(15000);e=InitialsEntry(s,rank);e.timer=1;e.update(32,True)
            self.assertTrue(e.done);self.assertFalse(e.completed);self.assertFalse(p.exists());self.assertEqual(s.rows[0],('A  ',15000))
    def test_spinner_carry_and_wrap(self):
        self.assertEqual(ginico(26,248,1),(0,0))
        self.assertEqual(ginico(0,0,-1),(26,248))
        self.assertEqual(ginico(0,0,31),(0,248))
        s=Scores();e=InitialsEntry(s,s.qualify(15000));e.spin(16)
        for _ in range(3):e.sample()
        e.update(1);e.spin(16)
        for _ in range(3):e.sample()
        e.update(1);self.assertEqual(s.rows[0][0],'B  ')
    def test_invalid_file_falls_back(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'scores.json';p.write_text('oops');s=Scores(p)
            self.assertIsNotNone(s.error);self.assertEqual(s.rows,list(DEFAULT_LADDER))
    def test_session_flow(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'scores.json';s=direct_session(Game(),seed=3,score_path=p);s.coin();self.assertTrue(s.start());s.game.combat.score=20000;s.game.mode='gameover';s.frame()
            self.assertEqual(s.phase,'boom');self.assertFalse(s.start())
            for _ in range(1600):
                s.frame();s.segments()
                if s.phase=='initials':break
            self.assertEqual(s.phase,'initials');self.assertFalse(s.start());self.assertGreater(len(s.segments()),200)
            for _ in range(10):s.frame(True)
            self.assertEqual(s.entry.index,1)
            for _ in range(2):
                for _ in range(4):s.frame(False)
                for _ in range(4):s.frame(True)
            self.assertEqual(s.phase,'ladder');self.assertEqual(s.scores.rows[0],('AAA',20000));self.assertTrue(p.exists());self.assertTrue(s.segments())
            s.reset();self.assertEqual(s.scores.rows[0],('AAA',20000));self.assertEqual(s.phase,'demo')
    def test_nonqualifier_and_demo(self):
        s=direct_session(Game(),seed=3);s.demo.combat.score=50000;s.demo.mode='gameover';s.frame();s.frame();s.frame();self.assertEqual(s.scores.rows,list(DEFAULT_LADDER))
        s.coin();s.start();s.game.combat.score=100;s.game.mode='gameover';s.frame();self.assertEqual(s.phase,'ladder');self.assertEqual(s.scores.rows,list(DEFAULT_LADDER))
    def test_invincible_not_recorded(self):
        s=direct_session(Game(invincible=True));s.coin();s.start();s.game.combat.score=900000;s.end_game();self.assertEqual(s.phase,'ladder');self.assertEqual(s.scores.rows,list(DEFAULT_LADDER))
