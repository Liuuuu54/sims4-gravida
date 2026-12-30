"""What counts as prenatal care or harm. The only file that knows about packs.

The standard is our own and reads no other mod. Buffs are matched by the start
of their name, so a missing pack simply never matches.
"""

# How much each kind changes a baby's size when it lasts the whole pregnancy.
# These apply to every baby, unless its occult type below says otherwise.
RATES = {
    'good meal': 0.08,
    'sleep': 0.06,
    'rest': 0.06,
    'light exercise': 0.05,
    'drinking': -0.20,
    'smoking': -0.20,
    'caffeine': -0.05,
    'poor diet': -0.10,
    'hungry': -0.08,
    'starving': -0.25,
    'exhausted': -0.15,
    'strenuous exercise': -0.10,
    'heat': -0.15,
    'cold': -0.15,
    'toxins': -0.15,
}

BUFFS = {
    'good meal': ('buff_Food_Cooking_2', 'buff_Food_Cooking_3', 'buff_Food_Cooking_4',
                  'buff_Food_Cooking_5', 'buff_Food_Cooking_Ingredients_Good'),
    'sleep': ('buff_Sim_IsSleeping',),
    'rest': ('Buffs_RelaxingMassage', 'buff_Object_MassageTable_RelaxingMassage',
             'buff_Object_MassageTable_DeeplyRelaxed', 'buff_Object_MassageTable_HotAndHappy',
             'buff_Object_MassageChair_FabulousFeet', 'buff_Object_Bathtub-Relax',
             'buff_Object_Bathtub_RelaxingLavender', 'buff_Object_Bathtub_RestorativeSoak'),
    'light exercise': ('buff_Object_Fitness_GoodWorkout', 'Buffs_YogaBliss',
                       'buff_Object_YogaMat_CenteredAndFocused'),
    'drinking': ('buff_Object_Drink_Bartending_', 'buff_NectarJuiceMood_', 'buff_Drink_Nectar_',
                 'buff_JuiceKeg_BlueRaspberry', 'buff_JuiceKeg_Dragonfruit',
                 'buff_JuiceKeg_PassionFruit', 'buff_JuiceKeg_Pineapple',
                 'buff_JuiceKeg_KegStand'),
    'smoking': ('buff_Object_BubbleBlower_Use_', 'buff_Object_BubbleBlower_Using'),
    'caffeine': ('buff_Object_Coffee-Overload',),
    'poor diet': ('buff_Food_Cooking_0', 'buff_Food_Cooking_Ingredients_Bad'),
    'hungry': ('Buff_Motives_Hunger_Hungry', 'buff_Motives_Vampire_Thirst_NeedToFeed'),
    'starving': ('Buff_Motives_Hunger_Starving', 'buff_Motives_Vampire_Thirst_Parched',
                 'buff_Motives_Vampire_Thirst_IrresistibleThirst'),
    'exhausted': ('Buff_Motives_Energy_Exhausted', 'Buff_NoSleep_24Hours'),
    'strenuous exercise': ('buff_Object_Fitness_VeryFatigued', 'buff_Object_Fitness-Sore'),
    'heat': ('buff_Temperature_Overheating', 'buff_Temperature_Melting'),
    'cold': ('buff_Temperature_Freezing',),
    'toxins': ('buff_MoldSystem_Toxic_', 'buff_Object_ChemistryLab_ToxicFumes',
               'buff_FoodPoisoning_Active'),
    # These only matter to some occult babies.
    'garlic': ('Buffs_GarlicIrritation', 'buff_GarlicBraid_GarlicSickness'),
    'water': ('Buffs_Swimming', 'Buff_Pool_Happy_RelaxingSwim', 'buff_Object_Bathtub',
              'Buffs_MermaidicKelp'),
    'dehydrated': ('Buffs_Dehydrated',),
    'magic': ('buff_AtMagicHQ', 'Buffs_charged', 'buff_WitchOccult_Charge_1',
              'Buffs_witchPotion', 'Buffs_spellBook'),
    'wild magic': ('Buffs_overCharged', 'Buffs_dangerouslyCharged', 'buff_WitchOccult_Charge_2',
                   'buff_WitchOccult_Charge_3', 'buff_MagicDuel_Lose', 'buff_Curses_Repulsiveness',
                   'buff_Curses_MarkedForDeath', 'buff_Curses_NightStalker'),
    'stars': ('Buff_RecentStargaze', 'Buff_ConstellationFormations',
              'Buff_Object_Rocketship_ExploredSpace', 'Buff_Object_Rocketship_OrbitedMoon',
              'Buff_Region_Generic_AlienWorld'),
    'sickness': ('Buffs_Sick_', 'Buffs_Sickness', 'Buff_SicknessAncient'),
    'nature': ('Buff_InspiredByNature', 'Buff_InvigoratedByNature', 'Buffs_Gardening',
               'buff_ListeningNatureSounds', 'buff_CampingForest_Refreshed'),
    'filth': ('Buffs_evilSmog', 'buff_Dust_State_Filthy', 'Buff_Motives_Hygiene_Filthy'),
}

