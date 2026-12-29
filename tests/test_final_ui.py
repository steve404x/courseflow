# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Exercise new preferences and drag routing without a graphical runtime."""
import ast,sys,json,unittest
from pathlib import Path
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import appearance,palette

class FinalAppearance(unittest.TestCase):
    def test_legacy_and_notebook_exchange(self):
        expected=dict(appearance.DEFAULTS,glassTheme='Sage Green',mode=1,colorIntensity=66,glassIntensity=73,
                      reflectionIntensity=0,shadowIntensity=13)
        raw=appearance.encode(**expected)
        self.assertEqual(appearance.decode(raw),expected)
        self.assertEqual(appearance.values(expected),expected)
        for key in ('reflectionIntensity','shadowIntensity'):
            for value in (-1,101,True,'42'):
                with self.assertRaises(ValueError):
                    appearance.decode(json.dumps(dict(json.loads(raw),**{key:value})).encode())
        traditional=appearance.encode(**appearance.DEFAULTS)
        self.assertNotIn('reflectionIntensity',json.loads(traditional))
        self.assertEqual(appearance.decode(traditional),appearance.DEFAULTS)

    def test_shadow_reflection_independent_and_all_modes(self):
        for theme in appearance.NAMES:
            for dark in (False,True):
                base=palette.material(theme,dark,70,80,70,42)
                no_shadow=palette.material(theme,dark,70,80,0,42)
                no_reflection=palette.material(theme,dark,70,80,70,0)
                self.assertTrue(no_shadow['shadow'].endswith(',0.000)'))
                self.assertTrue(no_shadow['shadow_soft'].endswith(',0.000)'))
                self.assertEqual(no_shadow['card_top'],base['card_top'])
                self.assertEqual(no_reflection['shadow'],base['shadow'])
                self.assertNotEqual(no_reflection['card_top'],base['card_top'])
                self.assertEqual(no_reflection['popup_top'],base['popup_start'])
                self.assertEqual(no_reflection['ink'],base['ink'])

class Gesture:
    def __init__(self):self.handlers={};self.state=None
    def set_button(self,*_):pass
    def set_propagation_phase(self,*_):pass
    def set_state(self,state):self.state=state
    def connect(self,event,fn):self.handlers[event]=fn
    def fire(self,event,*args):self.handlers[event](self,*args)
class Button:
    def __init__(self,x,y,w,h):
        self.box=NS(get_x=lambda:x,get_y=lambda:y,get_width=lambda:w,get_height=lambda:h)
        self.css=set()
    def get_sensitive(self):return True
    def get_visible(self):return True
    def compute_bounds(self,_):return True,self.box
    def add_css_class(self,x):self.css.add(x)
    def remove_css_class(self,x):self.css.discard(x)
class Container(Button):
    def __init__(self):super().__init__(0,0,200,200)
    def add_controller(self,g):self.gesture=g
    def remove_controller(self,g):assert g is self.gesture

class DockGesture(unittest.TestCase):
    def setUp(self):
        tree=ast.parse((ROOT/'src/ui.py').read_text())
        funcs=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('drag_select','slide_type')]
        transitions=NS(SLIDE_LEFT='left',SLIDE_RIGHT='right',SLIDE_UP='up',SLIDE_DOWN='down',CROSSFADE='fade')
        self.env=dict(Gtk=NS(GestureDrag=Gesture,PropagationPhase=NS(CAPTURE='capture'),
                            EventSequenceState=NS(CLAIMED='claimed',DENIED='denied'),StackTransitionType=transitions),
                      later=lambda fn,key:fn(key))
        exec(compile(ast.Module(body=funcs,type_ignores=[]),'ui.py','exec'),self.env)
    def test_horizontal_preview_and_commit(self):
        box=Container();buttons=[Button(i*40,0,35,35) for i in range(3)]
        calls=[]
        self.env['drag_select'](box,list(zip('abc',buttons)),'a',calls.append)
        g=box.gesture
        g.fire('drag-begin',10,10);g.fire('drag-update',46,1)
        self.assertEqual(calls,[])
        self.assertEqual(g.state,'claimed')
        self.assertIn('dock-preview',buttons[1].css)
        g.fire('drag-update',80,1);self.assertNotIn('dock-preview',buttons[1].css)
        self.assertIn('dock-preview',buttons[2].css)
        g.fire('drag-end',80,1)
        self.assertEqual(calls,['c']);self.assertFalse(any(b.css for b in buttons))
    def test_vertical_and_cancel(self):
        box=Container();buttons=[Button(0,i*40,35,35) for i in range(3)]
        calls=[]
        self.env['drag_select'](box,list(zip('abc',buttons)),lambda:'b',calls.append,True)
        g=box.gesture
        g.fire('drag-begin',10,50);g.fire('drag-update',2,-40);g.fire('cancel',None)
        self.assertEqual(calls,[]);self.assertFalse(any(b.css for b in buttons))
        g.fire('drag-begin',10,50);g.fire('drag-end',0,0) # ordinary click remains for the underlying button
        self.assertEqual(calls,[])
        g.fire('drag-begin',10,50);g.fire('drag-update',1,-40);g.fire('drag-end',1,-40)
        self.assertEqual(calls,['a'])
    def test_cross_axis_and_same_target(self):
        box=Container();buttons=[Button(i*40,0,35,35) for i in range(3)];calls=[]
        self.env['drag_select'](box,list(zip('abc',buttons)),'a',calls.append)
        g=box.gesture
        g.fire('drag-begin',10,10);g.fire('drag-update',1,30);g.fire('drag-end',1,30)
        self.assertEqual(g.state,'denied');self.assertEqual(calls,[])
        g.fire('drag-begin',10,10);g.fire('drag-update',12,0);g.fire('drag-end',12,0)
        self.assertEqual(calls,[])
    def test_direction(self):
        f=self.env['slide_type']
        self.assertEqual(f('a','c','abc'),'left');self.assertEqual(f('c','a','abc'),'right')
        self.assertEqual(f('a','c','abc',True),'up');self.assertEqual(f('c','a','abc',True),'down')
        self.assertEqual(f('a','a','abc'),'fade')

if __name__=='__main__':unittest.main()
