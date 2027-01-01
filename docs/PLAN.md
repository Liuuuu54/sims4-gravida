# Gravida Plan

[繁體中文](PLAN.zh-TW.md) | This English version is authoritative.

Last updated: 2026-12-27. Reference game version: 1.130

## 1. Goals

Turn pregnancy from a three-day wait into gameplay that varies:

1. **Multiples**: every fetus has its own father, gestational age, growth rate, origin and occult type.
2. **Occults**: carrying a different kind of child makes for a different pregnancy.
3. **Appearance**: the belly reflects the number and age of the babies, with custom animations and models later.

### Design principles

1. **No mood-only features.** Every feature must change an outcome, the visuals or the player's choices.
2. **Pregnancy forbids nothing, and neither does labor.** Moods and needs may still get in the way. Deaths are blocked only during labor. The base game blocks many of them as soon as the pregnancy shows.
3. **Quiet by default.** Notifications are limited to an extra conception, birth results and paternity results. Each can be disabled.
4. **Don't rebuild what others do well.** Birth, hospital and baby care belong to Pandasama.
5. **Keep the core small.** The core depends on no other mod. Animations and models ship as a separate optional package.
6. Who can become pregnant (age, species) follows the base game and is not loosened. The first release covers human Sims only.

## 2. Division of labor with other mods

| Area | Owner | What we do |
|---|---|---|
| Checkups, ultrasound, gender reveal | Pandasama Childbirth | Nothing |
| Labor, C-section, home birth, NICU, preterm emergencies | Pandasama Childbirth | Only supply correct baby data |
| Stillbirth scenes, lactation, holding babies, strollers | Pandasama Childbirth | Loss caused by harm is ours (off by default); clear our data when a pregnancy ends |
| Prenatal stretches, squats, labor exercises | Pregnancy In Motion | Only make sure we don't block its interactions |
| Pregnancy length, litter size and gender settings | MCCC | Respect its settings |
| Caffeine, chores and other prenatal rules | Responsible Pregnancy | Nothing. Tastes, symptoms and bad sleep are our own, with no special handling for it or RPO |
| Multiple fathers, repeat conception, per-fetus age | **Gravida** | Core |
| Belly size by number of babies | **Gravida** | Core |
| Occult pregnancy differences | **Gravida** | Headline feature |
| Removing pregnancy restrictions | **Gravida** | Replaces `sims4me_pregnantsimscandomore` |

### What we take from Lumpinou's RPO

RPO has 19 numbered modules. We take three concepts only and implement them ourselves, without using its code, text or assets:

| RPO concept | Our smaller version | Phase |
|---|---|---|
| Mod 4, paternity testing | One interaction that tests **each baby separately**; the result can be shared or hidden | 6 |
| Mod 14, cryptic pregnancy | Very rarely she only finds out in labor; part of finding out | 6 |
| Mod 14, disable pregnant walkstyle | One toggle | 6 |

Not taken: fertility rates and cycles, birth control, termination, miscarriage, proposals and reaction dialogue, the core library.

## 3. Core rules

All numbers are configurable defaults, to be settled after testing.

### Conception

- **Superfecundation**: another conception within 24 Sim hours of the first. Both count as the same gestational age.
- **Superfetation**: another conception after 24 hours, **only while the first pregnancy is in its first trimester**. The new fetus ages from its own conception.
- The partner can be the same Sim or a different one.
- The chance is this WooHoo's ordinary chance times a share: 30% for superfecundation, 5% for superfetation, halved after each success. Trying for a baby at the usual 80% gives 24% or 4%. WooHoo that could not cause a pregnancy stays at zero. One roll per couple every 8 hours.
- At most 6 babies in total. The household limit (8 in the base game) still applies.
- **Identical twins always share father, age, gender and occult type.** Fraternal siblings are rolled separately.
- Gestational age is **accumulated** at each fetus's own growth rate, so two babies conceived together can develop at different speeds.

### Birth

- All babies are **always born together**, on the oldest fetus's due date.
- A baby below 75% gestational age at birth is premature and gets a special trait. The trait has to change play, not just mood: for example slower early milestones that the child can catch up on. It must not repeat Pandasama's premature baby care.
- Three switches in the settings: **pregnancy loss** (off by default), **premature birth** and **overdue birth**. Turning off one of the first two also holds back Pandasama's own version: the mother never gets the trait that starts it, and nothing is saved.

### Belly size

Each fetus counts as its age (0 to 1) times its own size (0.9 to 1.12, normally 1). Only the three largest count:

    belly = min(1.45, largest + 0.15 * (second + third))

So a late second fetus adds less than a twin: 0.8 alone, 0.84 with one at 0.3, 0.92 with a twin at 0.8.

| At full term | Belly |
|---|---|
| Single | 1.0 (same as the base game) |
| Twins | 1.15 |
| Triplets or more | 1.3 |
| Triplets or more, all very large | 1.45 (highest possible) |

The shape stays round at 1.45, in game as well. Offline, it turns pointed at 1.6.

Tested in phase 1: the client renders values above 1.0, and only the game's script clamps them. 1.0 is already a large belly, so extra babies add little each.

The base game and medio's Gradual Pregnancy Bump both reset the belly when the pregnancy stage changes, so our value takes the place of theirs whenever a stage begins. Finding out about the pregnancy never changes the belly.

It shows late and then grows fast: at a third of the pregnancy only the lower abdomen has risen, by about a centimetre.

### Belly shape

The base game uses its ordinary fat belly for pregnancy. An optional package (`tools/morph/build_body.py`) replaces it with a rounder, wider shape built on the game's own unused pregnancy slider, so Sims who are not pregnant look the same as before. Checked in game on one adult human female in a top and skirt, at 0.5, 1.0 and 1.3.

- At 0.5, the value inferred for the first trimester, there is almost no belly yet.
- At 1.3 the first version had a ridge at the flank. It has been smoothed, and the ridge is gone in game at 1.3 and 1.45.
- Belly 1.0 also checked in game on an elder, a man, and the occult forms of a werewolf, vampire and alien, in several outfits. Teens show no belly; they cannot get pregnant in the base game.
- Mermaid tails show the belly too. Not checked in game: sizes above 1.0 on anyone but the first Sim.

### Prenatal care

What the mother does changes how the babies grow, and the body shows it. Nothing is forbidden and nothing nags; the player sees the result.

- Each fetus has a **size** separate from its gestational age. It drifts slowly, so one bad evening barely matters.
- Helps: good meals, enough sleep, light exercise, massage and rest.
- Each fetus reacts in its own way. Three things are fixed at conception, and identical twins share them:
  - **Natural size**, from the parents' build. Boys are slightly larger.
  - **Resilience**, how much harm costs it. Mostly random, adjusted by the father and occult type.
  - **Special needs**, from its occult type.
- Harms: drinking, smoking, going hungry, exhaustion, repeated heavy exercise, extreme temperatures.
- Size moves the belly slider up or down by a small amount. It also affects birth weight, the due date and the chance of a premature birth.
- Eating too much shows on the mother's hips, not on the baby.
- Every occult fetus has its own care and harm on top of, or instead of, the common ones. Twins of different types can want opposite things:

| Fetus | Care | Harm |
|---|---|---|
| Vampire | Plasma, night sky; ordinary meals help less | Sunlight, garlic, heat |
| Werewolf | Meat, full moon, exercise, even hard exercise | Wolfsbane, hunger (worse than for others) |
| Mermaid | Water, seafood | Heat, dehydration; cold hardly matters |
| Spellcaster | Magic places, a small charge, potions, spellbooks | Overcharge, curses, lost duels, exhaustion |
| Alien | Stargazing, space, night sky | Sickness, toxins |
| Fairy | Nature, gardening, sunlight | Smog, filth, toxins |

