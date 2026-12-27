"""Which animations of the game go with which feeling. No game imports.

The package builder makes one mixer for each.
"""
# name: (clip, clip while sitting or None, pack that has them or None for the base game).
# 'iceCeam' is how the game spells it.
GESTURES = {
    'rub': ('a2o_microwave_run_rubTummy_x', None, None),
    'rub_two': ('a_react_iceCeam_rubTummy_x', 'a_react_iceCeam_rubTummy_seated_x', 'SP03'),
    'back': ('a_idle_pregnancy_rubBack_x', 'a_idle_pregnancy_rubBack_seated_x', None),
    'bend': ('a_react_uncomfortable_backBend_x', 'a_react_uncomfortable_backBend_seated_x', None),
    'breathe': ('a2o_baby_idle_labor_breatheHeavy_offLot_loop_x',
                'a2o_baby_idle_labor_breatheHeavy_offLot_loop_seated_x', None),
    'moan': ('a2o_baby_idle_labor_moan_offLot_loop_x',
             'a2o_baby_idle_labor_moan_offLot_loop_seated_x', None),
    'groan': ('a2o_baby_idle_labor_groan_offLot_loop_x',
              'a2o_baby_idle_labor_groan_offLot_loop_seated_x', None),
    'slump': ('a_react_uncomfortable_high_slumpGrabBelly_x',
              'a_react_uncomfortable_high_slumpGrabBelly_seated_x', None),
    'relief': ('a_react_confident_high_deepBreath_x',
               'a_react_confident_high_deepBreath_seated_x', None),
    'relief_two': ('a_react_deepBreaths_x', 'a_react_deepBreaths_seated_x', 'GP01'),
}
FEELINGS = {
    'movement': ('rub', 'rub_two'),
    1: ('back', 'bend'),
    2: ('breathe', 'moan', 'groan'),
    3: ('slump', 'groan'),
    'relief': ('relief', 'relief_two'),
}


def choices(feeling, is_sitting, has_pack):
    return [name for name in FEELINGS[feeling]
            if has_pack(GESTURES[name][2]) and (GESTURES[name][1] or not is_sitting)]
