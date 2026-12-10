import unittest
from tempest.spinner import SpinnerInput, sensitivity, step_sensitivity
from tempest.game import Game
from tempest.frontend import spinner_arg, settings
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse

class SpinnerTests(unittest.TestCase):
    def test_multiplier(self):
        for speed in (1,2,4,8,16):
            self.assertEqual(SpinnerInput().counts(dx=3,mouse_speed=speed),3*speed)
    def test_fraction_and_direction(self):
        s=SpinnerInput()
        self.assertEqual([s.counts(dx=1,mouse_speed=.25) for _ in range(4)],[0,0,0,1])
        self.assertEqual([s.counts(dx=-1,mouse_speed=.25) for _ in range(4)],[0,0,0,-1])
    def test_keyboard_independent(self):
        for speed in (.25,1,64):
            self.assertEqual(SpinnerInput().counts(direction=1,dt=1/60,mouse_speed=speed),8)
    def test_wheel(self):
        self.assertEqual(SpinnerInput().counts(wheel=1,mouse_speed=1),-16)
        self.assertEqual(SpinnerInput().counts(wheel=-1,mouse_speed=4),64)
    def test_original_limits(self):
        g=Game();g.position=100;g.spin(SpinnerInput().counts(dx=20,mouse_speed=64))
        for _ in range(3):g.frame()
        self.assertEqual(g.position,69)
    def test_adjustment(self):
        self.assertEqual(step_sensitivity(1,1),1.25)
        self.assertEqual(step_sensitivity(4,-1),3)
        self.assertEqual(step_sensitivity(64,1),64)
        self.assertEqual(step_sensitivity(.25,-1),.25)
        self.assertEqual(step_sensitivity(3.5,1),4)
    def test_validation(self):
        for v in ('nan','inf','0','-1','65'):
            with self.assertRaises(argparse.ArgumentTypeError):spinner_arg(v)
        self.assertEqual(spinner_arg('4.5'),4.5)
    def test_config(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'settings.json'
            with patch('tempest.frontend.CONFIG',p):
                self.assertEqual(settings()['mouse_speed'],1)
                p.write_text('{"mouse_speed": 8, "glow": true}')
                self.assertEqual(settings()['mouse_speed'],8)
                p.write_text('{"mouse_speed": "nan", "glow": true}')
                self.assertEqual(settings()['mouse_speed'],1)
                self.assertTrue(settings()['glow'])
    def test_reset(self):
        s=SpinnerInput();s.counts(dx=3,mouse_speed=.25);s.reset()
        self.assertEqual(s.counts(dx=1,mouse_speed=.25),0)
