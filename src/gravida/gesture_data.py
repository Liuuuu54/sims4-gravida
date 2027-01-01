"""Which animations go with which feeling. No game imports.

The package builder makes one mixer for each. Most were written for this mod, in
tools/motion/. The babies' part is played apart from them, see stir_data.py.
"""
import random

from gravida.stir_data import OCCULT_STIRS

# Our own gestures, each standing and sitting. The last six only for occult babies, see OCCULT_STIRS.
OWN = ('startle', 'touch_l', 'touch_r', 'hug', 'soothe', 'nudge', 'contraction', 'pang',
       'drain', 'barrage', 'waves', 'spark', 'flutter', 'hush')
# Those that also work half lying on a bed. The others need her thighs or the small of her back.
LYING = tuple(name for name in OWN if name not in ('contraction', 'pang'))
# What she does about a movement, by the first word of its name. 'touch' is on the side it shows.
REACTIONS = {
    'poke': ('startle', 'touch'), 'press': ('touch',), 'limbs': ('touch',), 'turn': ('touch', 'soothe'),
    'relay': ('startle', 'hug'), 'hiccups': ('touch', 'soothe'), 'busy': ('hug', 'soothe'),
    'fight': ('hug', 'startle'),
}
REACTIONS.update({name: (name,) for name in OCCULT_STIRS.values()})
# name: (clip, clip while sitting or None, pack that has them or None for the base game).
GESTURES = {name: ('a_gravida_{}_x'.format(name), 'a_gravida_{}_seated_x'.format(name), None) for name in OWN}
GESTURES.update({name + '_lying': ('a_gravida_{}_lying_x'.format(name), None, None) for name in LYING})
GESTURES.update({
    'back': ('a_idle_pregnancy_rubBack_x', 'a_idle_pregnancy_rubBack_seated_x', None),
    'breathe': ('a2o_baby_idle_labor_breatheHeavy_offLot_loop_x',
                'a2o_baby_idle_labor_breatheHeavy_offLot_loop_seated_x', None),
    'moan': ('a2o_baby_idle_labor_moan_offLot_loop_x',
             'a2o_baby_idle_labor_moan_offLot_loop_seated_x', None),
    'groan': ('a2o_baby_idle_labor_groan_offLot_loop_x',
              'a2o_baby_idle_labor_groan_offLot_loop_seated_x', None),
    'relief': ('a_react_confident_high_deepBreath_x',
               'a_react_confident_high_deepBreath_seated_x', None),
    'relief_two': ('a_react_deepBreaths_x', 'a_react_deepBreaths_seated_x', 'GP01'),
})
FEELINGS = {
    1: ('contraction', 'back'),
    2: ('contraction', 'breathe', 'moan'),
    3: ('pang', 'groan'),
    'relief': ('relief', 'relief_two'),
}
# What the player can do with her belly: the gesture for each.
TOUCHES = {'feel': 'touch_l', 'soothe': 'soothe', 'nudge': 'nudge'}
# In the same menu, how fast she goes. Only the one that changes something is offered.
PACES = {'hurry': True, 'stroll': False}


def reaction(stir, rng=random):
    """The gesture that goes with a movement of the babies."""
    kind, _, spot = stir.partition('_')
    name = rng.choice(REACTIONS[kind])
    if name != 'touch':
        return name
    return 'touch_r' if spot.endswith('r') else 'touch_l'


def choices(feeling, posture, has_pack):
    """feeling is a key of FEELINGS, or the name of one gesture. posture: 'stand', 'sit' or 'lie'."""
    names = FEELINGS.get(feeling, (feeling,))
    if posture == 'lie':
        return [name + '_lying' for name in names if name in LYING]
    return [name for name in names
            if has_pack(GESTURES[name][2]) and (GESTURES[name][1] or posture != 'sit')]
