"""The player's choices, in gravida_settings.json next to the mod.

The file is written on the first run and read once each time the game starts.
No game imports.
"""
import json
import os

DEFAULTS = {'pregnancy_loss': False, 'premature_births': True, 'overdue_births': True,
            'wolf_form_chest': True, 'belly_movement': 0.6}
_values = None


def _path():
    # .../Mods/Gravida/Gravida.ts4script/gravida/settings.pyc
    path = os.path.abspath(__file__)
    while not path.lower().endswith('.ts4script'):
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent
    return os.path.join(os.path.dirname(path), 'gravida_settings.json')


def _fits(value, default):
    if isinstance(default, bool) or isinstance(value, bool):
        return type(value) is type(default)
    return isinstance(value, (int, float)) and 0 <= value <= 1


def load(path):
    values = dict(DEFAULTS)
    if path is None:
        return values
    try:
        if not os.path.exists(path):
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(values, handle, indent=2)
            return values
        with open(path, encoding='utf-8-sig') as handle:
            saved = json.load(handle)
        values.update((k, v) for k, v in saved.items() if k in DEFAULTS and _fits(v, DEFAULTS[k]))
        missing = {k: v for k, v in DEFAULTS.items() if k not in saved}
        if missing:  # written by an older version
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(dict(saved, **missing), handle, indent=2)
    except (OSError, ValueError, AttributeError):
        pass  # not writable, or damaged: use the defaults
    return values


def get(name):
    global _values
    if _values is None:
        _values = load(_path())
    return _values[name]
