"""How the mother's life changes the size of her babies. No game imports."""
from gravida.care_data import BUFFS, RATES, TRACKERS

MOST_HELP, MOST_HARM = 0.15, 0.35  # for a whole pregnancy
LONGEST_STEP = 0.05  # of a pregnancy, for time we did not see

_PREFIXES = [(prefix.lower(), kind) for kind, names in BUFFS.items() for prefix in names]


def strength(value, start, full):
    """0 to 1: how far a value is on its way from start to full."""
    return min(max((value - start) / (full - start), 0.0), 1.0)


def conditions(buff_names, trackers):
    """What applies now, as {kind: strength}.

    trackers holds the value of every installed tracker by id.
    """
    names = [name.lower() for name in buff_names]
    found = {kind: 1.0 for prefix, kind in _PREFIXES
             if any(name.startswith(prefix) for name in names)}
    for key, kind, start, full in TRACKERS:
        if key in trackers:
            found[kind] = strength(trackers[key], start, full)
    return {kind: value for kind, value in found.items() if value > 0}


def change(found, step):
    """The change in size after a step of the pregnancy (1 is all of it)."""
    amounts = [RATES[kind] * value for kind, value in found.items()]
    help_ = min(sum(a for a in amounts if a > 0), MOST_HELP)
    harm = max(sum(a for a in amounts if a < 0), -MOST_HARM)
    return (help_ + harm) * min(max(step, 0.0), LONGEST_STEP)
