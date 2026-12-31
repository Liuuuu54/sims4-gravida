"""Build Gravida_Tuning.package: birth traits, moods, gestures and their texts.

Trait and mood data for the game's interface, and the state machines that play
its animations, are patched from the player's own game, so
the repository contains none of it.
"""
import argparse
import glob
import os
import re
import struct
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'morph'), os.path.join(HERE, '..', '..', 'src')]

from formats import find_resource, package_entries, read_entry  # noqa: E402
from gravida.bloodlines import OURS  # noqa: E402
from gravida.gesture_data import GESTURES  # noqa: E402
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

ANGRY, CONFIDENT, ENERGIZED, HAPPY = 14632, 14634, 14636, 14640
SAD, TENSE, UNCOMFORTABLE = 14643, 14645, 14646
BORED, FOCUSED, PLAYFUL, INSPIRED = 14633, 14639, 14642, 14641
TIRED, FURIOUS, FITNESS = 0xB03CC232F9384E5B, 0xCDA91AB2FFF94C94, 0xF8924C01ED5D4CE4
PREGNANT, WORRIED, LABOR = 0x3DA968BB826B9623, 0x8CFA2E8A2A2D5695, 0xEC5FD7C8226B6CC4
MOURNING = 0x7F958BD987BDF6C0
GRIEF_MINUTES, BODY_MINUTES, KICK_MINUTES, RAGE_MINUTES = 2 * 24 * 60, 4 * 60, 90, 2 * 60
# name: (mood, how much it weighs, icon of the game, minutes or None for as long as it is true)
MOODS = {
    'near_loss': (UNCOMFORTABLE, 4, LABOR, None),
    'near_labor': (TENSE, 3, LABOR, None),
    'overdue': (UNCOMFORTABLE, 1, PREGNANT, None),
    'grief': (SAD, 5, MOURNING, GRIEF_MINUTES),
    'chest': (UNCOMFORTABLE, 1, PREGNANT, BODY_MINUTES),
    'hips': (CONFIDENT, 1, PREGNANT, BODY_MINUTES),
    'tight': (UNCOMFORTABLE, 1, PREGNANT, None),
    'tight_strong': (UNCOMFORTABLE, 3, LABOR, None),
    'kicks': (HAPPY, 1, PREGNANT, KICK_MINUTES),
    'kicks_strong': (HAPPY, 2, PREGNANT, KICK_MINUTES),
    'kicks_weak': (TENSE, 1, WORRIED, KICK_MINUTES),
    'kicks_many': (HAPPY, 2, PREGNANT, KICK_MINUTES),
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
# What carrying each type does to her: a need, a gift and a price.
MOODS.update({
    'vampire_need': (UNCOMFORTABLE, 1, TYPES['vampire'][0], None),
    'vampire_gift': (ENERGIZED, 2, TYPES['vampire'][0], None),
    'vampire_toll': (UNCOMFORTABLE, 2, TIRED, None),
    'werewolf_need': (TENSE, 1, TYPES['werewolf'][1], None),
    'werewolf_gift': (CONFIDENT, 2, FITNESS, None),
    'werewolf_rage': (ANGRY, 4, FURIOUS, RAGE_MINUTES),
    'alien_need': (SAD, 1, TYPES['alien'][1], None),
    'alien_gift': (FOCUSED, 2, TYPES['alien'][0], None),
    'alien_toll': (UNCOMFORTABLE, 2, TIRED, None),
    'fairy_need': (BORED, 1, TYPES['fairy'][1], None),
    'fairy_gloom': (TENSE, 2, WORRIED, None),
    'fairy_gift': (PLAYFUL, 2, TYPES['fairy'][0], None),
    'fairy_toll': (TENSE, 2, TYPES['fairy'][1], None),
    'fairy_overflow': (SAD, 4, WORRIED, RAGE_MINUTES),
    'mermaid_need': (UNCOMFORTABLE, 1, TYPES['mermaid'][1], None),
    'mermaid_gift': (HAPPY, 2, TYPES['mermaid'][0], None),
    'mermaid_toll': (TENSE, 2, TYPES['mermaid'][1], None),
    'mermaid_song': (HAPPY, 2, TYPES['mermaid'][0], KICK_MINUTES),
    'mermaid_shriek': (TENSE, 2, TYPES['mermaid'][1], KICK_MINUTES),
    'witch_need': (TENSE, 1, TYPES['witch'][1], None),
    'witch_help': (INSPIRED, 2, TYPES['witch'][0], RAGE_MINUTES),
    'witch_burst': (UNCOMFORTABLE, 3, TYPES['witch'][1], RAGE_MINUTES),
    'ghost_gift': (CONFIDENT, 2, PREGNANT, None),
    'ghost_toll': (TENSE, 2, WORRIED, None),
})
# Dormant bloodlines do nothing by themselves, so they have no buff.
MARKS.update({'Dormant_' + kind.title(): (EVERYONE, TYPES[kind.lower()][0], None, None)
              for kind in OURS})
SKILLS = {'werewolf_gift': ('Skill_Physical', 1.25)}  # how fast these grow meanwhile
# The mood whose interface data we copy, and where its values are.
MOOD_MODEL = 100188
MOOD_MODEL_NAME = b'buff_Object_Baby_Mourn'
MOOD_NAME_HASH, MOOD_STINGS, MOOD_TEXTS, MOOD_ICON, MOOD_TYPE, MOOD_NAME = (
    0x24, 0x60, 0x80, 0x90, 0xA0, 0x289)

# Gestures: a mixer plays an animation, whose state machine names the clips. We
# copy the machine of the game's pregnant idles and put our own clips in it.
ANIMATION, MIXER, MACHINE = 0xEE17C6AD, 0xE882D22F, 0x02D5DF13
MACHINE_MODEL, MACHINE_STATE = 0x12F81515DDB1438A, 'PregnancyBuff'
PREGNANT_THOUGHT = 26634  # the balloon over the head


def trait_xml(name, ages, icon, has_buff):
    buffs = '' if not has_buff else """
  <L n="buffs"><U><T n="buff_type">{}</T></U></L>""".format(fnv64('Gravida_Buff_' + name))
    return """<?xml version="1.0" encoding="utf-8"?>
<I c="Trait" i="trait" m="traits.traits" n="Gravida_{name}" s="{id}">
  <L n="ages">{ages}</L>{buffs}
  <T n="display_name">{title:#x}</T>
  <T n="icon">2f7d0004:00000000:{icon:016x}</T>
  <T n="trait_description">{text:#x}</T>
  <E n="trait_type">GAMEPLAY</E>
</I>""".format(name=name, id=fnv64('Gravida_' + name), icon=icon,
               ages=''.join('<E>{}</E>'.format(age) for age in ages),
               buffs=buffs, title=text_key(name.lower()),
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
    if name in SKILLS:
        timer += """
  <U n="game_effect_modifier"><L n="_game_effect_modifiers"><V t="autonomy_modifier">
    <U n="autonomy_modifier"><L n="skill_tag_modifiers"><U><E n="key">{}</E>
      <T n="value">{}</T></U></L></U></V></L></U>""".format(*SKILLS[name])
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
    # The name comes last, so a longer one moves nothing.
    if not data.endswith(MODEL_NAME + b'\0'):
        raise ValueError('the model trait has changed')
    data = swap(data, MODEL_NAME, full.ljust(len(MODEL_NAME), b'\0'))
    data = swap(data, struct.pack('<Q', MODEL_ICON), struct.pack('<Q', icon))
    texts = (text_key(name.lower()), text_key(name.lower() + '_text'), 0)
    for old, new in zip(MODEL_TEXTS, texts):
        data = swap(data, struct.pack('<I', old), struct.pack('<I', new))
    return data


def find_machine(game):
    """The game's own state machine as last patched."""
    for kind in ('Delta', 'Full'):
        pattern = 'Data/Simulation/Simulation{}Build*.package'.format(kind)
        for path in sorted(glob.glob(os.path.join(game, pattern))):
            with open(path, 'rb') as handle:
                for entry in list(package_entries(handle)):
                    if (entry[0], entry[2]) == (MACHINE, MACHINE_MODEL) and entry[4]:
                        return read_entry(handle, entry)
    raise SystemExit("The game's pregnant idle animations were not found.")


def machine(model, clip, seated):
    """The model with every clip replaced. Texts are found by their distance."""
    data, places = bytearray(model), {}
    for name in sorted({clip, seated or clip}):
        places[name] = len(data)
        data += '@ClipController(clip={}, loop_count=#1)'.format(name).encode() + b'\0'
        data += bytes(-len(data) % 4)
    found = list(re.finditer(rb'@ClipController\(clip=(\w+), loop_count=#1\)\0', model))
    if not found:
        raise ValueError('the model state machine has changed')
    for match in found:
        at = match.start()
        users = [i for i in range(0, at, 4) if struct.unpack_from('<I', model, i)[0] == at - i]
        if len(users) != 1:
            raise ValueError('the model state machine has changed')
        target = places[seated or clip] if b'_seated_' in match.group(1) else places[clip]
        struct.pack_into('<I', data, users[0], target - users[0])
    return bytes(data)


def animation_xml(name, balloon):
    thought = '' if not balloon else """
  <U n="_overrides"><V n="balloons" t="enabled"><L n="enabled"><U>
    <L n="balloon_choices"><U><V n="item" t="balloon_category">
      <T n="balloon_category">{}</T></V></U></L>
    <T n="balloon_delay">2</T>
  </U></L></V></U>""".format(PREGNANT_THOUGHT)
    return """<?xml version="1.0" encoding="utf-8"?>
<I c="AnimationElement" i="animation" m="animation.animation_element" n="Gravida_Animation_{name}" s="{id}">{thought}
  <T n="asm_key">{kind:08x}:00000000:{machine:016x}</T>
  <L n="begin_states"><T>{state}</T></L>
  <L n="end_states"><T>exit</T></L>
</I>""".format(name=name, id=fnv64('Gravida_Animation_' + name), thought=thought, kind=MACHINE,
               machine=fnv64('Gravida_Machine_' + name), state=MACHINE_STATE)


def mixer_xml(name):
    return """<?xml version="1.0" encoding="utf-8"?>
<I c="MixerInteraction" i="interaction" m="interactions.base.mixer_interaction" n="Gravida_Gesture_{name}" s="{id}">
  <T n="allow_autonomous">False</T>
  <T n="allow_user_directed">False</T>
  <V n="basic_focus" t="do_not_change_focus" />
  <V n="outcome" t="single"><U n="single"><U n="actions"><V n="animation_ref" t="enabled">
    <U n="enabled"><T n="factory">{animation}</T></U>
  </V></U></U></V>
  <E n="target_type">ACTOR</E>
  <T n="visible">False</T>
</I>""".format(name=name, id=fnv64('Gravida_Gesture_' + name),
               animation=fnv64('Gravida_Animation_' + name))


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
        resources[TRAIT, 0, key] = trait_xml(name, ages, icon, decay is not None).encode()
        resources[SIMDATA, TRAIT_GROUP, key] = trait_simdata(model, name, icon)
        if decay is not None:
            resources[BUFF, 0, fnv64('Gravida_Buff_' + name)] = buff_xml(
                name, decay, skills).encode()
    model, _ = find_resource(game, SIMDATA, MOOD_MODEL)
    for name, (mood, weight, icon, minutes) in MOODS.items():
        key = fnv64('Gravida_Mood_' + name)
        resources[BUFF, 0, key] = mood_xml(name, mood, weight, icon, minutes).encode()
        resources[SIMDATA, BUFF_GROUP, key] = mood_simdata(model, name, mood, weight, icon)
    model = find_machine(game)
    for name, (clip, seated, _pack) in GESTURES.items():
        resources[MACHINE, 0, fnv64('Gravida_Machine_' + name)] = machine(model, clip, seated)
        resources[ANIMATION, 0, fnv64('Gravida_Animation_' + name)] = animation_xml(
            name, name.startswith('rub')).encode()
        resources[MIXER, 0, fnv64('Gravida_Gesture_' + name)] = mixer_xml(name).encode()
    table = fnv64('Gravida_Texts') & (1 << 56) - 1
    for locale in LOCALES:
        resources[STRINGS, 0x80000000, locale << 56 | table] = string_table(locale in CHINESE)
    return resources


def check_modules(game, resources):
    """The game skips tuning whose module is gone, without a word. So look first."""
    scripts = set()
    for path in glob.glob(os.path.join(game, 'Data/Simulation/Gameplay/*.zip')):
        with zipfile.ZipFile(path) as archive:
            scripts.update(archive.namelist())
    texts = [data for data in resources.values() if data.startswith(b'<?xml')]
    named = {re.search(rb'<I [^>]*\bm="([\w.]+)"', data).group(1).decode() for data in texts}
    missing = [name for name in sorted(named) if name.replace('.', '/') + '.pyc' not in scripts]
    if missing:
        raise SystemExit('The game no longer has ' + ', '.join(missing))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--output', required=True)
    options = parser.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(options.output)), exist_ok=True)
    resources = build(options.game)
    check_modules(options.game, resources)
    write_package(options.output, resources)
    print('built', options.output, len(resources), 'resources')


if __name__ == '__main__':
    main()
