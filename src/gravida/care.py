"""How the mother's life changes the size of her babies. No game imports."""
from gravida.care_data import BUFFS, FOODS, NOT_MEAT, OCCULTS, RATES

MOST_HELP, MOST_HARM = 0.15, 0.35  # for a whole pregnancy
LONGEST_STEP = 0.05  # of a pregnancy, for time we did not see

_PREFIXES = [(prefix.lower(), kind) for kind, names in BUFFS.items() for prefix in names]


def conditions(buff_names, foods=(), places=()):
    """The set of kinds that apply now."""
    buffs = [name.lower() for name in buff_names]
    found = {kind for prefix, kind in _PREFIXES if any(name.startswith(prefix) for name in buffs)}
    return found | set(foods) | set(places)


def kinds_of_food(names):
    text = ' '.join(names).lower()
    found = {kind for kind, parts in FOODS.items() if any(part in text for part in parts)}
    if any(part in text for part in NOT_MEAT):
        found.discard('meat')
    return found


def change(found, step, occults=()):
    """One baby's change in size after a step of the pregnancy (1 is all of it).

    occults names the types the baby inherits, none for a human one.
    """
    rates = dict(RATES)
    for occult in occults:
        rates.update(OCCULTS.get(occult, {}))
    amounts = [rates.get(kind, 0) for kind in found]
    help_ = min(sum(a for a in amounts if a > 0), MOST_HELP)
    harm = max(sum(a for a in amounts if a < 0), -MOST_HARM)
    return (help_ + harm) * min(max(step, 0.0), LONGEST_STEP)