- The standard is our own. It reads the game's needs, buffs, food and surroundings, and no other mod.
- WooHoo late in the third trimester has a small chance of starting labor early. It respects the premature birth switch.
- Loss, early and late labor are described below.
- Built so far: once per Sim hour, what the mother is going through moves each baby's size between 0.90 and 1.12, and the belly with it. The amount follows the progress of the pregnancy, not hours, so longer pregnancies stay balanced. Checked in game: plasma, meat and seafood, drinking, sunlight, night, water, hunger and filth are recognised, and ten hours of sunlight shrank a vampire baby but not her human brother. The other occult rules have only been checked outside the game.
- Checked in game: birth traits on adults and newborns, losing one baby and then the last one, early labor with a stillborn sibling, overdue labor, moods, saving and loading, and holding back Pandasama. Labor and loss were brought on with test commands; a whole pregnancy has not been played by hand, and 1.0 ships without that. Each baby gets at most one trait, judged by how care changed it and not by its natural size: **robust** (needs drop slower, skills come faster), **frail** (tires, hungers and falls ill more easily until exercise makes up for it) or **premature** (slower skills until the teen years).
- The switches are in `gravida_settings.json`, written next to the mod on the first run. A window in the game was tried and taken out again.
- Not built yet: birth weight. Overeating needs its own rule only if the game's own weight gain turns out not to be enough.

### Loss, early labor and overdue birth

| | When | Cause | Result |
|---|---|---|---|
| Loss | After the first trimester, while that baby is younger than 55% | Long, serious harm. A warning mood comes first, and only harm after it can cause the loss | Only that baby is lost; a single pregnancy ends |
| Early labor | 70% to 95% | The worst baby is badly harmed, more likely the worse it is; from 85% also 5% per WooHoo | All are born together. A baby below 55% is stillborn, below 75% premature |
| Overdue | Up to about 110% | Every baby is well kept | Labor waits about 7 hours, up to 11 when a younger baby would still be premature |

With the loss switch off, babies below 55% are born premature instead.

### Moods

There is no panel, so the mother's moods tell how the babies are doing. Percentages and weeks are never shown.

- Fourteen for care and harm: ordinary and one pair for each of the six occults. They hint at the baby's type without naming it, and show only while something really counts, at most one good and one bad.
- Each names its real cause, such as (From Sunlight).
- One warning at a time: near a loss, near early labor, or overdue.
- Grief for two days after a loss or a stillbirth.
- Chest and hips: a passing mood of four hours, three times a pregnancy each, when they have visibly grown.
- The list of buffs, foods and occult rules is in `src/gravida/care_data.py`.

### Hips and chest

Belly, hips and chest each have their own slider and their own cause:

| Part | Follows | Does not follow |
|---|---|---|
| Belly | Age, number and size of the fetuses | The mother's weight |
| Hips | A small widening with gestational age (about 1 to 1.5 cm at term), plus the mother's diet | Number or size of fetuses |
| Chest | Gestational age, starting in the first trimester before the belly shows. Nursing and dairy add small capped amounts that wear off | Ordinary diet, WooHoo, number or size of fetuses |

- The base game's pregnancy table grows the chest together with the belly. The body package replaces that entry with a slider that does nothing.
- Both use sliders of their own, on top of the Sim's shape. After birth they fade in about five days, and babies don't inherit them. While she nurses, the chest stays a little fuller than at term; it fades once a day passes without a feeding. This covers the base game's feedings and Pandasama's.
- The game caches bodies by their sliders and forgets the belly, so the belly has to be sent again after every slider change. Otherwise an old belly can reappear.
- Dairy only works while an adult is pregnant or nursing: each dairy meal of the last day adds one step, up to three. Lactose-free food does not count.
- **Adults only.** Teens are left out of everything in this mod, whatever other mods allow.
- Werewolf beast form: her mesh has a chest, but the game puts a body shape over every female beast (map `bef5a7cf3ed74eae`) that widens the shoulders and flattens the chest. The body package has a slider that takes this back on the chest alone, and a second one that grows it like the human slider, up to about the same size (17.0 cm against 17.1). The human slider scales breast bones, which the beast mesh does not follow, so its effect is copied into a map. The size starts from what the player chose for this Sim, which the game stores but does not show, and pregnancy, dairy and nursing add to it. Turn it off with `wolf_form_chest` in the settings. Checked in game: the shape at several sizes, with a belly, idle movement, and switching back to human form. Also checked in clothes: usual, at term, largest, with a belly, and the small chest choice. The human chest slider must stay off in beast form, or clothes grow twice. Not checked: a whole pregnancy, and other animations.
- Each occult form keeps a body of its own, and the game drops slider changes when a Sim switches. The mod carries its sliders over to the new form.
- Built so far: growth with gestational age, dairy, nursing and the fade. Checked in game: one real glass of milk counts once, and nursing a newborn keeps the chest at 0.55. The hips do not follow diet yet.

### Occults: inheritance

- Covers aliens, vampires, mermaids, spellcasters, werewolves and fairies.
- Each fetus is rolled from its own two parents, independently. Base game odds by default, adjustable.
- Each fetus records its own origin.
- Aliens follow the other types and take after one parent, with no part aliens: an alien and a human have either, with even odds (always a part alien in the base game). Part aliens who already exist stay as they are and count as human parents. Abduction pregnancies still always give an alien. An alien and a mermaid also have either, with even odds (one in three is human in the base game).
- No baby has two full occult types.

### Occults: pregnancy differences

Rule: **the differences follow the fetus, not the mother.** A human carrying a werewolf fetus gets the werewolf traits. With one vampire and one human fetus, both sets of effects apply at once.

Every occult fills the same four slots, so none feels thinner than the others. This is a design; numbers and feasibility need checking one by one:

| Fetus | The mother needs | Doing well | Doing badly | Moon |
|---|---|---|---|---|
| Vampire | Plasma; ordinary food fills her less and less | Lively at night, energy drains slower | Sunlight hurts her, the fetus drains her energy | New moon, the darkest night: thirstier for plasma, and the fetus is lively |
| Werewolf | Meat, and ways to vent fury | Wolf instincts: confident, better at physical activity | Fury builds up into sudden outbursts | Full moon: hungrier and angrier |
| Mermaid | Water; hygiene drops faster | The fetus sings and lifts the mood of people nearby | The song turns into screaming and spoils their mood | Waxing gibbous, tide coming in: copes longer without water. Waning gibbous, tide going out: the song is more charming |
| Spellcaster | To release magic, which builds up otherwise | Small helpful spells: repairs or cleans things nearby | Stray magic: breaks things, throws sparks | Waxing crescent, when power gathers: helpful spells work more often, and magic builds up faster |
| Alien | Charged gems, Nitelite above all | Alien energy: her energy drains slower | Drains the gems around her, and tires her too | Waning crescent, faint moonlight before dawn and clear stars: the fetus is at its happiest and drains gems less |
| Fairy | Emotions: feeds on strong moods, hers and those nearby; too many bad ones overload it | Her luck rises | Her luck falls | Quarter moons: luck leans good at first quarter, bad at third quarter |

- Every type has moon phases of its own, with no overlap. Human babies have none, so not answering to the moon is a hint in itself. Fairies and mermaids get two nights at half the effect each. In the base game mermaids and spellcasters react to the full moon too, and aliens to nothing; changing that belongs to the separate mod. Built so far: being outside on such a night counts as care, and the baby moves more.
- **Ghosts are an extra layer, not a seventh type.** To the game a ghost is a state after death: babies do not inherit it and are born alive. When either parent is a ghost at conception, that baby carries a ghostly touch on top of whatever type it is, such as ghost and vampire. Built, with numbers, moods and lamps checked in the game; temporary ghosts and a whole night of play are not:
  - It depends on the parents at conception and is kept with that baby, even if they come back to life.
  - It only shows after dark. Doing well: a cool belly, some fun back, and frights that would pass by themselves are gone within the hour; those with a cause that is still there stay. Doing badly: a sudden chill, one lamp near her at home switches by itself each hour, and she tires faster.
  - No moon of its own: it follows the baby's type, and is liveliest between midnight and four, when it moves half as often again.
  - Its texts must never be mistaken for loss or stillbirth. The baby is alive and well.
  - Ghost parents are those the game calls ghosts, plus four ways to be one for a while: the River Styx, WooHoo with a ghost, the seance table and an event. Guidry, Temperance and two special deaths, which the game keeps off its own list, count too. PlantSims are left out: a timed change that is not inherited.
