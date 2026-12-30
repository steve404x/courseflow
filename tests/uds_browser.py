"""UI regression test of the actual SDK and consumer composition. No network."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'src'/'uds'
data=dict(appearance=dict(glassTheme='Ice Blue',mode=1,colorIntensity=70,glassIntensity=80,reflectionIntensity=42,shadowIntensity=70),
          dark=True,reduce=False,expanded=False,route='Overview',settings=dict(name='Avanish',goal=60,auto=True,exercises=True,restore=True,showcc=True,hardware=True,rescan=True,rate=1),
          version='2.2.1',release='30 December 2026')
def last(page,op):return page.evaluate('(op)=>events.filter(e=>e.action===op).at(-1)',op)
def open_panel(b,panel,width,height):
    p=b.new_page(viewport={'width':width,'height':height})
    p.add_init_script('window.events=[];window.webkit={messageHandlers:{courseflow:{postMessage(s){events.push(JSON.parse(s))}}}}')
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto((root/'host.html').as_uri()+'?panel='+panel)
    p.wait_for_function("events.some(e=>e.action==='ready')")
    assert p.evaluate("AvanishUI.version")=='2.4.2'
    p.evaluate('(data)=>CourseFlowUI.configure(data)',data)
    return p,errors
with sync_playwright() as tool:
    b=tool.chromium.launch(executable_path=sys.argv[1] if len(sys.argv)>1 else None,headless=True,args=['--no-sandbox','--allow-file-access-from-files','--disable-dev-shm-usage'])
    for width in (1100,640,365):
        p,errors=open_panel(b,'settings',width,850)
        for k in ('ice','snow','sage','autumn','sky','lavender'):
            p.locator(f'[data-theme-select={k}]').click()
            assert p.locator(f'[data-theme-select={k}]').get_attribute('aria-pressed')=='true'
            assert last(p,'appearance')['key']=='glassTheme'
        for i,mode in enumerate(('light','dark','system')):
            p.locator(f'[data-mode-select={mode}]').click()
            assert last(p,'appearance')['value']==i
        for i,key in enumerate(('colorIntensity','glassIntensity','reflectionIntensity','shadowIntensity')):
            p.locator('input[type=range]').nth(i).fill(str(20+i*15))
            assert last(p,'appearance')=={'action':'appearance','key':key,'value':20+i*15}
        p.get_by_role('switch').first.click()
        assert last(p,'setting')=={'action':'setting','key':'auto','value':False}
        p.get_by_role('button',name='Default playback speed',exact=False).click()
        p.get_by_role('option',name='1.5×').click()
        assert last(p,'setting')=={'action':'setting','key':'rate','value':1.5}
        p.get_by_role('button',name='Avanish',exact=True).click()
        p.get_by_role('textbox',name='Name').fill('New name')
        p.get_by_role('button',name='Save',exact=True).click()
        assert last(p,'setting')=={'action':'setting','key':'name','value':'New name'}
        for label,action in [('Import','importTheme'),('Export','exportTheme'),('Reset','resetTheme'),('Customise','customize'),('Storage','storage'),('Watched folders','sources'),('Back up database','backup'),('60 min daily','goal')]:
            p.get_by_role('button',name=label,exact=True).click()
            assert last(p,action),label
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.evaluate('document.fonts.ready')
        assert p.evaluate('document.fonts.check("14px Inter")')
        if os.getenv('SHOTS'):p.screenshot(path=os.environ['SHOTS']+f'/browser-settings-{width}.png',full_page=True)
        assert not errors,errors
        p.close()
    for width in (76,210):
        p,errors=open_panel(b,'nav',width,850)
        p.evaluate('(data)=>CourseFlowUI.configure(data)',dict(data,expanded=width>100))
        nav=p.locator('nav');buttons=nav.locator('.sideNav')
        assert buttons.count()==10 and nav.get_attribute('data-axis')=='y'
        for i in range(1,10):
            buttons.nth(i).click()
            assert last(p,'navigate')['route']==buttons.nth(i).get_attribute('aria-label')
        buttons.nth(0).focus();p.keyboard.press('ArrowDown');assert last(p,'navigate')['route']=='Library'
        a=buttons.nth(1).bounding_box();z=buttons.nth(5).bounding_box()
        p.mouse.move(a['x']+a['width']/2,a['y']+a['height']/2);p.mouse.down()
        p.mouse.move(z['x']+z['width']/2,z['y']+z['height']/2,steps=10);p.mouse.up()
        assert last(p,'navigate')['route']=='Notebook'
        assert p.locator('.uds-selector').count()==1
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.get_by_role('button',name='Expand or collapse sidebar').click();assert last(p,'toggleRail')
        if os.getenv('SHOTS'):p.screenshot(path=os.environ['SHOTS']+f'/browser-nav-{width}.png')
        assert not errors,errors
        p.close()
    b.close()
print('UDS settings: all palettes, modes, sliders, switches, dialog and menu; rail: all routes, click, keyboard and drag; responsive geometry passed')
