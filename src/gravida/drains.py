"""Makes the needs of a pregnant Sim drop as fast as position.py says, not as fast as the game does.

The game's buffs stay as they are: next to each of their factors we put one of our own. Neither is saved.
"""
from sims.occult.occult_enums import OccultType
from statistics.base_statistic import StatisticChangeDirection

from gravida import moods, needs, position
from gravida.needs import TRIMESTERS

LATE = TRIMESTERS[-2:]
PRESSED_ENERGY, PRESSED_BLADDER = -2, -1  # an hour, for a vampire: her energy has no speed of its own
LONG, FURY, APPETITE = 3, 3, -3  # hours of pressure until a werewolf minds; what it costs her or a fairy
SOAKED = 0.5  # a mermaid's hygiene is her water
_factors = {}  # Sim id: [(need, statistic, factor)]
_fullness = {}  # Sim id: (statistic, what a meal is worth)


class _Portion:
    """The game reads these two."""
    apply_direction = StatisticChangeDirection.INCREASE

    def __init__(self, multiplier):
        self.multiplier = multiplier


def _pregnancy_buff(sim_info):
    return next((buff for buff in sim_info.Buffs if buff.guid64 in TRIMESTERS), None)


def _by_the_game(buff):
    """{id of a need: factor}, read from the buff, so it holds for mods that change it."""
    found = {}
    for modifier in getattr(buff.effect_modification, '_game_effect_modifiers', ()):
        for stat, factor in (getattr(modifier, 'decay_modifiers', None) or {}).items():
            found[stat.guid64] = found.get(stat.guid64, 1.0) * factor
    return found


def _goals(sim_info, ledger, buff):
    """{need: factor of ours}"""
    game, living, found = _by_the_game(buff), ledger.living, {}
    for need, share in position.shares(living).items():
        factor = game.get(needs.NEEDS[need], 1.0)
        if factor > 1:
            found[need] = (1 + share * (factor - 1)) / factor
    fun, hygiene = game.get(needs.NEEDS['fun'], 1.0), game.get(needs.NEEDS['hygiene'], 1.0)
    if 0 < fun < 1 and position.pressed(living) and not sim_info.occult_types & OccultType.FAIRY:
        found['fun'] = 1 / fun
    if 0 < hygiene < 1 and buff.guid64 in LATE:
        part = SOAKED if sim_info.occult_types & OccultType.MERMAID else 1.0
        found['hygiene'] = (hygiene + part * (1 - hygiene)) / hygiene
    # A vampire's thirst knows nothing of a pregnancy, so hunger's share counts there.
    if sim_info.occult_types & OccultType.VAMPIRE and needs.find(sim_info, 'thirst') is not None:
        hunger = game.get(needs.NEEDS['hunger'], 1.0)
        found.pop('hunger', None)
        found['thirst'] = 1 + position.shares(living)['hunger'] * (hunger - 1)
    return found


def clear(sim_info):
    for _, stat, factor in _factors.pop(sim_info.sim_id, ()):
        stat.remove_decay_rate_modifier(factor)
    stat, portion = _fullness.pop(sim_info.sim_id, (None, None))
    if stat is not None:
        stat.remove_statistic_multiplier(portion)


def forget_all():
    """After loading, every statistic is a new one."""
    _factors.clear()
    _fullness.clear()


def update(sim_info, ledger, in_labor=False):
    """Bring the needs in line with how the babies lie now."""
    clear(sim_info)
    buff = _pregnancy_buff(sim_info)
    if ledger is None or in_labor or buff is None or not ledger.living:
        return
    mine = _factors.setdefault(sim_info.sim_id, [])
    for need, factor in _goals(sim_info, ledger, buff).items():
        stat = needs.find(sim_info, need)
        if stat is not None and factor != 1:
            stat.add_decay_rate_modifier(factor)
            mine.append((need, stat, factor))
    if position.STOMACH in position.pressed(ledger.living):
        stat = needs.find(sim_info, 'thirst') or needs.find(sim_info, 'hunger')
        if stat is not None:
            portion = _Portion(position.FULL_SOONER)
            stat.add_statistic_multiplier(portion)
            _fullness[sim_info.sim_id] = stat, portion


def settle(sim_info, amounts):
    """Of this drain and what a baby's type costs, only the larger counts. Returns what is left of the amounts."""
    left = dict(amounts)
    for need, stat, _ in _factors.get(sim_info.sim_id, ()):
        if left.get(need, 0) < 0:
            extra = abs(stat.base_decay_rate) * 60 * max(stat.get_decay_rate_modifier() - 1, 0)
            left[need] = min(left[need] + extra, 0)
    return left


def an_hour(sim_info, ledger):
    """What pressure costs mothers whose needs work in another way."""
    spots = position.pressed(ledger.living)
    ledger.pressed_for = ledger.pressed_for + 1 if spots else 0
    if not spots:
        return
    if position.BACK in spots and needs.find(sim_info, 'energy') is None:
        needs.change(sim_info, 'vampire energy', PRESSED_ENERGY)
    if position.BLADDER in spots and needs.find(sim_info, 'bladder') is None:
        needs.change(sim_info, 'energy', PRESSED_BLADDER)
    if sim_info.occult_types & OccultType.WEREWOLF and ledger.pressed_for >= LONG:
        needs.change(sim_info, 'fury', FURY)
    if sim_info.occult_types & OccultType.FAIRY:
        needs.change(sim_info, 'appetite', APPETITE)


def kicked(sim_info, moving):
    """A baby on her bladder makes it urgent."""
    if any(position.presses_on(fetus) == position.BLADDER for fetus in moving):
        if needs.find(sim_info, 'bladder') is not None:
            needs.change(sim_info, 'bladder', position.KICKED)


def show(sim_info, ledger):
    """Only the moods for how the babies lie, right after a nudge."""
    name = position.mood(ledger.living)
    moods.show(sim_info, {name: name} if name else {}, position.MOODS)