- Strength grows over the three trimesters: hints, then clear, then strongest. The four slots should weigh about the same for every occult.
- Several occult fetuses: every occult's effects show, but effects of the same kind do not stack; only the strongest counts.
- A mother of the same occult has a lighter need, since her body is used to it. A werewolf mother's own fury rises faster.
- Each effect must pass the no-mood-only rule. Needs are never forced: ignoring them has a cost.
- Without the pack behind a slot, something from the base game takes its place. Aliens without Crystal Creations use collected crystals and metals. Fairies and luck come in the same pack, so fairy babies only change fun instead when the player turns luck off in the game options.
- Built so far: all six types (`natures.py`, `needs.py`, `surroundings.py`), with numbers, moods and texts checked in the game, but not over a whole pregnancy. They act once per Sim hour, at 1/3, 2/3 and full strength over the three trimesters.
  - Vampire: without plasma for 12 hours she gets hungry faster. Doing well, she regains a little energy at night; doing badly or in sunlight, she tires faster. On her moon she is hungrier and regains more energy.
  - Werewolf: without meat for 12 hours she gets hungry faster. Temper builds up and bursts about once a day late in the pregnancy, for two angry hours and some lost fun. Exercise lets it out and sleep pauses it. Doing well, physical skills grow 25% faster; doing badly or under a full moon, temper builds faster.
  - Alien: with a charged cut gemstone or jewel on her (the only things the pack lets hold a charge) the baby slowly draws on it, and nitelite lasts twice as long; without one she is homesick and social drops faster. Doing well, she regains a little energy and has a clear head; doing badly, it draws twice as fast and tires her too. Under its moon it draws half and she regains more energy. Without Crystal Creations any collected crystal or metal will do.
  - Fairy: after 12 hours without a strong feeling in her or anyone within 8 meters she is bored and fun drops faster. Doing well, her luck slowly rises; doing badly, it falls. The first quarter moon leans toward good luck and the third quarter toward bad. Strong bad moods pile up, and about 10 hours among them late in the pregnancy spill over into two sad hours and lost luck; strong good moods undo it. Moods the pregnancy itself causes do not count, so they cannot feed themselves. When the player has turned luck off, fun stands in for it.
  - Mermaid: after 12 hours without water (pools, baths and wading count) hygiene drops faster. Doing well, the baby sings while she is awake: people within 8 meters regain fun and cheer up. Doing badly it shrieks, which costs them fun and her energy. The waxing gibbous moon lets her stay dry; under the waning one the baby sings without doing well, and more strongly. Children and older can hear it.
  - Spellcaster: magic builds up and, left alone late in the pregnancy, bursts after about 17 hours, breaking something near her and costing energy. Contact with magic lets it out, and so does working while focused or inspired, so human mothers have a way too. Doing well, the baby now and then spends some to repair or clean something near her; it helps more under its moon, when magic also builds faster. Only things at her own home that nobody is using, and never those with the unbreakable upgrade. There is no real fire.
  - A mermaid mother loses half as much hygiene. A spellcaster mother holds the magic in her own charge, without bursts, and it never pushes her into overcharge.
  - An alien mother is half as homesick, and a fairy mother's own emotional appetite drops instead of fun.
  - A vampire mother gets slightly thirstier instead and her vampire energy takes the place of energy, and a werewolf mother's own fury rises, without bursts of ours.
  - We never push a need below a quarter of its range (-50 for most), or luck to either end, so the mod alone cannot starve her. Recent meals and temper start over after loading.
- From the base game: Nitelite's alien energy, werewolf fury, mermaid hydration and songs, emotion-feeding fairies, and the luck value, which is rerolled on a schedule. The base game has fairy moon moods for every phase except the two quarters, so the fetus fills that gap.
- Human Sims can drink a plasma drink from the bar; plasma packs still have to be checked.

### Dormant bloodlines (v1.2)

The base game gives only werewolves a dormant bloodline ("Dormant Wolf"). Here every occult type has one: a child who does not inherit the type itself can carry it dormant, pass it on, and awaken it later.

Odds, the same for all six types. Each fetus is rolled on its own, and carries one dormant bloodline at most:

| Parents | Child |
|---|---|
| X and a human | 1/2 X, 1/2 dormant X (weights of the base game, such as those of dark ley line vampires, stay) |
| dormant X and a human | 1/4 X, 1/4 dormant X, 1/2 human |
| dormant X and dormant X | 1/2 X, 1/2 dormant X |
| dormant X and X | 3/4 X, 1/4 dormant X (werewolves as in the base game) |
| dormant X and another type Y | 1/4 X, 3/4 Y |
| dormant X and dormant Y | 1/8 X, 1/8 Y, 1/4 dormant X, 1/4 dormant Y, 1/4 human |

- Werewolves fade out like the others; in the base game their dormant bloodline never does.
- The base game lets two dormant wolves have a vampire, by a mistake in its data. Here they do not.
- Children who already exist are not changed.
- While dormant, a mother who carries a baby of that type has lighter needs, as a mother of the type would.

Awakening takes the right moon, the right place and the right act, from young adult on and never while pregnant. The player is asked first, and Sims who are not played never awaken by themselves:

| Type | Night | Place | Act |
|---|---|---|---|
| Vampire | new moon | Forgotten Hollow | drinks or eats plasma |
| Spellcaster | waxing crescent | the Magic Realm | touches magic: a mote, a potion, the old books |
| Fairy | first or third quarter | Everdew, in Innisgreen | soaks in the Moondew Spring |
| Mermaid | gibbous | Sulani | is in the sea; pools and baths do not count |
| Werewolf | full moon | Lake Lunvik, in Moonwood Mill | as in the base game |
| Alien | waning crescent | the alien world, or anywhere on Earth | nothing in the alien world; on Earth, stargazes with a charged nitelite (without Crystal Creations, any crystal or metal) |

### Movement and animations (v1.2)

Her belly moves and she reacts to it, with animations written for this mod from the first frame. They start and end in the game's relaxed stance; nothing else in them comes from the game. Gravida decides when they play, by the same rules as the moods.

The belly and the mother are two layers, each played on its own:

| Belly (at any time, whatever she is doing) | What happens |
|---|---|
| Poke | Seven spots; out quickly and back |
| Push and stay | Six spots; held for about a second, trembling a little |
| Hand and foot | Two small bumps close together, sliding along |
| Turning over | A broad swelling glides from one side to the other |
| Stretch | Hard out at the top of one side and, before that has gone, at the bottom of the other |
| Hiccups | A small even beat in one spot |
| Fight | Twins push back at each other; with three or more it breaks out everywhere |

| Mother (now and then, when she is free) | What happens |
|---|---|
| Startled | Both hands fly up, she looks down and smiles |
| One hand | Left or right; waits for an answer, then strokes it |
| Both arms | Bent over it with both arms around it, until it is quiet and she breathes out |
| Soothing | One hand holds the belly, the other draws slow circles, two deep breaths |
| Nudging | One hand holds from below, the other pushes sideways |
| Practice contraction | She stops, a hand to the small of her back, the belly rises hard, she breathes it away |
| Labor pain | Bent over, hands on her thighs, the belly hard, slowly up again |
| Someone else feels it | The game's own Feel Baby socials, unchanged; once the hand lies on her, a baby pushes back |

- **When they move** depends on the baby's temper and on what she is doing. From the start each baby leans towards one of the game's six infant temperaments: a wiggly one moves most, a calm one little; a vacuum cleaner or fireworks startle a sensitive one, while a cautious one goes still; a sunny one likes music and voices; a meal brings hiccups, and a wiggly one starts once she lies down. The lists are in `stir_data.py` and only look at names of interactions, so they cover every pack.
- They show from the middle of the pregnancy, softly first. About every 45 minutes on average, 25 near the end.
- **Prenatal care decides how much.** A small baby moves less often, down to half, and softly; a harmed one hardly at all. A big or well-fed one moves strongly. In between, its temper decides: calm and cautious ones are softer, intense and wiggly ones stronger. There are three strengths: a poke comes about 9, 14 or 19 mm out of the belly, a big stretch 13, 20 or 27. Before three quarters of the pregnancy it is one step less.
- The belly plays through the game's animation overlays (`overlay.py`, `overlays.py`) and is let go afterwards, so the bounce of her walk pauses only for those seconds. Tested in the game while she stands, walks, sits, eats and lies on a bed, and for a fairy: the belly moves and the rest of her goes on as before. Yoga is not tested, nor a fairy with her wings out. Masks reach only the first 165 bones, so the belly bones take the numbers of eight places on her legs.
- She reacts to about one movement in four or five.

