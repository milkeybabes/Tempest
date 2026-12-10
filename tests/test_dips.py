import unittest
from tempest.dips import CoinMeter, adjust_contour, DIFFICULTIES
from tempest.game import Game
from tempest.combat import FirstWave
from tempest.attract import ArcadeSession, PALETTE
from tempest.skill import SkillSelection
from tempest.hud import hud_segments

class DipTests(unittest.TestCase):
    def test_difficulty(self):
        for level in (1,17,33,65,98):
            m=FirstWave(level=level);e=FirstWave(level=level,difficulty='easy');h=FirstWave(level=level,difficulty='hard');m2=FirstWave(level=level,difficulty='medium2')
            self.assertEqual(m.speed,m2.speed);self.assertGreater(e.speed,m.speed);self.assertLess(h.speed,m.speed)
            self.assertEqual(e.max_shots,m.max_shots-1);self.assertEqual(h.max_shots,min(4,m.max_shots+1));self.assertTrue(h.pulsars_fire)
            self.assertEqual(h.shot_speed,m.shot_speed);self.assertEqual(e.spiker_speed,m.spiker_speed)
    def test_coinage(self):
        for mode,expected in [('1c1c',[1,1]),('2c1c',[0,1]),('1c2c',[2,2]),('free',[0,0])]:
            c=CoinMeter(mode);self.assertEqual([c.insert(),c.insert()],expected)
    def test_coin_multipliers_and_bonuses(self):
        c=CoinMeter(right=6,left=2,bonus='1-each-5');self.assertEqual(c.insert('right'),7);self.assertEqual(c.insert(),2)
        c=CoinMeter(bonus='2-each-4');self.assertEqual([c.insert() for _ in range(5)],[1,1,1,3,1]);c.start();self.assertEqual(c.bonus_count,0)
    def test_minimum(self):
        s=ArcadeSession(Game(minimum=2));s.coin();self.assertFalse(s.start());s.coin();self.assertTrue(s.start());self.assertEqual(s.credits,1);s.show_ladder();self.assertTrue(s.start());s.show_ladder();s.coin();self.assertFalse(s.start())
    def test_options_shared_reset(self):
        s=ArcadeSession(Game(difficulty='hard',initial_lives=5,bonus_interval=10000,minimum=2,language='spanish',cabinet='cocktail',coin_meter=CoinMeter(right=4)),skill_select=False);s.coin('right');self.assertTrue(s.start(2));a,b=s.players;self.assertEqual(b.difficulty,'hard');self.assertEqual(b.initial_lives,5);self.assertEqual(b.language,'spanish');self.assertEqual(b.cabinet,'cocktail');self.assertIs(a.coin_meter,b.coin_meter);s.reset();self.assertEqual(s.game.coin_meter.right,4);self.assertEqual(s.game.difficulty,'hard')
    def test_languages(self):
        original=SkillSelection().segments(0,PALETTE)
        for lang in ('french','german','spanish'):
            s=ArcadeSession(Game(language=lang));self.assertTrue(s.segments());s.show_ladder();self.assertTrue(s.segments());s.coin();self.assertTrue(s.start());self.assertNotEqual(s.segments(),original);s.accept_skill();s.game.mode='spike_warning';self.assertTrue(hud_segments(s.game));s.game.combat.score=25000;s.end_game();s.phase='initials';self.assertTrue(s.segments())
    def test_difficulty_persists(self):
        g=Game(4,difficulty='easy');g.begin();g.combat.spawn(0);self.assertEqual(g.combat.enemies[0].speed,g.combat.spiker_speed);g.respawn();self.assertEqual(g.combat.difficulty,'easy');g.reset();g.begin();self.assertEqual(g.combat.difficulty,'easy')
