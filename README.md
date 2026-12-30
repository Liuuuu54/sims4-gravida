# Gravida

[繁體中文](README.zh-TW.md)

A pregnancy mod for The Sims 4. What a mother eats, where she goes and who the father is all matter, right up to the birth. No expansion pack is required.

Version 1.1.0, made on game version 1.130.87 (PC). What is new: [changelog](CHANGELOG.md).

## What changes in your game

**Several fathers in one pregnancy.** WooHoo again in the first trimester, with the same partner or another, can add one more baby. Each baby has its own father, age, size and occult type. All are born together.

**A belly that fits.** It is rounder, and grows with the number and size of the babies. Chest and hips change too, and fade after the birth.

**Care matters.**

| Good for most babies | Bad for most babies |
|---|---|
| Good home cooking, sleep, baths and massages, light exercise | Juice drinks from the bar, bubble blowers, too much coffee, poor meals |
| | Hunger, exhaustion, overtraining, extreme heat or cold, toxins |

**Results at birth.** A baby can be born robust, frail or premature. Neglect can bring labor early, good care can bring it a few hours late. Losing a baby is possible but **off by default**.

**She feels them.** From the second trimester on the babies move, and practice contractions come when she overdoes it. Rest ends them.

**Moods tell you how it is going.** There is no panel. The mother's moods hint at how the babies are doing and what type they are, and say where the feeling comes from.

**Nothing is forbidden.** Pregnant Sims can do what other Sims do, even in labor.

Only adults and older are affected. Teens and pets are left out.

## Occult babies

The baby's type counts, not the mother's: a human carrying a vampire baby gets the vampire rules, and twins can want opposite things. If the mother is the same type herself, the effects are lighter or use her own powers.

| Baby | Wants | Avoid | What the mother goes through | Its moon |
|---|---|---|---|---|
| Vampire | Plasma, nights outdoors | Sunlight, garlic, heat | Gets hungry faster without plasma. Livelier at night, tired in the sun | New moon |
| Werewolf | Meat, exercise | Wolfsbane, hunger | Gets hungry faster without meat. Temper builds up until she snaps; exercise helps | Full moon |
| Mermaid | Water, seafood | Heat, drying out | Hygiene drops faster away from water. The baby sings to people nearby, or shrieks | Gibbous moons |
| Spellcaster | Magic, creative or focused work | Overcharge, curses, exhaustion | Magic builds up and can burst, breaking something nearby. A happy baby repairs things | Waxing crescent |
| Alien | Stargazing, space, charged crystals | Sickness, toxins | Misses company without a charged gem or jewel on her. The baby feeds on its charge | Waning crescent |
| Fairy | Nature, sunlight, happy people | Filth, toxins, bad moods around her | Bored without strong feelings nearby. The baby changes her luck, and soaks up gloom | Half moons |

A night outdoors under its own moon is good for the baby. Human babies have no moon.

**A ghost for a parent:** the baby is born alive, of the usual type, but leaves a ghostly touch on the pregnancy. After dark a happy one keeps the mother company and chases her frights away. An unhappy one plays with the lights. It is no sign of losing the baby.

**Inheritance:** each baby takes its type from one parent. Aliens now work like the others: alien and human parents have a human or an alien, half and half, never a part alien. Existing part aliens stay as they are and count as human parents. Alien abductions always give an alien.

## Packs

**None is required.** Each one you own adds its part, and the rest is skipped.

For occult babies you need the pack that has the occult:

| Pack | Adds |
|---|---|
| Vampires | Vampire babies, plasma, garlic sickness |
| Werewolves | Werewolf babies, a chest for female werewolves in beast form |
| Island Living | Mermaid babies, mermaid kelp, drying out |
| Realm of Magic | Spellcaster babies, magic charge, potions, curses |
| Get to Work | Alien babies, the alien world, sickness, laboratory fumes |
| Enchanted by Nature | Fairy babies, and the luck they change |

These add more ways to help or harm:

| Pack | Adds |
|---|---|
| Crystal Creations | Charged gems and jewels for alien babies. Without it, any collected crystal or metal works |
| Seasons | Heat and cold |
| Spa Day | Massages, yoga, special baths |
| Outdoor Retreat | Time in nature, constellations, one more animation |
| Cool Kitchen Stuff | One more belly rub animation |
| City Living | Bubble blowers |
| Discover University | Juice kegs |
| Horse Ranch | Nectar |
| Eco Lifestyle | Smog |
| For Rent | Toxic mold |
| Dine Out | Food poisoning |
| Bust the Dust | Filthy homes |

## Works with

| Mod | Together |
|---|---|
| MC Command Center | Its pregnancy chances are used |
| WickedWhims | Its own pregnancy roll can add a baby too |
| Pandasama's Childbirth Mod | It handles birth, hospital and baby care; Gravida handles the pregnancy |
| Pregnancy In Motion | Both load and give birth without errors |
| Responsible Pregnancy | Both load and give birth without errors. Each judges the pregnancy on its own |

## Install

1. Back up your saves (`Documents/Electronic Arts/The Sims 4/saves`).
2. Download `Gravida_1.1.0.zip` from [Releases](https://github.com/Liuuuu54/sims4-gravida/releases) and unzip it.
3. Put the `Gravida` folder into `Documents/Electronic Arts/The Sims 4/Mods`. Do not put it inside another folder there, or the game will not load it.
4. In Game Options > Other, turn on **Enable Custom Content and Mods** and **Script Mods Allowed**, then restart the game.

You need all three files:

```
Mods/Gravida/Gravida.ts4script        the mod itself
Mods/Gravida/Gravida_Tuning.package   birth traits, moods and texts
Mods/Gravida/Gravida_Body.package     belly, chest and hip shapes
```

If you use another mod that reshapes the pregnant belly, keep only one of the two.

**Optional:** `Optional/Gravida_WolfMesh.package` makes the bare chest of female werewolves rounder in beast form. Put it in the same folder. It needs Werewolves.

**Is it working?** Press Ctrl+Shift+C and type `gravida.status`.

**Update:** replace the files and keep `gravida_settings.json`.

**Remove:** delete the folder, best about five Sim days after the last birth. Your saves still load. If someone is pregnant she still gives birth, but the extra babies are gone.

## Settings

`gravida_settings.json` appears next to the mod the first time you load a household. Open it with a text editor, change `true` (on) or `false` (off), and restart the game.

| Setting | Default | Meaning |
|---|---|---|
| `pregnancy_loss` | `false` | Long, serious neglect can end in losing a baby. A warning mood always comes first |
| `premature_births` | `true` | Badly neglected babies can come early |
| `overdue_births` | `true` | Well kept babies can come a few hours late |
| `wolf_form_chest` | `true` | Female werewolves have a chest in beast form |

While one of the first two is off, the matching event of Pandasama's Childbirth Mod is held back too.

## Good to know

- Texts are in English and Traditional Chinese. Simplified Chinese shows Traditional, other languages show English.
- A full household has no room for extra babies.
- Each part was tested in the game, often with test commands and with nearly all packs installed. A whole pregnancy in one go, playing without packs, and five or six babies at once are not tested yet.
- Game updates can break script mods. After an update, take the mod out until you know it works.

Found a problem? Write an [issue](https://github.com/Liuuuu54/sims4-gravida/issues) with your game version, your other mods, what `gravida.status` says, and the `lastException` file if there is one.

## More

[Plan](docs/PLAN.md) · [Changelog](CHANGELOG.md) · License: [Apache 2.0](LICENSE)

Not made or endorsed by Electronic Arts.