- **Her face** ends in a faint smile. The expression is separate from the movement, so that her attitude (v1.3) can change it without new animations.
- **Sitting** versions of each, from the same choreography, with her hands on her thighs in between. **Asleep**, only the belly moves and she sleeps on. The game itself hides the belly during a nap on a bed, also without this mod, so there is nothing to see there.
- **Half lying** on a bed, relaxing, she has the same gestures, with her hands on her belly in between; not practice contractions and labor pains, which need the small of her back or her thighs. The three choices of the Belly menu work there without getting up. This uses the game's `bed_Relax` posture; tested in the game. She only lies on her side for a nap, when the game hides the belly, so there is nothing for that.
- **Walking**: late in the pregnancy the belly gives with every step (optional add-on). Later: a little in mid-pregnancy, more with several babies, and turning and stairs too.
- **Running**: "Pick Up the Pace" in the Belly menu, off at first and never chosen by herself. In every trimester she then runs as fast as anyone, indoors too; not during labor. With the add-on she holds her belly: one hand in the second trimester, both in the third, leaning back a little and with less up and down. From the second trimester on, running too far counts as a strain and brings on practice contractions, sooner late in the pregnancy. A werewolf's run on all fours counts the same, a vampire's half, and a fairy's flight not at all. Rest ends them, and only pushing on harms the babies.
- **One for each occult type of baby**, whoever carries it. When such a baby moves alone, it is about one movement in five; the belly shows it at any time, and she joins in when she is free. Like the moods they hint and never name. Only body and belly, no effects and nothing from packs:

| Baby | What happens |
|---|---|
| Vampire | The belly beats like a heart and takes her strength: dizzy, a hand to her forehead and one on her belly, she sways before she stands firm |
| Werewolf | A volley of kicks bends her over with a grunt |
| Mermaid | Ripples run over the belly and she sways with them |
| Spellcaster | A spark: her hand jumps back, then returns carefully |
| Fairy | A flutter that tickles until she squirms |
| Alien | She freezes, listening to something, and her hand slowly finds the belly |

**The belly itself.** Eight extra bones let single spots of the belly bulge, by where each baby lies. The spots around it give way too, so it stays round. A kick swells for a third of a second and sinks back slowly, and when a baby moves the shape changes in small steps. The belly grows out of the pelvis: a slider that needs no bones fills the lower abdomen from the pubic bone up, between the groins, before the rest grows. It is fullest around the navel and slopes gently above it. With two babies or more, one more slider pushes it straight ahead, like a blunt cone. Another one fills the belly up to the ribs late in the pregnancy, sooner with several babies. Shortly before the birth the head sinks into the pelvis: the belly hangs lower and the ribs are free again. In the game the upper half of a belly follows the spine and the lower half the hips, so it is squeezed flat when she bends; ours follows the hips as a whole, and so do the hands that hold it. The game's own motions are never replaced; they know nothing of a big belly, so ours is drawn a little smaller, 80% for one baby, 75% for twins and 70% for more, which more than halves how often arms sink into it with triplets. The bones and that fix need the optional movement add-on: the game's skeleton with those bones, and its clothes made to follow them. The add-on is built from the player's own game and never part of the repo. Without it she moves all the same, only the bulges are missing.

### How the babies lie, and her needs (v1.2)

Late in a pregnancy the game drains a lot: bladder 3 times as fast, hunger and energy 1.5 times (in the second trimester 2, 2 and 1.2). Instead it will depend on what a baby presses on, how big it is and how many there are, and is **never worse than the game's own**. No position is "right", and there are no difficult births.

**Care decides the size, size and temper decide the movements, and the position decides what gets pressed.**

| Baby | Movements | Position | Needs |
|---|---|---|---|
| Small | Few and soft | Easy to nudge | Less hunger |
| Big | Strong | Hard to nudge | More hunger |
| Harmed | Hardly any | Seldom changes | Nothing extra |
| Lively | Many and strong | Changes often | Pressure comes and goes quickly |
| Several | Together, fighting | Press on several places, hard to nudge | More of all three |

| Presses on | Effect | Symptom it makes worse (v1.3) |
|---|---|---|
| Bladder (low) | Bladder empties sooner, a kick makes it urgent | Frequent bathroom trips |
| Back (far back) | Energy goes sooner | Back pain |
| Stomach (high) | A meal fills her to about six tenths, so small meals more often | Heartburn |

First numbers for the third trimester:

| | One, no pressure | One, pressing | Twins | Three or more |
|---|---|---|---|---|
| Bladder | 1.4 | 3 | 2 to 3 | 2.5 to 3 |
| Energy | 1.1 | 1.5 | 1.3 to 1.5 | 1.4 to 1.5 |
| Hunger | 1.2 | 1.2 | 1.4 | 1.5 |

- **Nudging** always goes the comfortable way, but big babies and several of them may not give way. When it works they stay put for 3 to 8 hours, by temper, and may move back after that. Only the text of a mood tells what is pressed. The position is saved.
- One baby presses on something about four tenths of the time in mid-pregnancy and seven tenths just before the birth, mostly on the bladder; with triplets something nearly always does.
- **Other needs do not follow the position.** Fun: goes a little sooner under pressure, and soothing or feeling the babies gives some back. Social: a little from feeling them, more from talking to them (v1.3). Hygiene: about the normal rate late on.
- **Occult mothers**: it works on the needs they have and skips the others. Vampires use thirst and vampire energy, and a low baby costs a little of that energy instead; a werewolf's fury rises when she is uncomfortable for long; a mermaid's hygiene is her water, so only half as much is added and a soak fills it; a fairy pays with her emotional appetite, not with fun; spellcasters and aliens follow the ordinary rules.
- Where a baby's occult needs touch the same need, only the stronger one counts. The limit of a quarter stays.
- How: next to the game's factor on each need we put one of our own, worked out from the game's buff, and its files stay as they are (`position.py`, `drains.py`). Against a pressed stomach, what a meal gives counts 0.6. Tested in game on human, vampire, werewolf, alien, mermaid and fairy mothers: the rates match, nothing piles up over hours or after loading, positions are saved, and nothing is left once labor or the pregnancy is over. Vampires have neither bladder nor energy nor hunger, fairies neither bladder nor hunger, so their own needs stand in.

### Talking to the babies (v1.3)

In the base game every newborn starts at 45 friendship with each parent and household member, however the pregnancy went. Here it depends on who talked to the belly, and how.

The mother and other adults can do this from the second trimester on, when the babies can hear. The interactions sit in the base game's own Friendly, Funny, Mischief and Mean categories:

| Kind | Examples | Friendship at birth | Leans towards | Right away |
|---|---|---|---|---|
| Friendly | talk, sing | up | Sunny, Calm | the baby drifts closer; contractions ease |
| Funny | jokes, silly faces | up a little | Sunny, Wiggly | a kick or hiccups |
| Mischief | poke, startle | up or down, by personality | Wiggly, Intense | a hard kick or a roll |
| Mean | complain, scold | down | Sensitive, Cautious | the baby curls up and goes still; contractions come more easily |

Each kind has two animations of its own, all new. The babies answer through the belly layer, so any of them goes with any answer:

| Kind | Animation | The babies |
|---|---|---|
| Friendly | a high five through the skin; measuring the belly with a tape | kick towards the hand; nothing, only a hint such as "bigger than last time" or "maybe more than one", never a number |
| Funny | whack-a-mole; playing the belly like a drum | come out all over while she pats after them; kick along |
| Mischief | a cold drink held against the belly; the cocktail shaker | freeze for a moment, then kick hard; roll over, hiccup |
| Mean | squeezing the belly; pushing a foot back in | curl up and go still; contractions come more easily |

Only props of the base game. Whether it has a tape measure is not looked up yet.

