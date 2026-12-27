"""Attach our code to the game's own methods."""
from functools import wraps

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
