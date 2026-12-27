"""Attach our code to the game's own methods."""
from functools import wraps

import services
import sims4.log

logger = sims4.log.Logger('Gravida')


def run_after(cls, name, after):
    """Run after(self) once the original method is done, never breaking it."""
    original = getattr(cls, name)

    @wraps(original)
    def wrapper(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        try:
            after(self)
        except Exception:
            logger.exception('Failed after {}', name)
        return result
    setattr(cls, name, wrapper)


def replace(cls, name, new):
    """Call new(original, self, ...) instead of the original method."""
    original = getattr(cls, name)

    @wraps(original)
    def wrapper(self, *args, **kwargs):
        return new(original, self, *args, **kwargs)
    setattr(cls, name, wrapper)


def when_loaded(kind, action):
    """Run action() once a kind of tuning is loaded.

    An error there would stop the game from loading anything, saves included.
    """
    def guarded(_manager):
        try:
            action()
        except Exception:
            logger.exception('Failed after loading {}', kind)
    services.get_instance_manager(kind).add_on_load_complete(guarded)
