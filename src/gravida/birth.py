"""How a pregnancy ends: loss, early or late labor, and birth traits. No game imports."""
import math

from gravida.ledger import FIRST_TRIMESTER, PREMATURE

ROBUST, FRAIL = 0.06, -0.04  # what care did, not the natural size

VIABLE = 0.55  # younger babies cannot live outside
LOSS_WARNING, LOSS = -0.08, -0.10
LOSS_WINDOW = VIABLE - FIRST_TRIMESTER
LOSS_RISK = 20.0

EARLIEST, LATEST = 0.70, 0.95  # when labor counts as early
HARM_WITHOUT_RISK = 0.03
RISK = 8.0
WOOHOO_FROM, WOOHOO_RISK = 0.85, 0.05

WELL_KEPT = 0.04
OVERDUE, LONGEST = 1.04, 1.10
SAFELY_GROWN = PREMATURE + 0.01


def outcome(fetus, allow_premature=True):
    """The one lasting mark this baby is born with, or None."""
    if allow_premature and fetus.is_premature:
        return 'premature'
    if fetus.condition <= FRAIL:
        return 'frail'
    return 'robust' if fetus.condition >= ROBUST else None


def is_stillborn(fetus):
    """Early labor came before it could live. Only ever a younger sibling."""
    return fetus.stopped and fetus.age < VIABLE


def nears_loss(fetus):
    return not fetus.lost and fetus.age < VIABLE and fetus.condition <= LOSS_WARNING


def loss_chance(ledger, fetus, step):
    """The chance of losing this fetus during a step in which it was harmed.

    Never before its mother was warned. The first trimester is left out: until
    it ends, other mods may still exchange the game's own babies.
    """
    if (not fetus.warned or ledger.in_labor or not nears_loss(fetus) or fetus.condition > LOSS
            or ledger.oldest_age < FIRST_TRIMESTER or step <= 0):
        return 0.0
    return 1 - math.exp(-LOSS_RISK * (LOSS_WARNING - fetus.condition) * step / LOSS_WINDOW)


def _worst(ledger):
    return min((f.condition for f in ledger.living), default=0.0)


def nears_early_labor(ledger):
    return (not ledger.in_labor and VIABLE <= ledger.oldest_living_age < LATEST
            and _worst(ledger) <= FRAIL)


def early_labor_chance(ledger, step):
    """The chance that labor starts during a step of the pregnancy.

    Only a badly harmed baby brings it on; the worst one decides.
    """
    if ledger.in_labor or not EARLIEST <= ledger.oldest_living_age < LATEST:
        return 0.0
    harm = -_worst(ledger) - HARM_WITHOUT_RISK
    if harm <= 0 or step <= 0:
        return 0.0
    return 1 - math.exp(-RISK * harm * step / (LATEST - EARLIEST))


def woohoo_labor_chance(ledger):
    if ledger.in_labor or not WOOHOO_FROM <= ledger.oldest_living_age < LATEST:
        return 0.0
    return WOOHOO_RISK


def holds_labor(ledger):
    """Babies who are all well kept stay longer, most of all for a younger one."""
    if ledger.in_labor or not ledger.living or _worst(ledger) < WELL_KEPT:
        return False
    behind = SAFELY_GROWN - min(f.age for f in ledger.living)
    return ledger.oldest_age < min(max(ledger.oldest_age + behind, OVERDUE), LONGEST)
