"""The fetus ledger: who is on the way, how far along, and how big.

No game imports, so this can be tested outside the game. Times are in Sim
hours and ages run from 0 (conception) to 1 (full term).
"""
import random

SAME_TIME_HOURS = 24
FIRST_TRIMESTER = 1 / 3
MAX_FETUSES = 6
CHANCES = {'superfecundation': 0.30, 'superfetation': 0.05}
CHANCE_AFTER_SUCCESS = 0.5  # each extra conception halves the next chance

SMALLEST, LARGEST = 0.9, 1.12
NATURAL_SPREAD = 0.04
BOY_BONUS = 0.01
RESILIENCE = (0.6, 1.4)  # share of harm that reaches the fetus: low is tough

EXTRA_FETUS = 0.15
MAX_BELLY = 1.45
PREMATURE = 0.75


def _clamp(value, low, high):
    return min(max(value, low), high)


class Fetus:
    FIELDS = ('father_id', 'conceived_at', 'seed', 'is_male', 'occult', 'origin',
              'age', 'growth', 'size', 'resilience', 'twin_group')

    def __init__(self, father_id, conceived_at, seed, is_male, occult=None, origin=None,
                 age=0.0, growth=1.0, size=None, resilience=None, twin_group=None):
        # Everything innate comes from the seed, so twins sharing it are alike.
        rng = random.Random(seed)
        natural = 1 + rng.uniform(-NATURAL_SPREAD, NATURAL_SPREAD)
        toughness = rng.uniform(*RESILIENCE)
        self.father_id = father_id
        self.conceived_at = conceived_at
        self.seed = seed
        self.is_male = is_male
        self.occult = occult
        self.origin = origin
        self.age = age
        self.growth = growth
        self.size = natural + (BOY_BONUS if is_male else 0) if size is None else size
        self.resilience = toughness if resilience is None else resilience
        self.twin_group = twin_group

    def care(self, amount):
        """Change size: positive for prenatal care, negative for harm."""
        if amount < 0:
            amount *= self.resilience
        self.size = _clamp(self.size + amount, SMALLEST, LARGEST)

    @property
    def is_premature(self):
        return self.age < PREMATURE


class Ledger:
    def __init__(self, fetuses=()):
        self.fetuses = list(fetuses)

    @property
    def oldest_age(self):
        return max((f.age for f in self.fetuses), default=0.0)

    def conception_kind(self, now):
        """What conceiving now would be, or None when it cannot happen."""
        if not self.fetuses:
            return 'first'
        if len(self.fetuses) >= MAX_FETUSES:
            return None
        if now - min(f.conceived_at for f in self.fetuses) <= SAME_TIME_HOURS:
            return 'superfecundation'
        return 'superfetation' if self.oldest_age < FIRST_TRIMESTER else None

    def chance(self, now):
        """Chance that WooHoo adds a baby to an existing pregnancy."""
        conceptions = len({f.conceived_at for f in self.fetuses})
        base = CHANCES.get(self.conception_kind(now), 0.0)
        return base * CHANCE_AFTER_SUCCESS ** max(conceptions - 1, 0)

    def add(self, now, father_id, seed, is_male, identical=1, **details):
        """Add one conception; identical twins share everything innate."""
        kind = self.conception_kind(now)
        if kind is None:
            return []
        # Conceived within a day of the first: counted as the same age.
        age = self.oldest_age if kind == 'superfecundation' else 0.0
        count = min(identical, MAX_FETUSES - len(self.fetuses))
        group = seed if count > 1 else None
        added = [Fetus(father_id, now, seed, is_male, age=age, twin_group=group, **details)
                 for _ in range(count)]
        self.fetuses += added
        return added

    def grow(self, progress):
        """Advance by a share of a normal pregnancy, at each fetus's own speed."""
        for fetus in self.fetuses:
            fetus.age = min(fetus.age + progress * fetus.growth, 1.0)

    def care(self, amount):
        for fetus in self.fetuses:
            fetus.care(amount)

    def belly(self):
        parts = sorted((f.age * f.size for f in self.fetuses), reverse=True)
        if not parts:
            return 0.0
        return min(parts[0] + EXTRA_FETUS * sum(parts[1:3]), MAX_BELLY)

    def to_data(self):
        return [{name: getattr(f, name) for name in Fetus.FIELDS} for f in self.fetuses]

    @classmethod
    def from_data(cls, data):
        # Ignore unknown fields so newer saves still load in older versions.
        return cls(Fetus(**{k: v for k, v in item.items() if k in Fetus.FIELDS})
                   for item in data)
