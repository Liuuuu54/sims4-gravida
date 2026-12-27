"""What counts as prenatal care or harm. The only file that knows about packs.

Buffs are matched by the start of their name, so a missing pack simply never
matches and nothing here needs it.
"""

# How much each kind changes a baby's size when it lasts the whole pregnancy.
RATES = {
    'good meal': 0.08,
    'sleep': 0.06,
    'rest': 0.06,
    'light exercise': 0.05,
    'drinking': -0.20,
    'smoking': -0.20,
    'substances': -0.25,
    'caffeine': -0.05,
    'poor diet': -0.10,
    'hungry': -0.08,
    'starving': -0.25,
    'exhausted': -0.15,
    'strenuous exercise': -0.10,
    'extreme temperature': -0.15,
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
    'hungry': ('Buff_Motives_Hunger_Hungry',),
    'starving': ('Buff_Motives_Hunger_Starving',),
    'exhausted': ('Buff_Motives_Energy_Exhausted', 'Buff_NoSleep_24Hours'),
    'strenuous exercise': ('buff_Object_Fitness_VeryFatigued', 'buff_Object_Fitness-Sore'),
    'extreme temperature': ('buff_Temperature_Freezing', 'buff_Temperature_Overheating',
                            'buff_Temperature_Melting'),
    'toxins': ('buff_MoldSystem_Toxic_', 'buff_Object_ChemistryLab_ToxicFumes',
               'buff_FoodPoisoning_Active'),
}

# Responsible Pregnancy keeps its own count of these. When it is installed its
# trackers replace our buffs: (tracker id, kind, value where it starts to
# matter, value where it counts fully).
TRACKERS = (
    (10225413114014980059, 'drinking', 0, 10),
    (16503675143666789381, 'substances', 0, 15),
    (11656419752307762555, 'caffeine', 45, 98),
    (10966401506789345715, 'good meal', 0, -100),
    (10966401506789345715, 'poor diet', 20, 100),
    (17463426845803572693, 'light exercise', 0, -100),
    (17463426845803572693, 'strenuous exercise', 59, 100),
    (9707750069586842005, 'toxins', 30, 90),
)
