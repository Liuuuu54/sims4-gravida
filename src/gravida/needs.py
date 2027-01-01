"""The mother's own needs in the game, found by id or, for packs, by name."""
import services
from sims4.resources import Types

NEEDS = {
    'energy': 16654, 'fun': 16655, 'hunger': 16656, 'social': 16658, 'hygiene': 16657, 'luck': 424777,
    'bladder': 16652,
    'thirst': 'commodity_Motive_Visible_Vampire_Thirst',
    'fury': 'commodity_Motive_Werewolf_Fury',
    'appetite': 'commodity_Motive_FairyOccult_EmotionalAppetite',
    'charge': 'commodity_Motive_WitchOccult_Charge',
    'vampire energy': 'commodity_Motive_Visible_Vampire_Power',
}
# Vampires do not get tired, they run out of power. Players can turn luck off.
INSTEAD = {'energy': 'vampire energy', 'luck': 'fun'}
TRIMESTERS = (12561, 97309, 12562, 97310, 12563, 97311)  # the game's buffs, for women and men
MARGIN = 0.25  # of the range: only the game itself can starve her
# Just past where the game calls it good or bad luck, and well before too much magic.
MARGINS = {'luck': 0.2, 'charge': 0.5}
_found = {}


def _tuning(need):
    if need not in _found:
        manager, key = services.get_instance_manager(Types.STATISTIC), NEEDS[need]
        _found[need] = manager.get(key) if isinstance(key, int) else next(
            (kind for kind in manager.types.values() if kind.__name__ == key), None)
    return _found[need]


def _has_luck():
    service = services.get_luck_service()
    return service is not None and service.luck_enabled


def _stat(sim_info, need):
    if need == 'luck' and not _has_luck():
        return None
    tuning = _tuning(need)
    return sim_info.get_statistic(tuning, add=False) if tuning is not None else None


def find(sim_info, need):
    """The statistic of a need she has, or None. Some are there but locked, like a vampire's hunger."""
    stat = _stat(sim_info, need)
    return None if stat is None or sim_info.is_locked(stat) else stat


def change(sim_info, need, amount):
    """Returns False when she has no such need."""
    stat = _stat(sim_info, need)
    if stat is None and need in INSTEAD:
        stat = _stat(sim_info, INSTEAD[need])
    if stat is None:
        return False
    margin = (stat.max_value - stat.min_value) * MARGINS.get(need, MARGIN)
    if amount < 0:
        amount = max(amount, min(stat.min_value + margin - stat.get_value(), 0))
    elif need in MARGINS:
        amount = min(amount, max(stat.max_value - margin - stat.get_value(), 0))
    stat.add_value(amount)
    return True
