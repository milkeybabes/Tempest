import unittest
from tempest.sound import Sequencer,EFFECTS
from tempest.game import Game
from tempest.pokey import Synth
import numpy as np

class SoundTests(unittest.TestCase):
    def test_launch(self):
        s=Sequencer();s.start('LA');self.assertEqual(s.step()[4:6],(16,0xa2));self.assertEqual(s.step()[4:6],(23,0xaa));self.assertEqual(s.step()[4:6],(30,0xa2))
        for _ in range(30):s.step()
        self.assertEqual(s.registers[4:6],[0,0])
    def test_attract_mute(self):
        s=Sequencer();s.start('LA',False);self.assertFalse(any(s.step()));s.start('SL',False);self.assertEqual(s.step()[:2],(24,0xaf))
    def test_independent_channels(self):
        s=Sequencer();s.start('LA');s.start('EX');self.assertEqual(s.step()[2:6],(1,134,16,162))
    def test_pulse_stop(self):
        s=Sequencer();s.start('PU');self.assertEqual(s.step()[10:12],(176,200));s.start('PO');self.assertEqual(s.step()[10:12],(192,192));self.assertEqual(s.step()[10:12],(0,0))
    def test_all_effects_terminate(self):
        for effect in EFFECTS:
            s=Sequencer();s.start(effect)
            for _ in range(1200):s.step()
            self.assertFalse(any(s.registers),effect)
    def test_synth_partition(self):
        s=Sequencer();s.start('LA');s.start('EX');regs=[s.step() for _ in range(100)]
        a=Synth().render(regs);b=Synth();c=np.concatenate([b.render(regs[i:i+4]) for i in range(0,len(regs),4)])
        self.assertEqual(len(a),len(c));self.assertTrue(np.allclose(a,c,atol=1e-6));self.assertGreater(np.max(abs(a)),.01)
    def test_game_events(self):
        g=Game();g.begin()
        for _ in range(6):g.frame(True)
        self.assertNotEqual(g.sound.registers[4],0);self.assertEqual(len(g.audio_frame),4)
        g.start_death('bullet');g.frame();self.assertTrue(g.sound.channels[0] is not None)
        g.reset();self.assertEqual(g.sound.registers,[0]*16)
