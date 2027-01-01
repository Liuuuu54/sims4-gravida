"""How each baby moves, by its temper and by what the mother is doing. No game imports."""
import random
import re

from gravida.ledger import SMALLEST
from gravida.sensations import DOING_BADLY, DOING_WELL

# The game's six infant temperaments. Each baby leans towards one from the start.
LEANINGS = ('calm', 'cautious', 'intense', 'sensitive', 'sunny', 'wiggly')
# How lively each is by itself and while she does something, compared to an even baby.
LIVELY = {
    'calm': (0.7, {'music': 0.5, 'moving': 0.3, 'meal': 1.8, 'talk': 1.2}),
    'cautious': (0.7, {'loud': 0.0, 'moving': 0.2, 'talk': 0.6, 'still': 2.0}),
    'intense': (1.1, {'loud': 2.0, 'moving': 1.8, 'music': 1.2, 'still': 0.8}),
    'sensitive': (1.0, {'loud': 2.5, 'music': 0.4, 'moving': 0.6, 'talk': 1.3}),
    'sunny': (1.0, {'music': 1.8, 'talk': 2.0, 'meal': 1.6, 'moving': 0.8}),
    'wiggly': (1.6, {'still': 1.6, 'music': 1.4, 'meal': 1.3}),
}
KINDS = ('poke', 'press', 'limbs', 'turn', 'relay', 'hiccups', 'busy')
# What each likes to do most.
FAVOURITES = {
    'calm': ('press', 'turn'), 'cautious': ('press', 'limbs'), 'intense': ('relay', 'poke'),
    'sensitive': ('poke', 'hiccups'), 'sunny': ('limbs', 'turn'), 'wiggly': ('busy', 'turn', 'limbs'),
}
# A noise makes them jump, a meal gives them hiccups.
ANSWERS = {'loud': ('poke', 'relay'), 'meal': ('hiccups', 'turn')}

# How long each shows, in seconds. The clips are written in tools/motion/stirs.py.
LENGTHS = {'poke': 1.4, 'press': 2.4, 'limbs': 2.3, 'turn': 2.7, 'relay': 2.0, 'hiccups': 6.6, 'busy': 7.2,
           'fight': 4.5, 'fight_many': 5.2, 'answer': 4.2,
           'drain': 6.6, 'barrage': 4.6, 'waves': 7.8, 'spark': 7.4, 'flutter': 5.2, 'hush': 8.2}
# What only a baby of that type does, now and then.
OCCULT_STIRS = {'VAMPIRE': 'drain', 'WEREWOLF': 'barrage', 'MERMAID': 'waves', 'WITCH': 'spark',
                'FAIRY': 'flutter', 'ALIEN': 'hush'}
OCCULT_SHARE = 0.2

EVERY = 5  # minutes between two looks at her
SEEN_FROM, STRONG_FROM = 0.50, 0.75  # of the pregnancy; before that only she feels them
OFTEN, LATE_OFTEN = 45, 25  # minutes between two movements of an even baby
WEAK, NIGHT = 0.3, 1.3
SLOWEST, SMALL, LARGE = 0.5, 0.96, 1.04  # how often the smallest baby moves; sizes at birth
FORCE = {'calm': -1, 'cautious': -1, 'intense': 1, 'wiggly': 1}
ENDINGS = ('_small', '', '_large')  # of the names of the clips, see tools/motion/overlay.py
REACTS = 0.22  # she does something about one in four or five
SOFT_BELOW = 0.35  # of the setting for how much the belly moves

