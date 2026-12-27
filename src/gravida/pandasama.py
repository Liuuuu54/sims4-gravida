"""Our switches also cover the loss and early labor of Pandasama Childbirth.

Both begin with a trait on the mother. While a switch is off she simply never
gets it; nothing is saved, so switching back on or removing this mod undoes it.
"""
from traits.trait_tracker import TraitTracker

from gravida import settings
from gravida.hooks import replace

SWITCHES = {
    12776269339954784411: 'pregnancy_loss',  # stillbirth
    11059285268283744636: 'premature_births',  # PPROM
    12533346459849496235: 'premature_births',  # placental abruption
}


def _can_add_trait(original, tracker, trait, *args, **kwargs):
    switch = SWITCHES.get(getattr(trait, 'guid64', None))
    if switch is not None and not settings.get(switch):
        return False
    return original(tracker, trait, *args, **kwargs)


replace(TraitTracker, 'can_add_trait', _can_add_trait)
