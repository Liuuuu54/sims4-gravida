"""The mother's own needs in the game, found by id or, for packs, by name."""
import services
from sims4.resources import Types

NEEDS = {
    'energy': 16654, 'fun': 16655, 'hunger': 16656,
    'thirst': 'commodity_Motive_Visible_Vampire_Thirst',
    'fury': 'commodity_Motive_Werewolf_Fury',
    'vampire energy': 'commodity_Motive_Visible_Vampire_Power',
}
INSTEAD = {'energy': 'vampire energy'}  # vampires do not get tired, they run out of power
LOWEST = -50  # we make her uncomfortable, but only the game itself can starve her
_found = {}


def _tuning(need):
    if need not in _found:
        manager, key = services.get_instance_manager(Types.STATISTIC), NEEDS[need]
        _found[need] = manager.get(key) if isinstance(key, int) else next(
            (kind for kind in manager.types.values() if kind.__name__ == key), None)
    return _found[need]


def _stat(sim_info, need):
    tuning = _tuning(need)
    return sim_info.get_statistic(tuning, add=False) if tuning is not None else None


def change(sim_info, need, amount):
    """Returns False when she has no such need."""
    stat = _stat(sim_info, need)
    if stat is None and need in INSTEAD:
        stat = _stat(sim_info, INSTEAD[need])
    if stat is None:
        return False
    if amount < 0:
        amount = max(amount, min(LOWEST - stat.get_value(), 0))
    stat.add_value(amount)
    return True
