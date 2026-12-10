import unittest
from tempest.death import PlayerDeath,SPLAT_STAGES,SHRAP,bullet_palette
from tempest.geometry import Well,NEAR,WHITE,YELLOW,RED,BLUE
from tempest.game import Game
from tempest.combat import EnemyShot,Flipper,Pulsar

class DeathTests(unittest.TestCase):
    def test_splat(self):
        w=Well();d=PlayerDeath('bullet',3,NEAR)
        def width(age):
            d.age=age;lines=d.segments(w)
            x=[p[0] for s in lines for p in (s.a,s.b)]
            return max(x)-min(x)
        self.assertEqual(sum(n for n,_,_ in SPLAT_STAGES),20)
        self.assertGreater(width(10),width(0)*4)
        self.assertEqual(width(0),width(19))
        d.age=10;self.assertEqual({s.color for s in d.segments(w)},{WHITE,YELLOW,RED})
        d.age=20;self.assertEqual(d.segments(w),[])
    def test_bullet_source_trace(self):
        # Captured at CHPLKI after SPECIAL from the rebuilt Atari program,
        # with INCPSQ invoked immediately before the normal PROEXP call.
        # EXPLOS counts 1..20; SPXIND 0..8; colour RAM slots 9..11.
        indexes=(0,0,1,1,2,2,3,3,4,4,5,5,5,5,6,6,6,7,7,8)
        counts=(1,2,3,4,5,6,4,2,1)
        palettes=((0,4,12),(0,4,12),(4,12,0),(12,0,4),(0,4,12),
                  (4,12,0),(12,0,4),(0,4,12),(4,12,0),(12,0,4),
                  (0,4,12),(4,12,0),(12,0,4),(0,4,12),(4,12,0),
                  (12,0,4),(0,4,12),(4,12,0),(12,0,4),(0,0,0))
        d=PlayerDeath('bullet',3,NEAR);w=Well()
        self.assertEqual(d.duration,20)
        for age,(idx,palette) in enumerate(zip(indexes,palettes)):
            d.age=age;lines=d.segments(w)
            self.assertEqual(len(lines),24*counts[idx])
            self.assertEqual(bullet_palette(age),palette)
            self.assertEqual({s.color for s in lines},set(palette))
        d.age=20;self.assertEqual(d.segments(w),[])
    def test_shrap(self):
        w=Well();d=PlayerDeath('pulsar',3,NEAR)
        self.assertEqual(sum(c==('dot',) for c in SHRAP),6)
        d.age=1;first=d.segments(w);d.age=20;last=d.segments(w)
        self.assertEqual(len(first),len(last));self.assertNotEqual(first,last)
        self.assertEqual({s.color for s in last},{YELLOW})
        self.assertEqual(sum(s.a==s.b for s in last),6)
    def test_fuse(self):
        w=Well(11);d=PlayerDeath('fuseball',3,NEAR)
        for age,c in ((0,WHITE),(6,YELLOW),(12,RED),(18,BLUE)):
            d.age=age;lines=d.segments(w)
            self.assertEqual(len(lines),42);self.assertTrue(all(s.a==s.b and s.color==c for s in lines))
    def test_real_bullet_and_capture(self):
        for kind in ('bullet','capture'):
            g=Game();g.begin();lane=g.position>>4
            if kind=='bullet':g.combat.shots=[EnemyShot(lane,(NEAR+1)*256)]
            else:g.combat.enemies=[Flipper(lane,NEAR*256)]
            g.logic();self.assertEqual(g.death.kind,kind)
            self.assertEqual(g.death.show_claw,kind=='capture')
            self.assertEqual(g.lives,2)
            claw=g.well.claw(g.position)
            self.assertEqual(all(s in g.segments() for s in claw),kind=='capture')
    def test_pulse_cause(self):
        g=Game(17);g.begin();w=g.combat;w.pulse_phase=3;w.enemies=[Pulsar(g.position>>4,100*256)]
        g.logic();self.assertEqual(g.death.kind,'pulsar')
    def test_death_timing_and_state(self):
        for kind in ('bullet','capture','pulsar','fuseball','spike'):
            g=Game();g.begin();g.combat.score=1234;g.combat.zap_uses=1;g.start_death(kind)
            d=g.death;before=g.phase_timer;pos=g.position
            for _ in range(d.duration-1):
                g.spin(100);g.logic(fire=True,zap=True);g.segments()
                self.assertEqual(g.position,pos);self.assertEqual(g.claw_depth,NEAR)
                self.assertEqual(g.lives,2)
            for _ in range(before-(d.duration-1)):g.logic();g.segments()
            self.assertEqual((g.mode,g.death,g.combat.score,g.combat.zap_uses),('ready',None,1234,1))
    def test_invincibility_and_reset(self):
        g=Game(invincible=True);g.begin();g.start_death('bullet');self.assertIsNone(g.death)
        g.invincible=False;g.start_death('bullet');g.reset();self.assertIsNone(g.death)
