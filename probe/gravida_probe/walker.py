"""Walk tuned test structures and collect pregnancy blockers. No game imports."""
from collections import namedtuple

from gravida_probe.classify import (
    classify_blacklist, classify_state, is_pregnancy_name)

Finding = namedtuple('Finding', 'category kind participant detail path inverted')

MAX_DEPTH = 16
MAX_NODES = 20000  # per interaction
_ATOMS = (str, bytes, int, float, bool, type(None))


def _name(value):
    return getattr(value, '__name__', None) or getattr(value, 'name', None) or str(value)


def _buff_name(value):
    # Tunable buff references may be wrapped as an object with a buff_type.
    if isinstance(value, type):
        return _name(value)
    return _name(getattr(value, 'buff_type', None) or value)


def _children(value):
    if isinstance(value, dict):
        return [(str(k), v) for k, v in value.items()]
    if isinstance(value, (list, tuple, set, frozenset)):
        return [(None, v) for v in value]
    names = []
    for klass in type(value).__mro__:
        slots = klass.__dict__.get('__slots__', ())
        names.extend((slots,) if isinstance(slots, str) else slots)
    names.extend(getattr(value, '__dict__', ()))
    result = []
    for name in dict.fromkeys(names):
        try:
            result.append((name, getattr(value, name)))
        except AttributeError:
            pass
    return result


class Walker:
    def __init__(self, state_test, trait_test, buff_test, test_set):
        self._state_test = state_test
        self._trait_test = trait_test
        self._buff_test = buff_test
        self._test_set = test_set
        self._seen = {}
        self.truncated = 0

    def scan_class(self, cls):
        """Scan the test-related attributes tuned on an interaction class."""
        findings = []
        self._seen = {}
        for name, value in list(vars(cls).items()):
            if 'test' in name.lower():
                self._walk(value, name, False, 0, findings)
        if len(self._seen) >= MAX_NODES:
            self.truncated += 1
        return list(dict.fromkeys(findings))

    def _walk(self, value, path, inverted, depth, out):
        if depth > MAX_DEPTH or isinstance(value, _ATOMS):
            return
        # Tuning is heavily shared, so visit each object once per scan. Storing
        # the object keeps it alive, which keeps its id unique.
        key = (id(value), inverted)
        if key in self._seen or len(self._seen) >= MAX_NODES:
            return
        self._seen[key] = value
        if isinstance(value, type):
            # Only follow references to shared test sets, not other tuning.
            if not issubclass(value, self._test_set):
                return
            flip = inverted != bool(getattr(value, 'invert_test', None))
            self._walk(getattr(value, 'test', None), path + '>' + _name(value),
                       flip, depth + 1, out)
            return
        if callable(value) and not isinstance(
                value, (self._state_test, self._trait_test, self._buff_test)):
            if hasattr(value, '__code__') or hasattr(value, '__func__'):
                return
        if self._inspect(value, path, inverted, out):
            return
        for name, child in _children(value):
            child_path = path if name is None else path + '.' + name
            self._walk(child, child_path, inverted, depth + 1, out)

    def _inspect(self, value, path, inverted, out):
        if isinstance(value, self._state_test):
            state = _name(value.value)
            operator = _name(value.operator_enum)
            category = classify_state(operator, state)
            if category is None and inverted and is_pregnancy_name(state):
                category = 'inverted'
            self._add(out, category, 'state', _name(value.who),
                      operator + ' ' + state, path, inverted)
            return True
        if isinstance(value, self._trait_test):
            names = [_name(t) for t in value.blacklist_traits or ()]
            kind = 'trait'
        elif isinstance(value, self._buff_test):
            names = [_buff_name(b) for b in value.blacklist or ()]
            names += [_name(t) for t in value.blacklist_tags or ()]
            kind = 'buff'
        else:
            return False
        related = sorted(n for n in names if is_pregnancy_name(n))
        self._add(out, classify_blacklist(names), kind, _name(value.subject),
                  ', '.join(related), path, inverted)
        return True

    @staticmethod
    def _add(out, category, kind, participant, detail, path, inverted):
        if category is not None:
            out.append(Finding(category, kind, participant, detail, path, inverted))
