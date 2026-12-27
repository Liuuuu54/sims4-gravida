"""How the mother's life changes the size of her babies. No game imports."""
from gravida.care_data import BUFFS, FOODS, NOT_DAIRY, NOT_MEAT, OCCULTS, RATES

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
    if any(part in text for part in NOT_DAIRY):
        found.discard('dairy')
    return found


def felt(found, babies):
    """The mother's one good and one bad feeling now, and why.

    Returns {(type, 'care' or 'harm'): kind}.

    babies lists the occult types of each baby, empty for a human one. The
    strongest need speaks, and an occult one before an ordinary one.
    """
    best = {}
    for occults in babies:
        rates = {kind: (rate, 'human') for kind, rate in RATES.items()}
        for occult in occults or ('HUMAN',):
            rates.update((kind, (rate, occult.lower()))
                         for kind, rate in OCCULTS.get(occult, {}).items())
        for kind in found:
            rate, who = rates.get(kind, (0, None))
            if rate:
                side = 'care' if rate > 0 else 'harm'
                best[side] = max(best.get(side, (0, False, '', '')),
                                 (abs(rate), who != 'human', who, kind))
    return {(who, side): kind for side, (_, _, who, kind) in best.items()}


def change(found, step, occults=()):
    """One baby's change in size after a step of the pregnancy (1 is all of it).

    occults names the types the baby inherits, none for a human one.
    """
    rates = dict(RATES)
    for occult in occults or ('HUMAN',):
        rates.update(OCCULTS.get(occult, {}))
    amounts = [rates.get(kind, 0) for kind in found]
    help_ = min(sum(a for a in amounts if a > 0), MOST_HELP)
    harm = max(sum(a for a in amounts if a < 0), -MOST_HARM)
    return (help_ + harm) * min(max(step, 0.0), LONGEST_STEP)
