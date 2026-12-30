"""Check the immutable v2.4.2 tokens and generated native styles without GTK."""
import ast,json,sys,unittest,subprocess,shutil,re,hashlib
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import palette,appearance

class SharedAppearance(unittest.TestCase):
    def test_shared_tokens_and_css(self):
        tree=ast.parse((ROOT/'src/ui.py').read_text())
        funcs=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('theme_colors','native_css','set_theme')]
        class Manager:
            def __init__(self,d):self.dark=d
            def get_color_scheme(self):return int(self.dark)
            def set_color_scheme(self,v):pass
            def get_dark(self):return self.dark
        for d in (False,True):
            manager=Manager(d)
            adw=SimpleNamespace(StyleManager=SimpleNamespace(get_default=lambda:manager),
                ColorScheme=SimpleNamespace(FORCE_LIGHT=0,FORCE_DARK=1,DEFAULT=2))
            env=dict(aui=palette,PALETTES=palette.PALETTES,Adw=adw)
            exec(compile(ast.Module(body=funcs,type_ignores=[]),'ui','exec'),env)
            for i,name in enumerate(appearance.NAMES):
                for c in (0,70,100):
                    for g in (0,80,100):
                        css=[];app=SimpleNamespace(store=dict(glassTheme=name,mode=int(d),
                            colorIntensity=c,glassIntensity=g),css=SimpleNamespace(load_from_string=css.append))
                        env['set_theme'](app)
                        self.assertEqual(app.ink,palette.colors(i,d)['ink'])
                        self.assertEqual(app.accent,palette.colors(i,d)['accent'])
                        self.assertIn('Inter',css[0])
                        self.assertIn('.cf button.sw5',css[0])
                        self.assertNotIn('.cf button.sw6',css[0])
                        self.assertEqual(css[0].count('{'),css[0].count('}'))
                        self.assertIn('.cf .stage {background:#06080f',css[0])
                        self.assertIn('.cf.dialog',css[0])
                        self.assertTrue(set(re.findall(r'border-radius:(\d+)px',css[0]))=={'4','99'})
                        self.assertIn('popover contents',css[0])

    def test_vendored_sdk_integrity(self):
        sdk=ROOT/'src/uds'
        entries=(sdk/'SDK-SHA256SUMS').read_text().splitlines()
        self.assertEqual(len(entries),8)
        for line in entries:
            digest,name=line.split()
            self.assertEqual(hashlib.sha256((sdk/name).read_bytes()).hexdigest(),digest,name)
        self.assertIn('version:"2.4.2"',(sdk/'ui-core.js').read_text())
        self.assertFalse(any('playground' in p.name.lower() for p in sdk.iterdir()))

    def test_migrations(self):
        self.assertEqual(appearance.values({}),appearance.DEFAULTS)
        self.assertEqual(appearance.values({'glassTheme':'Light Blue','mode':1,'colorIntensity':31,'glassIntensity':47}),
            dict(appearance.DEFAULTS,glassTheme='Sky Blue',mode=1,colorIntensity=31,glassIntensity=47))
        for name in ('Liquid Ice','Midnight Aurora','Auto','Ice Blue'):
            self.assertEqual(appearance.values({'glassTheme':name})['glassTheme'],'Ice Blue')

    @unittest.skipUnless(shutil.which('node'),'Node.js required for frozen JS comparison')
    def test_reference_parity(self):
        reference=ROOT/'src/uds/theme.js'
        script=r"""
        const vm=require('vm'),fs=require('fs');const values={};
        const ctx={window:{},document:{documentElement:{dataset:{},style:{setProperty(k,v){values[k]=v}}},querySelector(){return null}}};
        vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);
        const theme=ctx.window.AvanishTheme;const out=[];
        for(const key of theme.order)for(const mode of ['light','dark'])for(const c of [0,70,100])for(const g of [0,80,100]){
          Object.assign(theme.state,{theme:key,mode,color:c,glass:g,shadow:70,reflection:42});theme.apply();
          out.push({key,mode,c,g,values:{...values}});
        }
        console.log(JSON.stringify({themes:theme.themes,order:theme.order,out}));
        """
        result=json.loads(subprocess.check_output(['node','-e',script,str(reference)],text=True))
        self.assertEqual(result['themes'],palette.TOKENS['themes'])
        self.assertEqual(result['order'],palette.TOKENS['order'])
        mapping={'top':'--frost-bg-top','mid':'--frost-bg-mid','end':'--frost-bg-end','ink':'--ink',
            'muted':'--muted','accent':'--accent','action':'--action-ink','solid':'--solid',
            'popup_start':'--popup-start','popup_end':'--popup-end','popup_control':'--popup-control',
            'card':'--lens-wash','control':'--lens-control-wash','chrome':'--lens-chrome-wash',
            'edge':'--edge','selection':'--selection-edge','soft':'--soft','shadow':'--shadow','shadow_soft':'--shadow-soft'}
        for row in result['out']:
            p=palette.material(result['themes'][row['key']]['name'],row['mode']=='dark',row['c'],row['g'])
            for key,ref in mapping.items():
                self.assertEqual(p[key].replace(' ',''),row['values'][ref].replace(' ',''),(row['key'],row['mode'],key,row['c'],row['g']))

if __name__=='__main__':unittest.main()