**The belly as a table.** A switch, off at first. When she sits down without a table, plates, bowls and drinks rest on her belly, steadied by one hand. It takes a big belly: late in the pregnancy, sooner with several babies.

- A kick makes the plate jump, and now and then it spills, which costs hygiene; eating like this is more fun. A belly with several babies is steadier, but is also kicked more. A cold drink makes them kick harder.
- How: while she eats sitting down, the game hangs the plate from her right hand and aims the left one at it. So only the right hand has to go elsewhere. Not tried in the game yet.

Two more kinds get a menu of their own:

- **Performing**: sing, play an instrument, read a story. Raises friendship and leans towards Calm and Sunny, more so with a higher skill.
- **Occult**: each type reaches the baby in its own way. Only adults of that type can do it. A baby of the same type answers clearly, any other baby hardly at all, so it also helps to guess the type or rule it out.

| Type | Interaction | A baby of the same type |
|---|---|---|
| Alien | telepathy, at the cost of a little brain power | sends back a vague feeling or image |
| Vampire | listens to the heartbeat | has a strangely slow one, and drifts closer to a whisper |
| Werewolf | a low howl | grows restless too |
| Mermaid | a siren's song | goes quiet |
| Spellcaster | a small spell | makes motes of magic light up |
| Fairy | shares an emotion | feels the same joy or sadness |

- Each baby remembers each person separately. Friendship at birth stays between about 15 and 80, so nothing is beyond repair.
- Only the first few times a day count for each person.
- With multiples, everyone hears it and each reacts in their own way: a joke that a Sunny baby loves can scare a Sensitive one.
- Mean talk never harms a baby. It affects friendship, personality and contractions, not loss.
- It works with the uncertain father: whoever kept the mother company is closer to the baby, related or not.

**Personality.** The pregnancy decides which of the base game's six infant traits a baby gets: Calm, Cautious, Intense, Sensitive, Sunny or Wiggly.

- Each baby starts with a random leaning. Talk shifts the odds and never guarantees a result. Identical twins share the starting leaning, but may still end up different.
- The leaning already shows before birth, in how the baby moves and reacts. No numbers are shown.
- The trait is given when the newborn becomes an infant, in place of the random one. A trait chosen by the player is kept.
- It can be turned off, separately from the friendship.

### What the babies like to eat (v1.3)

Food comes in eight kinds: sweet, spicy, sour, meat, seafood, fresh, rich and plain. A dish can be of several. From the start each baby likes one kind and dislikes another; identical twins agree.

| When she | Effect |
|---|---|
| Eats what it likes | More filling, and the baby moves happily |
| Eats what it dislikes | Only half as filling; she feels sick and may throw up |
| Goes without what it likes for long | A craving; other food fills her less |

- Tastes of multiples may clash. What an occult baby needs to eat comes first.
- The game has no food preferences, so dishes are sorted by the names of their recipes, the way we tell what she is doing. Of about 1,230 foods in all packs some 84% are recognised so far; more words are needed, and the rest count as ordinary food.
- Only moods hint at it. The tastes are never listed.

### Pregnancy symptoms (v1.3)

Each pregnancy draws two or three. They can be turned off in the settings, and good care eases them. **Each must really affect needs, skills or movement**; a mood only tells the player what is going on and where it comes from.

| Symptom | When | Effect | Relief |
|---|---|---|---|
| Brain fog | Middle, late | The skill she is best at drops for a while and often fails her | A good sleep |
| Sick from smells | Early | Near one kind of food she throws up, which costs hunger and hygiene, also when others cook it | Walking away, fresh air |
| Butterfingers | Late | She breaks dishes and trips | Rest |
| Frequent bathroom trips | Early, late | Her bladder empties sooner, and a push from the baby makes it urgent | A calm baby, for instance after soothing |
| Swollen feet | Late | After standing for long she walks slowly | Sitting, a bath |
| Constipation | Middle, late | The toilet takes long and only half relieves her; meat, rich food and sitting all day make it worse | Fresh food, water, a walk |
| Back pain | Late | Bending, lifting or standing for long hurts, and chores take longer | A massage, lying down |
| Heartburn | Late | Lying down within two hours of a meal, sleep gives back only half the energy and she may wake; spicy, sour and rich food make it worse | Sitting up for a while, milk |

- Constipation and frequent trips are never drawn together. An occult without the need in question does not draw the symptom. Symptoms alone never starve her or cause an accident.
- They pull against the tastes: a baby that loves spicy food and a mother with heartburn, or one that hates fresh food while she is constipated.
- Brain fog is possible: a buff can lower the effective skill level, and the chance of success of an interaction tells which skill it uses (read in the code, not tried in the game). The others are still to be checked, above all making toilets and sleep give back only half.
- Candidate for later: breathlessness.
- **Leaking milk** (last of all): late, and not for everyone. More often after dairy, in a hot bath or when a baby cries nearby; costs a little hygiene and is a bit embarrassing in public, until she changes or washes. Only the text of a mood, her clothes look the same. First check whether a pack or Pandasama has something like it.

**Remedies.** They use the Herbalism skill of Outdoor Retreat and are brewed on any stove, no camping needed. Apart from the nourishing soup they only hold symptoms down, and none moves a baby. A higher skill makes them last longer with fewer side effects, and a spoiled one does nothing. Without the pack the other ways to relief still work. To test: whether they can join the game's own menu for brewing.

| Remedy | What it does |
|---|---|
| Settling tea | For a while, smells do not make her sick |
| Easy drink | Ends constipation; her bladder empties sooner afterwards |
| Stomach soup | She can lie down without heartburn |
| Back balm | Eases back pain and swollen feet |
| Sleep tea | Halves a restless night; sleepier the next morning |
| Nourishing soup | Makes up for harm, as often as she likes, but the medicine builds up |

**Nourishing soup and the medicine baby.** The player may keep harming the babies and hold out on soup, at a price.

- Every bowl works, but only makes up for harm: at best the baby is back to normal, never "Robust".
- Every bowl adds medicine to each baby. It never fades and is saved. One or two are harmless; close to the limit she gets the mood "Reeks of Medicine". A higher skill makes up for more and adds less.
- Past the limit the baby is born with the trait **Raised on Medicine**: falls ill 3 times as often (Frail: twice) and for longer, and exercise does not cure it; needs drop at the normal speed; skills such as mixology, herbalism and brewing come 25% faster. It replaces Frail or Robust and can come with Premature.
- First look through the packs for the skills that fit, and check whether an illness can be made longer.

**Different with an occult baby.** Also for a human mother, as a hint at the type:

| Baby | Change |
|---|---|
| Vampire | Garlic makes her sick |
| Werewolf | Her nose is so keen that smells reach her from far away |
| Mermaid | Only water helps against swollen feet |
| Spellcaster | What she drops flies off by itself |
| Fairy | Brain fog keeps moving to another skill |
| Alien | Brain fog takes her best skill but sharpens her logic |

### Restless nights (v1.3)

Some nights a baby is so lively that sleep gives back less energy: about a quarter less in the middle of the pregnancy, half near the end, and now and then she wakes once. The belly can be seen moving all night. This comes from the baby and does not count as one of her symptoms.

| Baby | Which nights |
|---|---|
| Human | At random, about one in eight in the middle and one in four near the end |
| Vampire, spellcaster, werewolf, alien | Its own moon: new moon, waxing crescent, full moon, waning crescent |
| Fairy, mermaid | The quarters, the gibbous moons: twice a cycle, half as strong |

- The pattern is the clue; without one it is human. If the player turns the moon off or fixes it, all nights are random.
- On their own moon vampires and aliens already give energy back, and the two would cancel out. So she cannot sleep that night but is not tired either, and gets sleepy the next day.
- Relief: soothing before bed, or for occult babies some time outdoors under their own moon. Wiggly babies are worse, calm ones milder.
- Each of several babies follows its own moon, and only the strongest counts in one night. With heartburn, too, only the worse one counts.

### Symptoms of occult mothers (v1.4)

An exception: these follow the mother, because her own powers fail her. Each type has a fixed one and draws one or two of the common ones, so never more than a human. Good care eases them, they never kill her, and they share the symptom setting.

