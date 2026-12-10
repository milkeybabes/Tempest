import unittest
from tempest.combat import FirstWave,Spiker,Tanker,Flipper
from tempest.game import Game,Shot
from tempest.geometry import Well,NEAR,FAR,GREEN,WHITE

class SpikerTests(unittest.TestCase):
    def test_contour(self):
        w=FirstWave(level=4)
        self.assertEqual((len(w.nymphs),w.speed,w.shot_speed,w.fire_delay,w.max_shots),(17,-472,-984,71,3))
        self.assertEqual(w.spikes,[0xe0]*16)
        for i in range(6):self.assertTrue(w.spawn(i))
        self.assertFalse(w.spawn(7));self.assertEqual(sum(isinstance(e,Spiker) for e in w.enemies),2)
        self.assertEqual(sum(isinstance(e,Flipper) for e in w.enemies),4)
    def test_trail_and_reverse(self):
        w=FirstWave(level=4);s=Spiker(1,slot=6);w.enemies=[s]
        for _ in range(120):s.move(w)
        self.assertTrue(s.descending);self.assertLessEqual(w.spikes[1],32)
        old=w.spikes[1]
        for _ in range(20):s.move(w)
        self.assertEqual(w.spikes[1],old)
    def test_reassign(self):
        w=FirstWave(level=4);w.spikes=[80]*16;w.spikes[8]=0
        s=Spiker(1,fp=241*256,descending=True);w.enemies=[s];s.move(w)
        self.assertEqual((s.lane,s.depth,s.descending),(8,240,False))
    def test_tanker_conversion(self):
        w=FirstWave(level=4);w.nymphs=[];w.spikes=[80]*16;w.spikes[8]=0
        s=Spiker(1,fp=241*256,slot=5,descending=True);w.enemies=[s];s.move(w)
        self.assertIsInstance(w.enemies[0],Tanker);self.assertEqual((w.enemies[0].lane,w.enemies[0].slot,w.score),(8,5,0))
    def test_spiker_kill_retains_line(self):
        for zap in (False,True):
            w=FirstWave(level=4);s=Spiker(1,100*256);w.enemies=[s];w.spikes[1]=100
            w.kill(s,zapped=zap);self.assertEqual((w.score,w.spikes[1],len(w.enemies)),(50,100,0))
    def test_shave(self):
        w=FirstWave(level=4);w.spikes[0]=100;s=Shot(0,94)
        self.assertTrue(w.move_player_shot(s));self.assertEqual((s.depth,s.spike_hits,w.spikes[0],w.score),(103,1,103,1))
        self.assertFalse(w.move_player_shot(s));self.assertEqual((s.depth,s.spike_hits,w.spikes[0],w.score),(108,2,108,2))
    def test_remove_spike_at_bottom(self):
        w=FirstWave(level=4);w.spikes[0]=235;s=Shot(0,234)
        self.assertFalse(w.move_player_shot(s));self.assertEqual((w.spikes[0],w.score),(0,1))
    def test_art(self):
        w=FirstWave(level=4);well=Well(4);poses=[well.spiker(0,100,i) for i in range(4)]
        self.assertEqual(len({tuple(p) for p in poses}),4)
        self.assertTrue(all(len(p)==21 and all(s.color==GREEN for s in p) for p in poses))
        lines=w.spike_segments(well);self.assertEqual(len(lines),32)
        self.assertEqual((lines[0].color,lines[1].color),(GREEN,WHITE))
    def test_spiral_reverse(self):
        w=FirstWave(level=4);e=w.make_flipper(3,0,direction=1)
        changes=[];old=e.direction
        for _ in range(200):
            e.move(8,[e])
            if e.at_rim:break
            if e.direction!=old:changes.append(e.lane);old=e.direction
        self.assertGreaterEqual(len(changes),2);self.assertEqual(changes[:2],[5,2])
    def descent(self):
        g=Game(4);g.begin();g.combat.nymphs=[];g.logic();self.assertEqual(g.mode,'spike_warning')
        for _ in range(30):g.logic()
        self.assertEqual(g.mode,'drop');return g
    def test_drop_collision_and_respawn(self):
        g=self.descent();lane=g.position>>4;g.combat.spikes[lane]=40
        for _ in range(30):
            g.logic();g.segments()
            if g.mode=='dying':break
        self.assertEqual((g.mode,g.lives),('dying',2))
        for _ in range(60):
            if g.mode!='dying':break
            g.logic()
        self.assertEqual((g.mode,g.combat.spikes[lane],g.well.eye_y),('ready',40,Well(4).eye_y))
    def test_drop_safe(self):
        g=self.descent();g.combat.spikes[g.position>>4]=0
        for _ in range(80):g.logic();g.segments()
        self.assertEqual((g.mode,g.level,g.lives),('approach',5,3))
    def test_drop_shooting(self):
        g=self.descent();lane=g.position>>4
        for _ in range(80):g.logic(fire=True);g.segments()
        self.assertEqual((g.mode,g.lives,g.level),('approach',3,5));self.assertGreater(g.combat.score,0)
    def test_spike_bonus(self):
        g=Game(4);g.begin();g.combat.score=19999;g.shots=[Shot(0,220)];g.logic()
        self.assertGreaterEqual(g.combat.score,20000);self.assertEqual(g.lives,4)
