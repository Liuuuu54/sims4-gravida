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
WORST, BEST = -0.15, 0.12  # what care can do, whatever the natural size
MAX_AGE = 1.12  # overdue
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
              'age', 'growth', 'condition', 'resilience', 'twin_group', 'extra',
              'sex_settled', 'game_seed', 'traits', 'natural', 'stopped', 'lost', 'haunted',
              'place', 'back', 'rests')

    def __init__(self, father_id, conceived_at, seed, is_male, occult=None, origin=None,
                 age=0.0, growth=1.0, size=None, resilience=None, twin_group=None,
                 extra=False, sex_settled=False, game_seed=None,
                 traits=None, natural=None, stopped=False, condition=None, lost=False,
                 haunted=False, place=None, back=None, rests=0):
        # Everything innate comes from the seed, so twins sharing it are alike.
        rng = random.Random(seed)
        innate = 1 + rng.uniform(-NATURAL_SPREAD, NATURAL_SPREAD) + (BOY_BONUS if is_male else 0)
        toughness = rng.uniform(*RESILIENCE)
        self.father_id = father_id
        self.conceived_at = conceived_at
        self.seed = seed
        self.is_male = is_male
        self.occult = occult
        self.origin = origin
        self.age = age
        self.growth = growth
        self.natural = innate if natural is None else natural
        if condition is None:  # older saves only have the size
            condition = 0.0 if size is None else size - self.natural
        self.condition = condition  # what care did: 0 is untouched
        self.resilience = toughness if resilience is None else resilience
        self.twin_group = twin_group
        self.extra = extra  # conceived after the game's own pregnancy began
        self.sex_settled = sex_settled
        self.game_seed = game_seed  # the whole pregnancy's, for the first conception
        self.traits = traits  # ids of what it inherits, such as being a vampire
        self.stopped = stopped  # labor began early, so it grows no further
        self.lost = lost  # kept as a record, so the game's own babies still match
        self.haunted = haunted  # a parent was a ghost when it was conceived
        # Where it lies, see womb.py, and how far towards her back, 0 to 1.
        self.place = None if place is None else tuple(place)
        self.back = round(random.Random(seed + 3).uniform(0, 0.9), 2) if back is None else back
        self.rests = rests  # hours it stays where a nudge put it
        self.warned = False  # not saved: the mother is warned again after loading

    def care(self, amount):
        """Positive for prenatal care, negative for harm."""
        if amount < 0:
            amount *= self.resilience
        self.condition = _clamp(self.condition + amount, WORST, BEST)

    def set_sex(self, is_male):
        """Diet can still change the sex in the first trimester, not later."""
        if not self.sex_settled:
            self.is_male = is_male

    @property
    def size(self):
        return _clamp(self.natural + self.condition, SMALLEST, LARGEST)

    @property
    def is_premature(self):
        return self.age < PREMATURE


class Ledger:
    def __init__(self, fetuses=()):
        self.fetuses = list(fetuses)
        # How far they are past the game's own pregnancy, once labor is held back.
        self.overdue = None
        self.tight = 0  # practice contractions, 0 to 3; not saved, they last hours
        self.temper = 0.0  # of a werewolf baby, up to 100; not saved either
        self.gloom = 0.0  # soaked up by a fairy baby, the same
        self.magic = 0.0  # held by a spellcaster baby, the same
        self.hurries = False  # the player lets her run
        self.ran = 0.0  # metres she still feels; not saved
        self.pressed_for = 0  # hours a baby has been pressing on something; not saved
        self.comforted = None  # the hour she last got something out of touching her belly; not saved

    @property
    def living(self):
        return [f for f in self.fetuses if not f.lost]

    @property
    def oldest_age(self):
        """The pregnancy's own age, even when the oldest fetus was lost."""
        return max((f.age for f in self.fetuses), default=0.0)

    @property
    def oldest_living_age(self):
        return max((f.age for f in self.living), default=0.0)

    @property
    def in_labor(self):
        return any(f.stopped for f in self.fetuses)

    def start_early_labor(self):
        """They all come out together, at the age they have now."""
        for fetus in self.fetuses:
            fetus.stopped = True

    def conception_kind(self, now):
        """What conceiving now would be, or None when it cannot happen."""
        if not self.fetuses:
            return 'first'
        if len(self.living) >= MAX_FETUSES:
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
        count = min(identical, MAX_FETUSES - len(self.living))
        group = seed if count > 1 else None
        added = [Fetus(father_id, now, seed, is_male, age=age, twin_group=group,
                       extra=kind != 'first', **details)
                 for _ in range(count)]
        self.fetuses += added
        return added

    def grow(self, progress):
        """Advance by a share of a normal pregnancy, at each fetus's own speed."""
        for fetus in self.fetuses:
            fetus.age = min(fetus.age + progress * fetus.growth, MAX_AGE)

    def grow_to(self, age):
        """Follow the game's pregnancy, which the oldest fetus sets."""
        if self.fetuses and not self.in_labor and age > self.oldest_age:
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

    def sync_first(self, babies, father_id, conceived_at, game_seed=None, is_full=False,
                   haunted=False):
        """Match the first conception to the game's own (seed, is_male) list.

        Fetuses we already know keep their size and age. In a full household the
        game leaves out babies it has no room for now; those are not forgotten.
        """
        known = [f for f in self.fetuses if not f.extra]
        extras = [f for f in self.fetuses if f.extra]
        age = max((f.age for f in known), default=self.oldest_age)
        haunted = known[0].haunted if known else haunted
        seeds = [seed for seed, _ in babies]
        first = []
        for seed, is_male in babies:
            fetus = next((f for f in known if f.seed == seed), None)
            if fetus is not None:
                known.remove(fetus)
                fetus.set_sex(is_male)
            else:
                fetus = Fetus(father_id, conceived_at, seed, is_male, age=age,
                              twin_group=seed if seeds.count(seed) > 1 else None,
                              haunted=haunted)
            fetus.game_seed = game_seed
            first.append(fetus)
        left_out = [f for f in known if is_full and f.game_seed == game_seed]
        self.fetuses = first + left_out + extras
        return first

    def belly(self):
        parts = sorted((f.age * f.size for f in self.living), reverse=True)
        if not parts:
            return 0.0
        return min(parts[0] + EXTRA_FETUS * sum(parts[1:3]), MAX_BELLY)

    def to_data(self):
        data = [{name: getattr(f, name) for name in Fetus.FIELDS} for f in self.fetuses]
        if self.hurries and data:
            data[0]['hurries'] = True  # older versions skip what they do not know
        return data

    @classmethod
    def from_data(cls, data):
        # Ignore unknown fields so newer saves still load in older versions.
        ledger = cls(Fetus(**{k: v for k, v in item.items()
                              if k in Fetus.FIELDS or k == 'size'})
                     for item in data)
        ledger.hurries = any(item.get('hurries') is True for item in data)
        return ledger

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
