import unittest
from tempest.hud import digits,score_segments,hud_segments,message_segments,GLYPHS
from tempest.game import Game
from tempest.geometry import Well

class HUDTests(unittest.TestCase):
    def test_zero_suppression(self):
        self.assertEqual(digits(0,6),'     0');self.assertEqual(digits(150,6),'   150');self.assertEqual(digits(9,2),' 9')
    def test_spare_lives(self):
        palette=Well(1).palette
        a=score_segments(0,1,1,palette);b=score_segments(0,3,1,palette)
        self.assertEqual(len(b)-len(a),2*len(GLYPHS[1,'*'][1]))
        self.assertEqual([x for x in a if x.color!=palette[1]],[x for x in b if x.color!=palette[1]])
    def test_life_loss_spare_count(self):
        g=Game();g.begin();a=hud_segments(g);g.start_death('bullet');self.assertEqual(a,hud_segments(g))
        g.respawn();self.assertEqual(len(a)-len(hud_segments(g)),len(GLYPHS[1,'*'][1]))
    def test_approach_and_warning(self):
        g=Game(4);g.begin();base=hud_segments(g);g.mode='spike_warning';self.assertEqual(hud_segments(g),base+message_segments('MSPIKE',g.well.palette))
        g.mode='approach';self.assertEqual(hud_segments(g),base+message_segments('MSUPZA',g.well.palette)+message_segments('MAPROA',g.well.palette))
    def test_no_hud_in_geometry_mode(self):self.assertEqual(hud_segments(Game()),[])
