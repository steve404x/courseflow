# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Native GTK colour adapter for the frozen Avanish Design System 2.3.1.

The palette records and material calculations come from the unmodified
vendor theme.js. GTK paints translucent gradients rather than backdrop blur.
"""
import json
import math
from pathlib import Path
TOKENS=json.loads(Path(__file__).with_name('aui_tokens.json').read_text())
KEYS=tuple(TOKENS['order'])
PALETTES=tuple((TOKENS['themes'][key]['name'],) for key in KEYS)
NAMES=tuple(row[0] for row in PALETTES)

def colors(i,dark):
    return TOKENS['themes'][KEYS[i]]['dark' if dark else 'light']

def rgb(h):
    return tuple(int(h[i:i+2],16) for i in (1,3,5))

def mix(a,b,t):
    """Match JS mix: t is the weight of the first colour."""
    return '#'+''.join(f'{math.floor(x*t+y*(1-t)+.5):02X}' for x,y in zip(rgb(a),rgb(b)))

def lum(h):
    v=[n/255 for n in rgb(h)]
    return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),v))

def contrast(a,b):
    x,y=lum(a),lum(b)
    return (max(x,y)+.05)/(min(x,y)+.05)

def readable(fg,backgrounds,dark):
    dest='#FFFFFF' if dark else '#000000'
    for i in range(26):
        c=mix(fg,dest,1-i/25)
        if all(contrast(c,bg)>=4.5 for bg in backgrounds):return c
    return dest

def rgba(h,a):
    return 'rgba(%d,%d,%d,%.3f)'%(*rgb(h),a)

def material(name,dark,color=100,glass=100,shadow=70,reflection=42):
    p=colors(NAMES.index(name),dark)
    c,g,s,r=[max(0,min(100,v))/100 for v in (color,glass,shadow,reflection)]
    neutral='#30353B' if dark else '#EEF1F3'
    bg,end,glow=[mix(p[k],neutral,c) for k in ('bg','end','glow')]
    top=bg if dark else mix(end,bg,.54)
    bottom=mix(end,bg,.78) if dark else mix(glow,bg,.82)
    solid=mix(mix(p['glass'],p['bg'] if dark else '#FFFFFF',.84 if dark else .72),neutral,c)
    card=mix(mix(p['glass'],p['bg'],.65 if dark else .53),neutral,c)
    chrome=mix(mix(p['glass'],p['bg'],.56 if dark else .72),neutral,c)
    control=mix(mix(p['glass'],p['bg'] if dark else p['glow'],.83 if dark else .79),neutral,c)
    accent=p['accent']
    bases=[top,bottom,card,control,chrome,solid,mix(accent,top,.19),mix(accent,bottom,.19)]
    popup_start=mix(solid,card,.76 if dark else .68)
    popup_end=mix(popup_start,bottom if dark else control,.72 if dark else .77)
    f=(.065 if dark else .12)*r
    def coated(base,alpha):
        a=f+alpha*(1-f)
        return rgba(mix('#FFFFFF',base,f/a),a)
    return dict(
        card_top=coated(card,.98-.53*g),
        control_top=coated(control,.99-.32*g),
        chrome_top=coated(chrome,.98-.47*g),
        popup_top=mix('#FFFFFF',popup_start,f),
        top=top,mid=mix(top,bottom,.57),end=bottom,ink=p['ink'],
        muted=readable(p['muted'],bases,dark),action=readable(accent,bases,dark),
        accent=accent,on='#132326' if dark else '#FFFFFF',
        solid=solid,glow=glow,card_base=card,control_base=control,chrome_base=chrome,
        card=rgba(card,.98-.53*g),control=rgba(control,.99-.32*g),
        chrome=rgba(chrome,.98-.47*g),checklist=rgba(solid,.99-.22*g),
        edge=rgba(mix(p['edge'],neutral,.40+.60*c),.78) if dark else rgba('#FFFFFF',.65),
        selection=rgba(accent,.62 if dark else .53),
        soft=rgba(accent,(.13 if dark else .075)+c*.11),
        inner=rgba(p['shade'],.22 if dark else .13),
        shadow=rgba(p['shade'],(.39 if dark else .18)*s),
        shadow_soft=rgba(p['shade'],(.22 if dark else .095)*s),
        film=rgba('#FFFFFF',(.065 if dark else .12)*r),
        popup_start=popup_start,popup_end=popup_end,
        popup_control=mix(solid,popup_end,.64),
        popup_divider=rgba(accent,.22 if dark else .15),
        bar_start=top,bar_end=mix(chrome,top,.74),
        good='#94DAAE' if dark else '#206B42',
        warn='#FFD391' if dark else '#865112',
        bad='#FFB0A7' if dark else '#A13232',
        information='#91BCFF' if dark else '#205EAD',
    )
