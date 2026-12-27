# Gravida

[繁體中文](README.zh-TW.md)

A pregnancy gameplay mod for The Sims 4. Version 1.0.0, made and tested on game version 1.130.87 (PC).

## What it does

- **Babies with different fathers.** WooHoo during the first trimester can add another baby, by the same partner or someone else. Each baby has its own father, age, size and occult type. All are born together.
- **Bellies that fit.** Rounder shape, larger with more babies, and it follows how well they grow.
- **Care and harm.** Food, sleep, drinking, stress on the body and surroundings change how each baby grows. Vampire, werewolf, mermaid, spellcaster, alien and fairy babies each want different things, and twins can disagree.
- **Results.** Babies can be born robust, frail or premature. Badly kept ones may come early, well kept ones may come late.
- **Moods instead of a panel.** The mother's moods hint at how the babies are doing, and why.
- **Chest and hips** change during pregnancy and fade afterwards. Dairy and nursing add a little to the chest. Female werewolves get a chest in beast form.
- **Nothing is forbidden.** Pregnant Sims can do what other Sims do, even in labor.

Adults only: teens are left out of everything. Pets are not affected. No expansion pack is required. Texts are in English and Traditional Chinese; other languages show English, and Simplified Chinese shows Traditional.

## Install

1. Back up your saves (`Documents/Electronic Arts/The Sims 4/saves`).
2. Remove other mods that do the same thing, see [Compatibility](#compatibility).
3. Download `Gravida_1.0.0.zip` from [Releases](https://github.com/Liuuuu54/sims4-gravida/releases) and unzip it.
4. Put the `Gravida` folder into `Documents/Electronic Arts/The Sims 4/Mods`. Do not nest it deeper: the game does not load scripts more than one folder down.
5. In the game, under Game Options > Other, turn on **Enable Custom Content and Mods** and **Script Mods Allowed**, then restart the game.

You should have:

```
Mods/Gravida/Gravida.ts4script        the mod itself
Mods/Gravida/Gravida_Tuning.package   birth traits, moods and texts
Mods/Gravida/Gravida_Body.package     belly, chest and hip shapes
```

Install all three. `Optional/Gravida_WolfMesh.package` makes the bare chest of female werewolves rounder in beast form. It needs the Werewolves pack and does not work together with other mods that replace that body. Put it in the same folder if you want it.

To check, open the cheat console (Ctrl+Shift+C) and type `gravida.status`.

**Update:** replace the three files and keep `gravida_settings.json`.

**Remove:** delete the folder. Saves still load, and a mother in the middle of a pregnancy still gives birth, but the extra babies are gone. It is cleaner to wait until about five Sim days after the last birth, when her body is back to normal.

## Settings

The first time you load a household the mod writes `gravida_settings.json` next to itself. Open it with a text editor, change `true` or `false`, and restart the game.

| Setting | Default | Meaning |
|---|---|---|
| `pregnancy_loss` | `false` | Long, serious harm can end in losing a baby. A warning mood always comes first |
| `premature_births` | `true` | Badly harmed babies can come early |
| `overdue_births` | `true` | Well kept babies can come a few hours late |
| `wolf_form_chest` | `true` | Female werewolves have a chest in beast form |

The first two also hold back the matching events of Pandasama's Childbirth Mod while they are off.

## Compatibility

| Mod | |
|---|---|
| MC Command Center | Works. Its pregnancy chances are used |
| WickedWhims | Works. Its own pregnancy roll can add a baby |
| Pandasama's Childbirth Mod | Works. Birth, hospital and baby care stay with it |
| Pregnancy In Motion | Loads and gives birth together without errors |
| Responsible Pregnancy | Loads and gives birth together without errors. The two judge the pregnancy separately |
| `sims4me_pregnantsimscandomore` | Remove it, Gravida does this |
| Gradual Pregnancy Bump Changes, and other mods that change the belly | Remove them, both change the same thing |

## Known limits

- Each stage was tested in the game, some of them with test commands. A whole pregnancy has not been played from start to end in one go.
- The WickedWhims connection was tested by calling its pregnancy roll, not through a played scene.
- Four babies at once were born correctly; five and six were not tried.
- A full household leaves no room for extra babies.
- The werewolf chest looks a little angular without the optional file.
- Game updates can break script mods. Take the mod out after an update until you know it works.

Report problems under [Issues](https://github.com/Liuuuu54/sims4-gravida/issues), with the game version, your other mods, what `gravida.status` says and the `lastException` file if there is one.

## Development

See [docs/PLAN.md](docs/PLAN.md) for the design and what comes next, and [CHANGELOG.md](CHANGELOG.md) for changes. Next is 1.1: pregnancies that play differently for each occult.

License: [Apache 2.0](LICENSE). Not made or endorsed by Electronic Arts.