| Mother | Symptom | Effect |
|---|---|---|
| Vampire | Day and night reversed | Wakes by day and cannot go back to sleep, drowsy at night, vampire energy returns slowly; it never sends her into the sun |
| Werewolf | Stuck between forms | Changing fails, or she cannot change back for a while; worse at full moon |
| Mermaid | Unsteady on land | Slow and unable to run in the middle, trips easily late, worse the longer she is away from water; a fall costs fun and never harms the baby. Water helps for hours, and in it she is fine. She never draws swollen feet or butterfingers |
| Spellcaster | Spells out of tune | The spell she knows best fails most, or turns into another |
| Fairy | Tired wings | Cannot fly for long late in the pregnancy, and is worn out afterwards |
| Alien | Slipping disguise | It drops when she is upset or tired, which can also give a hidden pregnancy away |

None is checked in the game yet; the werewolf is the hardest and will be replaced if it cannot be done.

### Children of Servos (v1.4)

Servos are not a full occult type, but their children inherit the trait **Android**, which can come with a birth trait.

- **Strength**: hardly ever falls ill.
- **Flaw**: shuts down on the spot when out of energy, and sleep recharges more slowly. Herbs and medicine do nothing, the opposite of Raised on Medicine.
- **To check first**: Servos normally cannot get pregnant, and whether a science baby works is not confirmed. If not, the mod opens science babies to them, but not ordinary pregnancies.

### Finding out, hiding and the father (v1.3 to v1.5)

The core is who knows what. For each Sim we keep whether they know she is pregnant, who they think the father is, and whether they know there is more than one. All four parts below read this record.

**Finding out (v1.3)**
- Until she knows, neither the game's pregnancy notice nor any of our baby moods appear. She only gets vague signs, such as nausea or tight clothes.
- Three things set the moment: belly size, whether she has been pregnant before, and her Create a Sim personality traits. Experience, a large belly, and perceptive or family-minded traits make it earlier; oblivious, slovenly or workaholic ones later. A pregnancy test skips the wait.
- Very rarely she only finds out in labor. This replaces the planned cryptic pregnancy.
- How she feels depends on traits and on her situation: her relationship, whether she knows the father, how many children are at home. She can be happy, afraid, sad, angry or torn.
- Personality traits from every pack go into one table, each marked with perceptiveness and attitude to children. Unlisted ones, including those from other mods, are neutral. The feeling changes what follows, for example a frightened Sim leans toward hiding it, so it is not only a mood.
- Others may notice first: doctors, perceptive Sims, Sims who have been pregnant, and vampires and werewolves by smell. They begin with a suspicion and can ask her in private, sometimes before she knows herself.

**Hiding it (v1.4)**
- Only possible once she knows. Three ways, each with a cost:

| Way | Needs | Effect | Cost |
|---|---|---|---|
| Abs | High muscle | Belly looks somewhat smaller, always on | Lasts to the second trimester, less with multiples |
| Knitted belly band | Made with the knitting skill | Clearly smaller, into the early third trimester | Worn too long: discomfort, more practice contractions, slight harm |
| Concealing ring | Made with the gemology skill | Nothing shows | Needs charging, and gives her away when it runs out |

- While hidden, Sims who do not know cannot tell and have no socials about the pregnancy. This only covers what others say to her and never limits what she can do.
- Exposure: taking off the band, an empty ring, swimwear or nudity, being seen with morning sickness or contractions, or going into labor. Everyone who can see her then knows, and hiding again does not make them forget.
- She can tell someone in private and ask them to keep it secret. Whether they do depends on personality and friendship.

**Her attitude (v1.3)**
- Finding out sets it: looking forward to it, calm, torn or unwilling. It moves with time, through talk, support and the babies' own movements. Nobody is stuck with it.
- It tilts the moods about the babies (happy, focused, tense, uncomfortable or sad) and picks the face at the end of each animation.
- Each baby has its own standing with her, so twins can differ. At birth it sets the friendship and, if the game allows a newborn as the target, one of the game's own sentiments of the mother toward that child: close after much kindness, guilty after a change of heart, bitter after meanness, none after little contact. Otherwise it waits until the child is old enough. She can have sentiments about the father during the pregnancy already.

**The father (v1.3)**
- With one possible partner around conception she knows who it is. With more she is unsure, and no name is shown.
- A hospital test covers each baby separately, and only she learns the result. Babies in one pregnancy can turn out to have different fathers.
- To each partner she can confess, say she is not sure, or name someone falsely. Belief depends on personality, friendship and whether the timing fits.
- Lies come apart when the baby's occult type does not fit, when a partner asks for a test, or when someone who knows talks.
- Royalty & Legacy already has secret children: at birth the other parent can be lied about, with secrets and scandals after. With that pack we connect to it, otherwise our own record is used. It seems to handle a single partner only, so babies with different fathers are handled one by one by us. To be tried first.

**Hospital and pack connections (v1.5)**
- Checkups during pregnancy are a rabbit hole, without the hospital lot or Get to Work. She learns the number of babies, how well they are doing, whether they differ in age or father, and a hint of their occult type. Never weeks or percentages. Ultrasound scenes stay with Pandasama.
- Learning of superfetation or several fathers brings its own mood by trait: delighted, proud, ashamed, panicked and so on.
- After birth we connect to whatever is installed: fame and reputation, milestones, sentiments (long-term memories Sims have of each other, part of the base game), secrets and scandals. Reputation and scandal react only once someone knows the truth.
- Each connection has its own switch and is skipped without its pack.

**Check first**: whether the game's own discovery notice can be delayed (there is a `commodity_PregnancyDiscovery`); which of the game's socials notice a pregnancy; whether NPCs bypass our record; where to save it so a save still opens without the mod; and whether the belly can shrink in looks only. The band and ring start as inventory items; a visible look waits for v2.0.

### Ghost pregnancies and rebirth (v1.6)

**Death and pregnancy**
- Pregnancy no longer protects from death, up to labor. During labor she still cannot die, so that a birth never stops halfway.
- When a pregnant Sim dies, the babies stay with her ghost. It does not count as a loss.
- Ghosts can get pregnant too. Their babies grow but stop at full term. A ghost **cannot give birth** and has to pass them on to a living pregnant Sim.

**The honest way: pleading with the Grim Reaper**
1. The ghost finds a living pregnant Sim, explains, and gets her consent.
2. The ghost calls the Grim Reaper at their own tombstone or urn, without anyone having to die, with a cooldown. Pleading uses the game's own plea; friendship and mood set the odds. Success gives one **drink of rebirth**.
3. The pregnant Sim drinks it, one baby moves to her, and she carries one more. One drink moves one baby.
- The baby is born with the trait "Reaper's Grace": already on good terms with him, and more likely to succeed when pleading for others.

**The crooked way: slipping past the Grim Reaper**

| Way | Where | The ghost needs | Pack |
|---|---|---|---|
| Possessed drink | Any drink from a bar; pregnant Sims nearby are drawn to it | Mischief 10 | Base game |
| Through the bog | The Baleful Bog, where the game's own rebirth happens, with the pregnant Sim present | Thanatology 5 (max) | Life & Death |
| Through a séance | A séance table or circle, with the pregnant Sim taking part | Medium 5 (max) | Paranormal |

- At the bog and the séance the ghost can ask first, and she can refuse. With mischief 10 as well, it can be done behind her back. The drink is always behind her back.
- It stays crooked even with her consent, since the Grim Reaper was never asked.

All three end the same way:
1. The ghost is reborn as **one of the babies she already carries**. Genetics and parents stay the same, with some of the ghost's personality and skills. The ghost is gone.
2. If the ghost is pregnant, one of her babies comes along, and the pregnant Sim carries one more.
- The reborn ghost gets the trait "Underworld Stowaway": learns mischief faster, but the Grim Reaper scowls at them and pleading for them is harder.
- The baby who came along is innocent and gets the trait "Innocent Passenger" instead: the Grim Reaper does not blame them and feels he owes them, so the first plea for them always succeeds, once.
- When it was done behind her back, the extra baby comes to light at a checkup or at birth, and her partner may take it for an affair, which leads into the rules about the father. If she agreed, she knows and can explain it.