# What she ate or drank in the last hours, by parts of the names of the object
# and its recipe. The game has no other sign of meat or fish we can read.
MEAL_HOURS = 6
FOODS = {
    'plasma': ('plasma',),
    'garlic': ('garlic',),
    'wolfsbane': ('wolfsbane',),
    'meat': ('steak', 'burger', 'hamburg', 'meat', 'bacon', 'ribs', 'sausage', 'chicken',
             'turkey', 'beef', 'pork', 'hotdog', 'hamdinner', 'hamcheese', 'pepperoni', 'kebab',
             'kabob', 'lamb', 'duck', 'crownroast', 'shaakroast'),
    'seafood': ('fish', 'salmon', 'tuna', 'shrimp', 'lobster', 'crabcake', 'crablinguine',
                'clam', 'caviar', 'ceviche', 'seafood', 'seaweed', 'kelp', 'pokebowl'),
    # Not care or harm: dairy only makes the chest grow a little.
    'dairy': ('milk', 'cheese', 'yogurt', 'icecream', 'gelato', 'custard', 'cafelatte',
              'coffee_latte', 'cappuccino', 'macchiato', 'espresso_mocha', 'coffee_mocha',
              'parfait', 'tiramisu', 'cannoli', 'quiche', 'paneer', 'pizza', 'lasagna',
              'alfredo'),
}
NOT_MEAT = ('veg', 'tofu', 'faux', 'meatless', 'substitute', 'mealworm', 'mushroom', 'cakeham')
NOT_DAIRY = ('lactosefree', 'vegan', 'soy', 'sorbet', 'cowplant', 'breast', 'marinara')
DAIRY_HOURS = 24

# Where she is also counts: 'sunlight', 'night sky', 'water' and the phase of the
# moon come from the game's world instead of from buffs. So do 'crystals' she
# carries, 'joy' and 'gloom', the strong feelings around her, and 'creating', when
# she is inspired or focused.

# Each occult type has moon phases of its own. Human babies have none, so a baby
# that never answers to the moon is a hint in itself.
MOONS = {
    'VAMPIRE': ('new moon',),  # the darkest night
    'WITCH': ('waxing crescent',),  # power begins to gather
    'FAIRY': ('first quarter', 'third quarter'),  # the two the game's fairies lack
    'MERMAID': ('waxing gibbous', 'waning gibbous'),  # the tide coming in, then going out
    'WEREWOLF': ('full moon',),
    'ALIEN': ('waning crescent',),  # a thin moon late at night leaves the stars bright
}
MOON_CARE = 0.10  # while she is outside at night, shared between a type's phases

# Each occult baby's own needs. They replace the numbers above for that baby
# only, so twins can want different things from the same mother.
OCCULTS = {
    'VAMPIRE': {
        'plasma': 0.12, 'night sky': 0.05, 'good meal': 0.03,
        'sunlight': -0.15, 'garlic': -0.20, 'heat': -0.20,
    },
    'WEREWOLF': {
        'meat': 0.10, 'light exercise': 0.08, 'strenuous exercise': 0.04,
        'wolfsbane': -0.25, 'hungry': -0.15, 'starving': -0.35,
    },
    'MERMAID': {
        'water': 0.12, 'seafood': 0.06, 'cold': -0.05,
        'heat': -0.25, 'dehydrated': -0.20,
    },
    'WITCH': {
        'magic': 0.12, 'creating': 0.05,
        'wild magic': -0.25, 'exhausted': -0.20,
    },
    'ALIEN': {
        'stars': 0.12, 'crystals': 0.08, 'night sky': 0.05,
        'sickness': -0.25, 'toxins': -0.20,
    },
    'FAIRY': {
        'nature': 0.12, 'joy': 0.06, 'sunlight': 0.05,
        'gloom': -0.10, 'filth': -0.20, 'toxins': -0.25,
    },
}
for _occult, _phases in MOONS.items():
    OCCULTS[_occult].update(dict.fromkeys(_phases, MOON_CARE / len(_phases)))
