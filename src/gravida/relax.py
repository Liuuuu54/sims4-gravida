"""Decide which tests forbid things to pregnant Sims, and relax them.

No game imports, so this can be tested outside the game.
"""
import copy
import re

HUMAN_STATE = re.compile(r'^Pregnant_')  # pets use PregnantCat_, PregnantDog_, ...
HUMAN_BUFF = re.compile(
    r'^buff_Pregnancy_(InLabor|NotShowing|Trimester[123])(_Male|_HatesChildren)?$')
# Game tuning ids are small. Mods use 64-bit hashes; their tuning is left alone.
FIRST_MOD_ID = 1 << 32

# Dying in labor would lose the babies. The base game protects Sims as soon as
# they are showing, which would make them immortal for most of the pregnancy.
BLOCK_IN_LABOR = re.compile(r'death', re.I)
# Trying for a baby is allowed for as long as another one can be conceived.
TRYING = re.compile(r'try_?for_?baby', re.I)
# Not restrictions: they pick content for Sims who are or are not pregnant.
LEAVE_ALONE = re.compile(
    r'science_?baby|makepregnant|^(testset_)?doctor_|duedate|feelbaby|'
    r'sharebignews|determinebabygender|matebreed', re.I)


def _name(value):
    return getattr(value, '__name__', None) or getattr(value, 'name', None) or str(value)


def _buff_name(value):
    return _name(value if isinstance(value, type) else getattr(value, 'buff_type', None) or value)


def forbids_pregnancy(operator, state):
    """True when a state test fails at some point of a human pregnancy."""
    if not HUMAN_STATE.match(state or ''):
        return False
    operator = operator.upper().replace('_', '')
    not_pregnant = state.endswith('_NotPregnant')
    if operator in ('NOTEQUAL', 'LESS'):
        return not not_pregnant
    if operator == 'LESSOREQUAL':
        return not state.endswith('_InLabor')
    return operator == 'EQUAL' and not_pregnant


def _is_test_list(value):
    # The game's tuned structures are tuple subclasses that cannot be rebuilt
    # from their items, so accept only plain sequences and its test lists.
    return type(value) in (list, tuple) or (
        isinstance(value, list) and hasattr(value, 'run_tests'))


class TestSetVariant:
    """Stands in for a shared test set, but runs a different list of tests."""

    def __init__(self, test_set, tests):
        self._test_set = test_set
        self._tests = tests
        self.expected_kwargs = None  # filled in by the game's resolver

    def __getattr__(self, name):
        if name.startswith('__') or name in ('_test_set', '_tests'):
            raise AttributeError(name)
        return getattr(self._test_set, name)

    def __call__(self, resolver=None, **_):
        return self._tests.run_tests(
            resolver, resolver.skip_safe_tests, resolver.search_for_tooltip)


class Relaxer:
    def __init__(self, state_test, buff_test, labor_state, less_or_equal, not_equal,
                 first_trimester=None):
        """labor_state is the last pregnancy state, so "<= labor" always passes.

        The operators are (function, enum member) pairs. Tests for deaths use
        not_equal instead, which passes until labor.
        """
        self._state_test = state_test
        self._buff_test = buff_test
        self._labor_state = labor_state
        self._always, self._until_labor = less_or_equal, not_equal
        self._first_trimester = first_trimester
        self.changed = 0

    def tests(self, value, until_labor=False):
        """Return value with pregnancy blockers relaxed; the original is untouched."""
        if _is_test_list(value):
            items = [self.tests(item, until_labor) for item in value]
            if all(new is old for new, old in zip(items, value)):
                return value
            return type(value)(items)
        if isinstance(value, self._state_test):
            return self._state(value, until_labor)
        if isinstance(value, self._buff_test) and not until_labor:
            return self._buff(value)
        return value

    def trying(self, value):
        """Like tests, but only up to the end of the first trimester."""
        if _is_test_list(value):
            items = [self.trying(item) for item in value]
            if all(new is old for new, old in zip(items, value)):
                return value
            return type(value)(items)
        if (isinstance(value, self._state_test) and self._first_trimester is not None
                and forbids_pregnancy(_name(value.operator_enum), _name(value.value))):
            relaxed = copy.copy(value)
            relaxed.value = self._first_trimester
            relaxed.operator, relaxed.operator_enum = self._always
            self.changed += 1
            return relaxed
        return value

    def _state(self, test, until_labor):
        if not forbids_pregnancy(_name(test.operator_enum), _name(test.value)):
            return test
        # Test sets hold one alternative per species. Removing the human test
        # would make its alternative pass for pregnant pets as well.
        relaxed = copy.copy(test)
        relaxed.value = self._labor_state
        relaxed.operator, relaxed.operator_enum = (
            self._until_labor if until_labor else self._always)
        self.changed += 1
        return relaxed

    def _buff(self, test):
        blacklist = test.blacklist or ()
        kept = [b for b in blacklist if not HUMAN_BUFF.match(_buff_name(b))]
        if len(kept) == len(blacklist):
            return test
        relaxed = copy.copy(test)
        relaxed.blacklist = type(blacklist)(kept) if kept else None
        self.changed += 1
        return relaxed


def _relax_attributes(cls, relax):
    for name, value in list(vars(cls).items()):
        if 'test' in name.lower() and _is_test_list(value):
            relaxed = relax(value)
            if relaxed is not value:
                setattr(cls, name, relaxed)


def _relax_test_set(cls, relaxer, variants):
    if (cls.guid64 >= FIRST_MOD_ID or cls.invert_test is not None
            or LEAVE_ALONE.search(cls.__name__)):
        return
    if TRYING.search(cls.__name__):
        cls.test = relaxer.trying(cls.test)
        return
    original = cls.test
    relaxed = relaxer.tests(original)
    if relaxed is not original:
        variants[cls] = TestSetVariant(cls, relaxer.tests(original, until_labor=True))
        cls.test = relaxed


def _relax_interaction(cls, relaxer, variants):
    if cls.guid64 >= FIRST_MOD_ID or LEAVE_ALONE.search(cls.__name__):
        return
    if BLOCK_IN_LABOR.search(cls.__name__):
        tests = getattr(cls, 'test_globals', None) or ()
        if any(isinstance(t, type) and t in variants for t in tests):
            cls.test_globals = type(tests)(
                [variants.get(t, t) if isinstance(t, type) else t for t in tests])
        return
    _relax_attributes(cls, relaxer.trying if TRYING.search(cls.__name__) else relaxer.tests)


def relax_all(test_sets, interactions, relaxer):
    """Relax shared test sets, then interactions. Returns (class, error) failures."""
    variants, failures = {}, []
    for classes, relax in ((test_sets, _relax_test_set), (interactions, _relax_interaction)):
        for cls in classes:
            try:
                relax(cls, relaxer, variants)
            except Exception as error:
                # One odd interaction must not leave all the others restricted.
                failures.append((cls.__name__, repr(error)))
    return failures