**Shared rules**
- Uses the superfetation ledger: one more baby with its own age, all born together. It is a transfer and not a conception, so it works any time before labor. A baby older than the pregnant Sim's own is set back to their age, so it cannot bring on an early birth.
- The biological parents are the ghost and the original father. The pregnant Sim is a surrogate, and the baby is born into her household. The ledger only stores the father today, so the mother has to be added.
- Not possible with a full household. Adults only.
- The crooked way cannot be undone, so the player confirms first, and it is not offered when the ghost is the only one left at home. If that baby is never born, the ghost returns.
- Temporary ghosts, such as an out of body experience at the bog, cannot do it.
- NPC ghosts do not start it. In the first version only the player can.
- Works without Life & Death, since ghosts, the Grim Reaper and pleading are in the base game. With it, ghost mastery and rebirth are connected.
- With other mods that let ghosts have children, make sure nothing is handled twice.

**Check first**: whether dying clears a pregnancy; whether a ghost can go through the game's own pregnancy; how to stop a ghost's labor at full term; whether the game's own way of summoning the Grim Reaper can be used, and he stays to listen; whether the game's possession works on drinks; whether the bog and séances can take our interactions; and whether a ghost can disappear and return safely.

### Pregnancy panel

- Opened by the player, never by itself. Lists each fetus: age, size, condition and needs.
- Father and occult type stay unknown until a checkup or test reveals them.
- Postponed. Never speaks of weeks: a pregnancy here lasts about three days.
- Starts as one of the game's own dialogs. A custom interface breaks easily with game updates.

## 4. Technical design

### Confirmed (read-only inspection of 1.130 bytecode)

- `PregnancyTracker` stores a single `_parent_ids` pair, one `_seed` and one `_origin`.
- `start_pregnancy` checks `is_pregnant` first.
- `create_offspring_data` decides litter size, gender, identical twins and traits, and calls `get_parents` along the way.
- `create_sim_info` runs once per baby. It calls `get_parents` again, then handles genetics and family relations.
- The belly is driven by the float `sim_info.pregnancy_progress`, sent to the client.
- MCCC and WickedWhims scripts both use this class. Childbirth reads `_offspring_data`.

### Body shapes (tested in game)

- The pregnancy table (`Client_CASModifierPregnancy`) accepts other sliders, including new ones. It also enlarges the chest.
- A slider's shape and normal maps must share the same bounds. Otherwise the game silently drops every body morph on the Sim.
- Scripts can add sliders through `sim_info.facial_attributes`, with immediate effect. This allows separate shapes for multiples, trimesters and occults. Amounts above 1.0 have no further effect there, unlike `pregnancy_progress`.
- `facial_attributes` is part of the Sim's saved appearance, so anything we add must be removed again.

### Approach

- **Fetus ledger**: id, father, conception time, accumulated age, growth rate, occult type, origin, seed and identical group for each fetus. Occult type is decided at conception and reused at birth.
- **Occult behavior lives in a data table.** The core only reads the table, so adding or tuning an occult needs no core change.
- **Wrap original functions, never replace them**, so other mods' changes keep working:
  - `SuperInteraction._post_perform`: when a WooHoo ends, roll for an extra fetus
  - WickedWhims' own pregnancy roll: use its result for pregnant Sims, which it otherwise drops
  - `create_offspring_data`: run the original, then append the extra fetuses
  - `create_sim_info`: swap in the fetus's own father and origin for that call, and always restore them
  - `clear_pregnancy`: clear the ledger
- **Saving**: the ledger travels inside the game's own save, as extra numbers after the two parent ids. The game only reads the first two.
- **Extra babies**: for each one the game is briefly shown that fetus's father and seed, so genetics, traits, family tree and relationships come from the game's own code.
- **What is fixed when**: occult type and other inherited traits at conception, sex at the end of the first trimester (diet can change it until then). MC Command Center picks a new seed after every conception, so the ledger follows it early on and puts the old seed back later.
- **Removing restrictions**: after the game loads, turn human pregnancy conditions into ones that always pass. Pet conditions, other mods' own interactions, deaths, and content chosen by pregnancy, such as doctor visits, are left alone.

Phase 1 scanned all 35,983 interactions, expansion packs included, with `sims4me_pregnantsimscandomore` installed. 517 were flagged, including false positives such as gender options and other mods' own interactions. The real leftovers:

- Try for Baby everywhere (about 130). Superfetation needs these unlocked first.
- Tattooing (33), hot tub intimacy (18), vampire drinking and turning (16), science baby (9)
- Fitness mentoring, spinning classes, soccer, football and lap swimming, mostly in the third trimester
- Cowplant essence, practice fighting, serums, cloning, and pregnancy tests once showing

Not to be touched: logic that uses pregnancy for something other than blocking, such as doctor patients, and pet pregnancies.

### Expansion packs

No pack is required. The core refers to base game tuning only.

- Restrictions are found by scanning whatever is loaded, so owned packs are covered and missing ones are skipped. No list to maintain.
- Prenatal care needs to know what counts as drinking or heavy exercise. It uses base game needs, buffs and tags where possible. Anything specific to one pack goes into a single small data file, where unknown names are ignored.
- The phase 1 scan covered every pack except Journey to Batuu, which was not installed. It reads the conditions on interactions only, not limits built into careers, events or object code.

### Still unknown

1. ~~What happens when belly progress goes above 1.0.~~ Answered in phase 1: it renders larger.
2. ~~Whether the base game, MCCC and WickedWhims call `start_pregnancy` for a Sim who is already pregnant.~~ None of them do, so we listen for WooHoo itself. The ordinary chance comes from MCCC's settings when it is installed. Trying for a baby stays available through the first trimester.
3. Whether Pandasama's birth flow accepts four or more babies. Its published home birth animations cover twins and triplets.
4. Whether genetic data survives if a father dies, moves away or is culled before the birth.
5. Whether unblocked interactions misbehave when they lack suitable animations.
6. ~~Whether occult type can be fixed at conception and enforced at birth.~~ Yes, checked in game.
7. How to advance the base game's pregnancy stages when a fetus grows faster than normal.
8. How to tell an infant trait the player chose from one the game picked at random.

## 5. Phases and acceptance criteria

Each phase must pass before the next one starts. Always test in a separate save.

### Phase 1: Probe
- A command that sets the belly to 1.0, 1.3 and 1.6, plus a scanner that **only lists restrictions and changes nothing**.
- Done when: the real belly limit is known and we have a restriction list that includes expansion packs.

### Phase 2: Core
- Ledger, superfecundation, superfetation, per-fetus father and occult type, saving, belly formula.
- Fetuses are added by command. Other mods are not handled yet.
- Done when:
  - Twins with two fathers have correct genetics and family trees
  - A human mother with vampire and werewolf fathers gets each occult type rolled separately
  - The ledger is unchanged after saving, quitting and reloading
  - With the mod removed, the save still loads and the Sim can give birth
- In game so far: a man and a vampire as fathers, three babies, born both directly and at a bassinet with Pandasama, MCCC and WickedWhims installed. Parents, relationships, sex and occult type all matched the ledger, which also survived saving and quitting. A full household refuses extra babies.
- Also in game: four babies by three fathers, one of them conceived later, unchanged after quitting and born together at a bassinet. WooHoo adds a baby through the base game's bed and through WickedWhims' roll (called directly, without its scene). With the mod removed, the same save loads and the first baby is born.
- Still to check: a baby who inherits being a werewolf. The werewolf father's twins came out human.

### Phase 3: Remove restrictions
- Built from the phase 1 list, with an exclusion list. Started early: in game, the shared pregnancy tests pass at every stage, labor included, and deaths are blocked only in labor. Individual interactions have not been played through yet.
- 44 base game career interactions are left alone. They are blocked by a stress buff that lasts up to one Sim hour and goes to partners who see the labor, not to the Sim giving birth.
- Done when: with the old restriction mod removed, everything on the list works and there are no new lastException files.

### Phase 4: Compatibility and settings
- Add MCCC, WickedWhims, Pandasama and Pregnancy In Motion one at a time.
- Settings file with the pregnancy loss and premature birth switches. Texts in English with a Traditional Chinese translation. An in-game menu can come later.
- Done when: every combination goes from conception to birth with the right number of babies and the right fathers. v1.0 also includes chest growth from dairy and nursing, and a chest for the wolf form. Then release **v1.0**. Checked in separate stages rather than one whole pregnancy per combination.

