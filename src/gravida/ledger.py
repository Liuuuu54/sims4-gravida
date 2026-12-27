"""The fetus ledger: who is on the way, how far along, and how big.

No game imports, so this can be tested outside the game. Times are in Sim
hours and ages run from 0 (conception) to 1 (full term).
"""
import json
import random

SAME_TIME_HOURS = 24
FIRST_TRIMESTER = 1 / 3
MAX_FETUSES = 6
# Shares of the chance this WooHoo would have had without a pregnancy.
CHANCES = {'superfecundation': 0.30, 'superfetation': 0.05}
CHANCE_AFTER_SUCCESS = 0.5  # each extra conception halves the next chance

SMALLEST, LARGEST = 0.9, 1.12
NATURAL_SPREAD = 0.04
BOY_BONUS = 0.01
RESILIENCE = (0.6, 1.4)  # share of harm that reaches the fetus: low is tough

EXTRA_FETUS = 0.15
MAX_BELLY = 1.45
PREMATURE = 0.75

SAVE_MARK = 0x47524156494441  # 'GRAVIDA'
CHUNK = 7  # bytes per saved number, so it always fits in 64 bits


def _clamp(value, low, high):
    return min(max(value, low), high)


class Fetus:
    FIELDS = ('father_id', 'conceived_at', 'seed', 'is_male', 'occult', 'origin',
              'age', 'growth', 'size', 'resilience', 'twin_group', 'extra',
              'sex_settled', 'game_seed', 'traits')

    def __init__(self, father_id, conceived_at, seed, is_male, occult=None, origin=None,
                 age=0.0, growth=1.0, size=None, resilience=None, twin_group=None,
                 extra=False, sex_settled=False, game_seed=None,
                 traits=None):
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
        self.extra = extra  # conceived after the game's own pregnancy began
        self.sex_settled = sex_settled
        self.game_seed = game_seed  # the whole pregnancy's, for the first conception
        self.traits = traits  # ids of what it inherits, such as being a vampire

    def care(self, amount):
        """Change size: positive for prenatal care, negative for harm."""
        if amount < 0:
            amount *= self.resilience
        self.size = _clamp(self.size + amount, SMALLEST, LARGEST)

    def set_sex(self, is_male):
        """Diet can still change the sex in the first trimester, not later."""
        if not self.sex_settled:
            self.is_male = is_male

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
        """Share of the ordinary chance that WooHoo adds a baby now."""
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
        added = [Fetus(father_id, now, seed, is_male, age=age, twin_group=group,
                       extra=kind != 'first', **details)
                 for _ in range(count)]
        self.fetuses += added
        return added

    def grow(self, progress):
        """Advance by a share of a normal pregnancy, at each fetus's own speed."""
        for fetus in self.fetuses:
            fetus.age = min(fetus.age + progress * fetus.growth, 1.0)

    def grow_to(self, age):
        """Follow the game's pregnancy, which the oldest fetus sets."""
        if self.fetuses and age > self.oldest_age:
            self.grow(age - self.oldest_age)

    def unsettled(self):
        return [f for f in self.fetuses if not f.sex_settled and f.age >= FIRST_TRIMESTER]

    def _first(self):
        return next((f for f in self.fetuses if not f.extra), None)

    def inherit(self, fetus, traits):
        """Fix what a fetus inherits the first time; identical twins share it."""
        if fetus.traits is None:
            twin = next((f for f in self.fetuses if f is not fetus and f.traits is not None
                         and f.twin_group is not None and f.twin_group == fetus.twin_group), None)
            fetus.traits = list(twin.traits if twin is not None else traits)
        return fetus.traits

    def seed_to_restore(self, game_seed):
        """The seed to put back if another mod rerolled a settled pregnancy."""
        first = self._first()
        if first is None or not first.sex_settled or first.game_seed in (None, game_seed):
            return None
        return first.game_seed

    def is_outdated(self, game_seed):
        first = self._first()
        return first is not None and first.game_seed != game_seed

    def sync_first(self, babies, father_id, conceived_at, game_seed=None):
        """Match the first conception to the game's own (seed, is_male) list.

        Fetuses we already know keep their size and age.
        """
        known = [f for f in self.fetuses if not f.extra]
        extras = [f for f in self.fetuses if f.extra]
        age = max((f.age for f in known), default=self.oldest_age)
        seeds = [seed for seed, _ in babies]
        first = []
        for seed, is_male in babies:
            fetus = next((f for f in known if f.seed == seed), None)
            if fetus is not None:
                known.remove(fetus)
                fetus.set_sex(is_male)
            else:
                fetus = Fetus(father_id, conceived_at, seed, is_male, age=age,
                              twin_group=seed if seeds.count(seed) > 1 else None)
            fetus.game_seed = game_seed
            first.append(fetus)
        self.fetuses = first + extras
        return first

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

    def to_numbers(self):
        """Pack for the save file, which only has room for a list of numbers."""
        raw = json.dumps(self.to_data(), separators=(',', ':')).encode()
        chunks = [int.from_bytes(raw[i:i + CHUNK].ljust(CHUNK), 'big')
                  for i in range(0, len(raw), CHUNK)]
        return [SAVE_MARK] + chunks

    @classmethod
    def from_numbers(cls, numbers):
        """Returns None when the numbers are not ours or are damaged."""
        if not numbers or numbers[0] != SAVE_MARK:
            return None
        try:
            raw = b''.join(int(n).to_bytes(CHUNK, 'big') for n in numbers[1:])
            return cls.from_data(json.loads(raw.decode()))
        except (ValueError, TypeError, AttributeError, OverflowError):
            return None
