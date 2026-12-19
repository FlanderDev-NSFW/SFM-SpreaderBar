# SpreaderBar 3.0.0

A spreader bar for **Secret Flasher Manaka**: cuffs on both ankles hold her legs apart at the bar's width, whatever she does.
Like the game's handcuffs, but for the legs.

Model: ["Rigged Spreader bar"](https://smutba.se/project/1144cf06-d54c-41d5-ae4f-3b27ced5ac6c/) by CableNSFW, updated by Crute ([CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/)).

## Requirements
- Secret Flasher Manaka (tested with v1.1.3)
- BepInEx 6 for IL2CPP (tested with build 738)
- **FMF 1.0.0** or newer - it brings RestraintHub 2.7, which this version needs (a standalone RestraintHub 2.4 or older is not enough)

## Install
Extract the zip into the game folder (the folder with `SecretFlasherManaka.exe`). You get `BepInEx/plugins/SpreaderBar/`.

## How to use
Press `U` to open FMF and equip **Spreader Bar** on the **Restraints** tab (select it, then right click or Enter). With it selected in the
worn list (`B` selects):

| Key | Does |
|---|---|
| `+` / `-` | wider / narrower (1 cm per press, hold to repeat) |
| hold `F` | struggle free |

She can still walk, crouch and crawl, but not run. The narrower the bar, the slower she walks. The cuffs have a
fixed size; `Model.FitCuffs = true` sizes them to her ankles instead.

Missions (Custom Missions v2) can put it on and lock it through FMF's restraint functions: `RtHub_Apply("SpreaderBar")`, setting `width` (cm) - see [Missions.md](https://github.com/FlanderDev-NSFW/SFM-RestraintHub/blob/main/docs/Missions.md).

**Links:** while it is on, FMF's Links tab (and its aiming mode) offers both ankle cuffs as connection points - hook a chain, rope or
leash from there to a floor ring, a post, a wall eye or a pole, and she can't walk further than the link is long.

## Settings
`BepInEx/config/FlanderDev.SFM.SpreaderBar.cfg` (created on the first start). Most useful:

| Setting | Default | |
|---|---|---|
| Bar.WidthCm | 25 | width (`+` / `-` change it) |
| Bar.MinWidthCm / MaxWidthCm | 16 / 60 | range of `+` / `-` |
| Walk.SpeedAtMinWidth / SpeedAtMaxWidth | 0.35 / 0.6 | walking speed at the narrowest / widest bar (1 = normal speed) |
| General.Mode | LegsApart | `SpreadLegWalk` also keeps her in the spread-leg walk pose |
| Unlock.SuccessChance | 1 | chance that struggling frees her (1 = first try) |

## Good to know
- Whether the bar is on is saved with the game; the width is a setting, the same in every save.
- At normal walking speed the feet slide a little (the walk animation's steps are longer than the bar allows).
- Fitted cuffs (`Model.FitCuffs`) are measured barefoot; with boots or socks they may sit less well.

Single-player / offline only. Code: MIT licence (`LICENSE.txt`). Model: ["Rigged Spreader bar"](https://smutba.se/project/1144cf06-d54c-41d5-ae4f-3b27ced5ac6c/) by CableNSFW, updated by Crute, CC BY-ND 4.0 (smutba.se; details in `LICENSE-MODELS.txt`).

## Building from source
- .NET SDK 8, and a copy of the game with BepInEx 6 IL2CPP started once: copy `Directory.Build.local.props.example` to
  `Directory.Build.local.props` and set `GameDir`. Then `dotnet build src/SpreaderBar/SpreaderBar.csproj -c Release`.
- It compiles against RestraintHub's API (2.7, shipped with [FMF](https://github.com/FlanderDev-NSFW/SFM-FMF)): `lib/RestraintHub/RestraintHub.dll` (`build/ci.py deps` fetches it), or the one FMF installed in the game.
- The source of the mod is `src/SpreaderBar` and its tests (`tests/`); `lib/SfmKit` is a copy of the shared [SfmKit](https://github.com/FlanderDev-NSFW/SfmKit)
  library; `docs/` holds the developer notes.
- Every push to `main` builds, tests and releases it (`.github/workflows/release.yml`, `build/ci.py`).
