"""The mother's own needs in the game, found by id or, for packs, by name."""
import services
from sims4.resources import Types

NEEDS = {
    'energy': 16654, 'fun': 16655, 'hunger': 16656, 'social': 16658, 'luck': 424777,
    'thirst': 'commodity_Motive_Visible_Vampire_Thirst',
    'fury': 'commodity_Motive_Werewolf_Fury',
    'appetite': 'commodity_Motive_FairyOccult_EmotionalAppetite',
    'vampire energy': 'commodity_Motive_Visible_Vampire_Power',
}
# Vampires do not get tired, they run out of power. Players can turn luck off.
INSTEAD = {'energy': 'vampire energy', 'luck': 'fun'}
MARGIN = 0.25  # of the range: only the game itself can starve her
LUCK_MARGIN = 0.2  # just past where the game calls it good or bad luck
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


def change(sim_info, need, amount):
    """Returns False when she has no such need."""
    stat = _stat(sim_info, need)
    if stat is None and need in INSTEAD:
        stat = _stat(sim_info, INSTEAD[need])
    if stat is None:
        return False
    margin = (stat.max_value - stat.min_value) * (LUCK_MARGIN if need == 'luck' else MARGIN)
    if amount < 0:
        amount = max(amount, min(stat.min_value + margin - stat.get_value(), 0))
    elif need == 'luck':
        amount = min(amount, max(stat.max_value - margin - stat.get_value(), 0))
    stat.add_value(amount)
    return True
