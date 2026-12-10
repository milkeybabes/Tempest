import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from tempest.bezel import DEFAULT_VIEW, read_views, view_index, viewport_transform
from tempest.frontend import settings

PACK=Path(__file__).resolve().parent.parent/'artwork'/'tempest.zip'

class BezelTests(unittest.TestCase):
    def setUp(self):
        if not PACK.exists(): self.skipTest('optional user-supplied artwork not installed')
        self.views=read_views(PACK)
    def test_views(self):
        self.assertEqual(len(self.views),1)
        self.assertEqual(len({v.name for v in self.views}),1)
        self.assertEqual(self.views[view_index(self.views,'unknown')].name,DEFAULT_VIEW)
    def test_native_4k(self):
        v=self.views[view_index(self.views,DEFAULT_VIEW)]
        self.assertEqual(v.rectangles(3840,2160),((0,0,3840,2160),(1222,150,1395,1860)))
        self.assertEqual(v.rectangles(1920,1080),((0,0,1920,1080),(611,75,697,930)))
    def test_nonstandard_screen(self):
        from tempest.bezel import Bounds, View
        v=View('external','test.png',Bounds(0,0,1920,1080),Bounds(539,78,838,923),True)
        self.assertEqual(v.rectangles(1920,1080),((0,0,1920,1080),(539,78,838,923)))
        self.assertTrue(v.overlay)
    def test_layer_order(self):
        from zipfile import ZipFile
        self.assertTrue(self.views[0].overlay)
        with ZipFile(PACK) as z:
            self.assertEqual(len(z.namelist()),2)
            self.assertIn(self.views[0].image,z.namelist())
            self.assertIsNone(z.testzip())
    def test_letterbox_and_portrait(self):
        for v in self.views:
            for w,h in [(1920,1200),(640,800),(2560,1440),(3840,2160)]:
                (x,y,aw,ah),(gx,gy,gw,gh)=v.rectangles(w,h)
                self.assertTrue(0<=x<=gx<gx+gw<=x+aw<=w)
                self.assertTrue(0<=y<=gy<gy+gh<=y+ah<=h)
    def test_default_game_transform(self):
        for w,h in [(480,640),(1920,1080),(600,720)]:
            for stretch in (False,True):
                tw=min(w,h*.75); th=tw*4/3
                sy=th/570 if stretch else min(tw/580,th/570)
                self.assertEqual(viewport_transform(w,h,stretch),(tw/580 if stretch else sy,sy))
        self.assertEqual(viewport_transform(480,640,False,True),viewport_transform(480,640))
    def test_settings(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'settings.json'
            with patch('tempest.frontend.CONFIG',p):
                self.assertFalse(settings()['bezel_on'])
                p.write_text('{"bezel_on": true, "bezel_view": "The Bezel Project", "mouse_speed": 8}')
                cfg=settings();self.assertTrue(cfg['bezel_on']);self.assertEqual(cfg['bezel_view'],'The Bezel Project');self.assertEqual(cfg['mouse_speed'],8)