### Phase 5: Prenatal care and occult pregnancies (v1.1, done)
- Prenatal care first, since occult fetuses build on it. Done when two pregnancies played differently end with visibly different bellies and birth results.
- Then fetal movement and practice contractions, which the occult differences build on. Both show as moods with a "(From ...)" line, never mention weeks, and forbid nothing:
  - **Fetal movement**: from the second trimester, clearer later on. Strong when the baby does well, rarer when it does badly, livelier with several babies. More common at night, and it follows each occult type's moon phase. No morph: every slider change rebuilds the whole body, too slow for a kick.
  - **Practice contractions**: from the second trimester, mild and rare; stronger and more common in the third. Tiredness and hard activity bring them on, rest and baths ease them, and pushing on makes them more frequent and harms the babies a little. They stop with rest while signs of early labor do not, and the texts must make that clear. A belly that visibly tightens or moves is being tried separately and is not part of 1.1.
  - Built so far: the rules, moods and animations (`sensations.py`, `gestures.py`), checked in game: the animations for all five feelings while standing, rubbing her belly while sitting, contractions that grow and stop with rest, not disturbing her while busy, and the moon making a baby move more (tested with a human baby, before humans lost their moon). Not yet checked: the other seated animations, the moons of the other types, and how often it all happens over a whole pregnancy. A pregnancy with one baby feels it move about 5 times and has 1 or 2 practice contractions. Nothing disturbs her sleep, and while she is busy there is only the mood. The morph is still to do.
  - Animations come from the game. All 18 candidates were played in game, standing. Twelve of them were seen with a full term belly, and the hands stay outside it. Chosen:
    - Movement: rubbing the belly with one hand (base game `a2o_microwave_run_rubTummy_x`, Cool Kitchen Stuff `a_react_iceCeam_rubTummy_x`, spelled like that in the game).
    - Animations by occult type wait until we make our own with animation tools (v2.0). Looking over the belly from Get to Work (`a_alien_pregnancy_inspectStomach_x`) glows green, but it belongs to the game's own alien abduction pregnancies, so we leave it alone.
    - Others touch the belly through the game's own social. No new interactions.
    - Mild contractions: rubbing the back (`a_idle_pregnancy_rubBack_x`) and bending back (`a_react_uncomfortable_backBend_x`).
    - Stronger ones: both hands on the belly, breathing hard or moaning (`a2o_baby_idle_labor_breatheHeavy_offLot_loop_x`, `moan`, `groan`), and doubling over with both hands on her thighs at the strongest (our own `pang`; the game's `a_react_uncomfortable_high_slumpGrabBelly_seated_x` while she sits).
    - Relief: deep breaths (base game `a_react_confident_high_deepBreath_x`; Outdoor Retreat `a_react_deepBreaths_x`).
    - Not used: the pregnant portrait poses (they last a moment), the hungry belly rub (growling sound, and she points at her mouth), and the pregnant idle (morning sickness in the first trimester).
    - Not seen: larger bellies with multiples, the seated versions, and the faces up close.
  - How: copy one of the game's animation state machines (ASM) and swap the clip names in it. That plays any clip.
- Vampires and werewolves first, then aliens and fairies, then mermaids and spellcasters. Move on once a pair is fun.
- Done when: a player can guess the baby's occult type from the pregnancy alone, without notifications.

### Phase 6: Movement and animations (v1.2)
- The nine animations, their sitting versions, the belly moving in her sleep, one animation for each occult type, dormant bloodlines, and how the babies lie and what that costs her.
- Movement started as a separate mod, FetalMotion. It moves into Gravida: what the babies do, the belly sliders and the interactions. Its own contractions, percentages and pop-up messages do not; Gravida already has contractions, and moods are the only messages.
- Done when: every animation looks right in game on small and large bellies, with and without the add-on, and arms never shake or sink in.

### Phase 7: Finding out, hiding, connections and ghosts (v1.3 to v1.6)
- **v1.3**: talking to the babies and the infant trait, what the babies like to eat, eight pregnancy symptoms, leaking milk, herbal remedies and Raised on Medicine, restless nights, her attitude and sentiments, the record of who knows what, finding out, an uncertain father, per-baby paternity test, confessing and lying, walkstyle toggle.
- **v1.4**: symptoms of occult mothers, Android children, hiding, exposure, telling in private and keeping secrets.
- **v1.5**: hospital checkups, moods for unusual pregnancies, pack connections after birth. The panel only if still needed.
- **v1.6**: ghost pregnancies, pleading and the drink of rebirth, three ways to slip past him, three birth traits.
- Done when: mothers with different personalities find out at different times and react differently, Sims who were not told really do not know, and lies sometimes work and sometimes fall apart.

### Phase 8: Models (v2.0)
- An optional package, built separately from the core.
- Candidates, in order:
  1. Separate belly shapes for multiples, on top of the base shape
  2. Occult visuals, such as a glowing belly for a spellcaster fetus
- Done, ahead of this phase: an optional file with a denser chest mesh for the beast form of female werewolves (`tools/morph/wolf_mesh.py`), 3,204 to 4,042 triangles. Made by a script, without Blender. It only helps bare skin seen up close, since clothes and distant models have meshes of their own. Checked in game.
- No remakes of birth or stretching animations.

### A separate mod: aliens, mermaids and vampires (after v1.2)
- In its own repo, not part of Gravida, since it has nothing to do with pregnancy. The two can work together when both are installed, for example extra perk points for a well kept baby.
- The moon table becomes the same as in Gravida: vampires new moon, spellcasters waxing crescent, fairies the quarters, mermaids both gibbous moons, werewolves full moon, aliens waning crescent. It affects every Sim, so it stays out of Gravida.
- Aliens are built around the brain power loop of The Sims 3: powers use it and sleep does not restore it. Meditation restores it slowly, eating crystals and metals faster, more for rarer ones. At zero the disguise breaks on the spot and frightens onlookers. Under a waning crescent powers cost less.
- Alien powers in order: draining or giving energy, brief mind control, repairing objects; then choosing which memory to erase; impersonation last.
- Impersonation has three layers, and the first two can stand alone: (1) take on a chosen Sim's looks, which keeps using brain power; (2) send the real one to the home world for days, to return with a hazy memory; (3) while disguised, others treat the alien as that Sim. Relationships are never moved: changes are kept apart and settled when the real one returns. Each Sim sees through it separately.
- A mermaid can choose to become a siren. Powers use hydration and are stronger in water than on land. More and rarer fish on the waxing gibbous, stronger charm on the waning one. Adults only. Three powers without overlap:
  - **Charmer's Lullaby** (romance): the target not only turns flirty but walks up to the mermaid and accepts her romance more easily.
  - **Mermaid's Kiss** (friendship): friends can WooHoo and stay friends. The other Sim can refuse; it is not mind control.
  - **Siren's Call** (danger): lures a Sim into the water and leaves fear and a changed relationship. Deaths have a switch, off by default.
- Perk trees are only for aliens and mermaids: they are the only occults without one in the base game. Aliens could get brain power, gems, mind reading, memory erasing and abductions; mermaids hydration, songs, weather and ocean calls.
- Alien brain power moves into the needs panel in place of energy. The base game already has the value and a low brain power mood, but hides it.
- Try first: whether the game can show a new perk tree at all (otherwise use a menu), and whether the needs panel can show brain power.

## 6. Development

- Code, comments, commits and documentation are in English first. The README, this plan and in-game text also have Traditional Chinese versions.
- The game uses Python 3.7. Development uses a separate install that leaves the system versions alone.
- The project lives outside the Mods folder and OneDrive. Only built files are copied into Mods for testing.
- Age, probability and belly formulas are pure functions with no game imports, so they can be unit tested outside the game.
- Animations are written in Python (`tools/motion`), without Blender. Models may need Blender and Sims 4 Studio, to be installed in phase 8.
- Game source and other people's mods never go into the repo. Whether to use Git LFS for large assets such as `.blend` files is decided in phase 8.
