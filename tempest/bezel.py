"""Optional artwork: read MAME layout bounds, never change game coordinates/state.

Supports the single-screen, single-image views in the supplied Tempest pack.
No pygame dependency for parsing or layout calculations.
"""
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

DEFAULT_VIEW = 'Krakerman 16x9 4k Arcade Xperience'

@dataclass(frozen=True)
class Bounds:
    x: float
    y: float
    w: float
    h: float

    @classmethod
    def parse(cls, element):
        a = element.find('bounds').attrib
        if 'left' in a:
            x,y,r,b = (float(a[k]) for k in ('left','top','right','bottom'))
            result = cls(x,y,r-x,b-y)
        else:
            result = cls(*(float(a[k]) for k in ('x','y','width','height')))
        if result.w <= 0 or result.h <= 0:
            raise ValueError('Invalid layout bounds')
        return result

@dataclass(frozen=True)
class View:
    name: str
    image: str
    artwork: Bounds
    screen: Bounds
    overlay: bool

    def rectangles(self, width, height):
        """Fit artwork canvas inside display, applying one scale to its screen bounds."""
        a, s = self.artwork, self.screen
        scale = min(width/a.w, height/a.h)
        left, top = (width-a.w*scale)/2, (height-a.h*scale)/2
        def rect(b):
            x = left+(b.x-a.x)*scale
            y = top+(b.y-a.y)*scale
            x1,y1=round(x),round(y)
            return x1,y1,max(1,round(x+b.w*scale)-x1),max(1,round(y+b.h*scale)-y1)
        return rect(a),rect(s)


def read_views(path):
    with ZipFile(path) as z:
        root = ET.fromstring(z.read('default.lay'))
        images = {el.attrib['name']: el.find('image').attrib['file']
                  for el in root.findall('element') if el.find('image') is not None}
        names = set(z.namelist())
        result = []
        for el in root.findall('view'):
            screens = el.findall('screen')
            art = [e for e in el.findall('element') if e.get('ref') in images]
            if len(screens)!=1 or len(art)!=1 or screens[0].get('index')!='0':
                continue
            a,s=art[0],screens[0]
            image=images[a.get('ref')]
            if image not in names:
                continue
            result.append(View(el.attrib['name'],image,Bounds.parse(a),Bounds.parse(s),list(el).index(a)>list(el).index(s)))
        if not result:
            raise ValueError('No supported single-screen artwork views in default.lay')
        return tuple(result)


def view_index(views, name):
    for candidate in (name, DEFAULT_VIEW):
        for i,v in enumerate(views):
            if v.name.casefold()==str(candidate).casefold():
                return i
    return 0


def viewport_transform(width,height,stretch=False,layout=False):
    """The original unframed renderer; a MAME layout maps its 3:4 screen into its slot.

    In artwork mode, the slot may intentionally have a non-3:4 aspect ratio.
    Map the original portrait display into that rectangle, as MAME does.
    """
    if layout:
        return width/580, height/(570 if stretch else (580*4/3))
    tw=min(width,height*.75); th=tw*4/3
    sy=th/570 if stretch else min(tw/580,th/570)
    return (tw/580 if stretch else sy),sy
