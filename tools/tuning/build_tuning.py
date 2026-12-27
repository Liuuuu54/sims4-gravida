"""Build Gravida_Tuning.package: the birth traits, the moods and their texts.

Trait and mood data for the game's interface is patched from the player's own game, so
the repository contains none of it.
"""
import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'morph'), os.path.join(HERE, '..', '..', 'src')]

from formats import find_resource  # noqa: E402
from gravida.ids import fnv32, fnv64, text_key  # noqa: E402
from texts import TEXTS  # noqa: E402
from writer import write_package  # noqa: E402

TRAIT, BUFF = 0xCB5FDDC7, 0x6017E896
SIMDATA, STRINGS = 0x545AC67A, 0x220557DA
TRAIT_GROUP, BUFF_GROUP = 0x005FDD0C, 0x0017E8F6
LOCALES = (0, 1, 2, 3, 4, 5, 6, 7, 8, 0xB, 0xC, 0xD, 0xE, 0xF, 0x11, 0x12, 0x13, 0x15)
CHINESE = (1, 2)
YOUNG = ('BABY', 'INFANT', 'TODDLER', 'CHILD')
EVERYONE = YOUNG + ('TEEN', 'YOUNGADULT', 'ADULT', 'ELDER')
HUNGER, ENERGY, HYGIENE, SOCIAL, FUN = 16656, 16654, 16657, 16658, 16655
# name: (ages, icon of the game, how fast needs drop, how fast skills grow)
MARKS = {
    'Robust': (EVERYONE, 0x072332B836ADF10A,
               {HUNGER: 0.85, ENERGY: 0.85, HYGIENE: 0.85, SOCIAL: 0.85, FUN: 0.85}, 1.1),
    'Frail': (EVERYONE, 0xE522161C9AE24CCE, {HUNGER: 1.15, ENERGY: 1.25}, None),
    'Premature': (YOUNG, 0x9531E3D1ACDCB604, {}, 0.75),
}
# The trait whose interface data we copy: Quick Learner.
MODEL = 27086
MODEL_NAME = b'trait_Quick_Learner'
MODEL_TEXTS = (0xE1A868E7, 0xC84F889A, 0x960149ED)  # name, description, origin
MODEL_ICON = 0x34B3E09D395F723E

CONFIDENT, HAPPY, SAD, TENSE, UNCOMFORTABLE = 14634, 14640, 14643, 14645, 14646
PREGNANT, WORRIED, LABOR = 0x3DA968BB826B9623, 0x8CFA2E8A2A2D5695, 0xEC5FD7C8226B6CC4
MOURNING = 0x7F958BD987BDF6C0
GRIEF_MINUTES, BODY_MINUTES = 2 * 24 * 60, 4 * 60
# name: (mood, how much it weighs, icon of the game, minutes or None for as long as it is true)
MOODS = {
    'near_loss': (UNCOMFORTABLE, 4, LABOR, None),
    'near_labor': (TENSE, 3, LABOR, None),
    'overdue': (UNCOMFORTABLE, 1, PREGNANT, None),
    'grief': (SAD, 5, MOURNING, GRIEF_MINUTES),
    'chest': (UNCOMFORTABLE, 1, PREGNANT, BODY_MINUTES),
    'hips': (CONFIDENT, 1, PREGNANT, BODY_MINUTES),
}
# Good and bad icon of each type; all of them come with the base game.
TYPES = {
    'human': (PREGNANT, WORRIED),  # pacifier, teddy bear
    'vampire': (0x958592C5EE0E8C71, 0xBD38227EB759822C),  # dark moon, sun
    'werewolf': (0x776E4EAD6E68DB02, 0xB96BC78869617707),  # meat, empty plate
    'mermaid': (0x4247A0E60E522155, 0x9271A00E9EA46843),  # wave, empty glass
    'witch': (0x351F1FA8AB354EC1, 0xF1DC82876E5CC4B8),  # potion, lightning
    'alien': (0x6440249B3731391F, 0x95ACCC7ECA662779),  # alien, rocket
    'fairy': (0x47F2EB03A80E1FA6, 0x8CA4B540B287BCDB),  # flower, wilted flower
}
for _who, (_good, _bad) in TYPES.items():
    MOODS[_who + '_care'] = (HAPPY, 1, _good, None)
    MOODS[_who + '_harm'] = (UNCOMFORTABLE, 1, _bad, None)
# The mood whose interface data we copy, and where its values are.
MOOD_MODEL = 100188
MOOD_MODEL_NAME = b'buff_Object_Baby_Mourn'
MOOD_NAME_HASH, MOOD_STINGS, MOOD_TEXTS, MOOD_ICON, MOOD_TYPE, MOOD_NAME = (
    0x24, 0x60, 0x80, 0x90, 0xA0, 0x289)


def trait_xml(name, ages, icon):
    return """<?xml version="1.0" encoding="utf-8"?>
<I c="Trait" i="trait" m="traits.traits" n="Gravida_{name}" s="{id}">
  <L n="ages">{ages}</L>
  <L n="buffs"><U><T n="buff_type">{buff}</T></U></L>
  <T n="display_name">{title:#x}</T>
  <T n="icon">2f7d0004:00000000:{icon:016x}</T>
  <T n="trait_description">{text:#x}</T>
  <E n="trait_type">GAMEPLAY</E>
</I>""".format(name=name, id=fnv64('Gravida_' + name), icon=icon,
               ages=''.join('<E>{}</E>'.format(age) for age in ages),
               buff=fnv64('Gravida_Buff_' + name), title=text_key(name.lower()),
               text=text_key(name.lower() + '_text'))


