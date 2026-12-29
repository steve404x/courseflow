# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Offline appearance exchange. The old wallpaper field is ignored on import."""
import json
from palette import PALETTES

NAMES = tuple(row[0] for row in PALETTES)
MODES = ('light', 'dark', 'system')
DEFAULTS = dict(glassTheme="Ice Blue", mode=2, colorIntensity=70, glassIntensity=80, reflectionIntensity=42, shadowIntensity=70)
FILENAME = 'Avanish-Theme.json'


def theme_name(name):
    # Retain compatibility with 2.1.1 preferences and exchanged theme files.
    aliases={'Liquid Ice':'Ice Blue','Midnight Aurora':'Ice Blue',
             'Auto':'Ice Blue','Light Blue':'Sky Blue'}
    if not isinstance(name,str):return 'Ice Blue'
    name=aliases.get(name,name)
    return name if name in NAMES else 'Ice Blue'


def values(db):
    # CourseFlow 2.0 used numeric theme indices for unrelated palettes.
    theme = theme_name(db.get('glassTheme', 'Ice Blue'))
    old = db.get('dark', None)
    mode = db.get('mode', int(old) if type(old) is bool else 2)
    result = DEFAULTS.copy()
    if theme in NAMES:
        result['glassTheme'] = theme
    if type(mode) is int and 0 <= mode < len(MODES):
        result['mode'] = mode
    for key in ('colorIntensity', 'glassIntensity', 'reflectionIntensity', 'shadowIntensity'):
        level = db.get(key, result[key])
        if type(level) is int and 0 <= level <= 100:
            result[key] = level
    return result


def encode(glassTheme, mode, colorIntensity, glassIntensity, reflectionIntensity=42, shadowIntensity=70):
    obj = dict(schema=2, theme=glassTheme, mode=MODES[mode], colorIntensity=colorIntensity,
               glassIntensity=glassIntensity, wallpaper='Theme only')
    # Older schema-2 readers accept the original keys when both extra controls
    # are at their defaults. Notebook-style files carry the extra keys otherwise.
    if reflectionIntensity!=42 or shadowIntensity!=70:
        obj.update(reflectionIntensity=reflectionIntensity, shadowIntensity=shadowIntensity)
    return (json.dumps(obj, indent=2) + '\n').encode()


def decode(raw):
    if not 0 < len(raw) <= 8192:
        raise ValueError('Invalid file size')

    def unique(fields):
        obj = dict(fields)
        if len(fields) != len(obj):
            raise ValueError('Duplicate appearance key')
        return obj

    data = json.loads(raw.decode('utf8'), object_pairs_hook=unique)
    if type(data) is not dict or type(data.get('schema')) is not int:
        raise ValueError('Invalid theme file')
    version = data.pop('schema')
    if version == 2 and type(data.get('wallpaper')) is str:
        data.pop('wallpaper')
    elif version != 1:
        raise ValueError('Unsupported theme version')
    required={'theme', 'mode', 'colorIntensity', 'glassIntensity'}
    optional={'reflectionIntensity','shadowIntensity'}
    if not required <= set(data) <= required | optional:
        raise ValueError('Unknown settings')
    for key in optional:data.setdefault(key,DEFAULTS[key])
    for name in ('colorIntensity', 'glassIntensity', 'reflectionIntensity', 'shadowIntensity'):
        if type(data[name]) is not int or not 0 <= data[name] <= 100:
            raise ValueError('Invalid intensity')
    data['mode'] = MODES.index(data['mode'])
    theme = data.pop('theme')
    if not isinstance(theme, str) or not theme.strip():
        raise ValueError('Invalid theme name')
    data['glassTheme'] = theme_name(theme)
    return data


def tinted(value,amount):
    r,g,b=(int(value[i:i+2],16) for i in (1,3,5))
    gray=(54*r+183*g+19*b+128)//256
    return '#'+''.join('%02x'%max(0,min(255,int(gray+(n-gray)*amount/70+.5))) for n in (r,g,b))
