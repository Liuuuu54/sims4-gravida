"""Decide whether a single tuned test blocks pregnant Sims. No game imports."""

BLOCKS = 'blocks'          # blocks at some point before labor
LABOR_ONLY = 'labor_only'  # blocks only during active labor
PET = 'pet'                # concerns cat, dog or horse pregnancies

_PET_WORDS = ('cat', 'dog', 'horse')


def is_pregnancy_name(name):
    return 'pregnan' in (name or '').lower()


def _scope(name):
    lowered = name.lower()
    # "Pregnant_InLabor" is human; pet states look like "PregnantCat_NotShowing".
    if any('pregnant' + w in lowered or w + '_' in lowered or '_' + w in lowered
           for w in _PET_WORDS):
        return PET
    return LABOR_ONLY if 'inlabor' in lowered else BLOCKS


def classify_state(operator_name, state_name):
    """Return a category, or None when the test does not block pregnancy."""
    if not is_pregnancy_name(state_name):
        return None
    op = (operator_name or '').upper().replace('_', '')
    scope = _scope(state_name)
    if op in ('NOTEQUAL', 'LESS'):
        # "!= NotPregnant" requires a pregnancy; nothing is "< NotPregnant".
        return None if 'notpregnant' in state_name.lower() else scope
    if op == 'LESSOREQUAL':
        # "<= InLabor" is always true.
        return None if scope == LABOR_ONLY else scope
    if op == 'EQUAL':
        return scope if 'notpregnant' in state_name.lower() else None
    return None


def classify_blacklist(names):
    """Category for a trait or buff blacklist, or None if unrelated."""
    scopes = {_scope(n) for n in names if is_pregnancy_name(n)}
    for category in (BLOCKS, LABOR_ONLY, PET):
        if category in scopes:
            return category
    return None