def buff_xml(name, decay, skills):
    parts = ''
    if decay:
        parts += '<L n="decay_modifiers">{}</L>'.format(''.join(
            '<U><T n="key">{}</T><T n="value">{}</T></U>'.format(*pair)
            for pair in decay.items()))
    if skills:
        parts += ('<L n="skill_tag_modifiers"><U><E n="key">Skill_All</E>'
                  '<T n="value">{}</T></U></L>'.format(skills))
    return """<?xml version="1.0" encoding="utf-8"?>
<I c="Buff" i="buff" m="buffs.buff" n="Gravida_Buff_{name}" s="{id}">
  <U n="game_effect_modifier"><L n="_game_effect_modifiers"><V t="autonomy_modifier">
    <U n="autonomy_modifier">{parts}</U>
  </V></L></U>
  <T n="visible">False</T>
</I>""".format(name=name, id=fnv64('Gravida_Buff_' + name), parts=parts)


def mood_xml(name, mood, weight, icon, minutes):
    timer = '' if minutes is None else """
  <V n="_temporary_commodity_info" t="enabled"><U n="enabled">
    <T n="max_duration">{}</T><T n="persists">True</T>
  </U></V>""".format(minutes)
    return """<?xml version="1.0" encoding="utf-8"?>
<I c="Buff" i="buff" m="buffs.buff" n="Gravida_Mood_{name}" s="{id}">{timer}
  <T n="buff_description">{text:#x}</T>
  <T n="buff_name">{title:#x}</T>
  <T n="icon">2f7d0004:00000000:{icon:016x}</T>
  <T n="mood_type">{mood}</T>
  <T n="mood_weight">{weight}</T>
</I>""".format(name=name, id=fnv64('Gravida_Mood_' + name), timer=timer, icon=icon, mood=mood,
               weight=weight, title=text_key(name), text=text_key(name + '_text'))


def mood_simdata(model, name, mood, weight, icon):
    old = (model[MOOD_NAME:], struct.unpack_from('<I', model, MOOD_NAME_HASH)[0],
           struct.unpack_from('<Q', model, MOOD_ICON)[0],
           struct.unpack_from('<QI', model, MOOD_TYPE))
    if old != (MOOD_MODEL_NAME + b'\0', fnv32(MOOD_MODEL_NAME.decode()), MOURNING, (SAD, 4)):
        raise ValueError('the model mood has changed: {}'.format(old))
    full = 'Gravida_Mood_' + name
    data = bytearray(model[:MOOD_NAME] + full.encode() + b'\0')
    struct.pack_into('<I', data, MOOD_NAME_HASH, fnv32(full))
    struct.pack_into('<4Q', data, MOOD_STINGS, 0, 0, 0, 0)  # they come and go without a sound
    struct.pack_into('<2I', data, MOOD_TEXTS, text_key(name + '_text'), text_key(name))
    struct.pack_into('<Q', data, MOOD_ICON, icon)
    struct.pack_into('<QI', data, MOOD_TYPE, mood, weight)
    return bytes(data)


def trait_simdata(model, name, icon):
    def swap(data, old, new):
        if data.count(old) != 1:
            raise ValueError('the model trait has changed: {}'.format(old))
        return data.replace(old, new)
    full = b'Gravida_' + name.encode()
    data = swap(model, struct.pack('<I', fnv32(MODEL_NAME.decode())),
                struct.pack('<I', fnv32(full.decode())))
    data = swap(data, MODEL_NAME, full.ljust(len(MODEL_NAME), b'\0'))
    data = swap(data, struct.pack('<Q', MODEL_ICON), struct.pack('<Q', icon))
    texts = (text_key(name.lower()), text_key(name.lower() + '_text'), 0)
    for old, new in zip(MODEL_TEXTS, texts):
        data = swap(data, struct.pack('<I', old), struct.pack('<I', new))
    return data


def string_table(column):
    entries, total = b'', 0
    for name, languages in TEXTS.items():
        text = languages[column].encode('utf-8')
        entries += struct.pack('<IBH', text_key(name), 0, len(text)) + text
        total += len(text) + 1
    return b'STBL' + struct.pack('<HBQHI', 5, 0, len(TEXTS), 0, total) + entries


def build(game):
    model, _ = find_resource(game, SIMDATA, MODEL)
    resources = {}
    for name, (ages, icon, decay, skills) in MARKS.items():
        key = fnv64('Gravida_' + name)
        resources[TRAIT, 0, key] = trait_xml(name, ages, icon).encode()
        resources[SIMDATA, TRAIT_GROUP, key] = trait_simdata(model, name, icon)
        resources[BUFF, 0, fnv64('Gravida_Buff_' + name)] = buff_xml(name, decay, skills).encode()
    model, _ = find_resource(game, SIMDATA, MOOD_MODEL)
    for name, (mood, weight, icon, minutes) in MOODS.items():
        key = fnv64('Gravida_Mood_' + name)
        resources[BUFF, 0, key] = mood_xml(name, mood, weight, icon, minutes).encode()
        resources[SIMDATA, BUFF_GROUP, key] = mood_simdata(model, name, mood, weight, icon)
    table = fnv64('Gravida_Texts') & (1 << 56) - 1
    for locale in LOCALES:
        resources[STRINGS, 0x80000000, locale << 56 | table] = string_table(locale in CHINESE)
    return resources


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--output', required=True)
    options = parser.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(options.output)), exist_ok=True)
    resources = build(options.game)
    write_package(options.output, resources)
    print('built', options.output, len(resources), 'resources')


if __name__ == '__main__':
    main()