# Whole words of an interaction's name, which looks like stereo_Dance or si_YogaMat.
_DOING = (
    ('loud', r'vacuum|blender|fireworks?|drums?|firealarm|rocketship|explosion|sledgehammer|chainsaw'),
    ('music', r'piano|guitar|violin|pipeorgan|karaoke|djbooth|stereo|headphones?|music|concert'
              r'|sing(?:ing|song|together|to)?'),
    ('moving', r'danc(?:e|ing)|workout|treadmill|yoga|swim(?:ming)?|climb(?:ing)?|jog(?:ging)?|ski(?:ing)?'
               r'|snowboard(?:ing)?|skat(?:e|ing)|basketball|soccer|sword(?:fight)?|punchingbag|horseriding'
               r'|ride|trampoline|slide|swings?|spinningbike'),
    ('meal', r'eat|food|drink|consume'),
    ('still', r'sleep|nap|relax|bath|bathtub|massage|meditat(?:e|ion)|read|knit(?:ting)?|watch|lounge'),
)
_DOING = [(kind, re.compile('(?:' + words + ')$')) for kind, words in _DOING]
_WORD = re.compile(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+')


def _words(name):
    """Single words, and each with the next one: YogaMat is yoga, mat and yogamat."""
    words = [word.lower() for word in _WORD.findall(name)]
    return words + [a + b for a, b in zip(words, words[1:])]


def doing(names, is_moving=False, is_talking=False, is_resting=False):
    """What she is up to, the most striking first."""
    words = [word for name in names for word in _words(name)]
    found = {kind for kind, pattern in _DOING if any(pattern.match(word) for word in words)}
    if is_moving:
        found.add('moving')
    if is_talking:
        found.add('talk')
    if is_resting and 'moving' not in found:
        found.add('still')
    if 'moving' in found:
        found.discard('still')
    return [kind for kind in ('loud', 'music', 'moving', 'talk', 'meal', 'still') if kind in found]


def leaning(fetus):
    """Identical twins share it, like everything that comes from the seed."""
    return random.Random(fetus.seed + 2).choice(LEANINGS)


def how_often(fetus):
    """A small baby moves less than one of ordinary size, and a harmed one hardly at all."""
    rate = SLOWEST + (1 - SLOWEST) * min(max((fetus.size - SMALLEST) / (1 - SMALLEST), 0), 1)
    return min(rate, WEAK) if fetus.condition <= DOING_BADLY else rate


def stir_chance(fetus, what, is_night=False):
    """The chance that a baby moves where others can see it, each time we look."""
    if fetus.lost or fetus.age < SEEN_FROM:
        return 0.0
    rate, answers = LIVELY[leaning(fetus)]
    for kind in what:
        rate *= answers.get(kind, 1.0)
    rate *= how_often(fetus)
    if is_night:
        rate *= NIGHT
    return min(rate * EVERY / (LATE_OFTEN if fetus.age >= STRONG_FROM else OFTEN), 0.8)


def kind_of_stir(fetus, what=(), rng=random):
    """What a baby does now: often a favourite of its own, or an answer to her."""
    liked = FAVOURITES[leaning(fetus)]
    answers = next((ANSWERS[kind] for kind in what if kind in ANSWERS), ())
    weights = [1 + 3 * (kind in liked) + 3 * (kind in answers) for kind in KINDS]
    return rng.choices(KINDS, weights)[0]


def seconds(stir):
    return LENGTHS.get(stir) or LENGTHS[stir.partition('_')[0]]


def force(fetus):
    """0 to 2. Care makes a baby big or small, and that counts most; its temper only tips a baby of ordinary size."""
    if fetus.condition <= DOING_BADLY or fetus.size < SMALL:
        found = 0
    elif fetus.condition >= DOING_WELL or fetus.size >= LARGE:
        found = 2
    else:
        found = 1 + FORCE.get(leaning(fetus), 0)
    return max(found - (fetus.age < STRONG_FROM), 0)


def strength(moving, setting):
    """The ending of the clip's name, by the strongest of those that move. None when none can be seen."""
    seen = [force(fetus) for fetus in moving if fetus.age >= SEEN_FROM]
    if setting <= 0 or not seen:
        return None
    return ENDINGS[max(max(seen) - (setting < SOFT_BELOW), 0)]
