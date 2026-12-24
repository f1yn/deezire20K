# DeeZire 20K — Cross-Compatibility Canon

## 1. What this is (and isn't)

DeeZire 20K is a **local compatibility setup** for running **Red Alert 2 DeeZire v8.0** in VERA20K—not a redistributed port of DeeZire's assets.

- **Source of truth:** your own local, unmodified `Mods/ra2deez80` folder.
- **How it works ("transform locally"):** a small Python script reads your local `Mods/ra2deez80` folder, extracts and normalises the few broken INI entries into `Mods/deezire20K`, and leaves your original download untouched.
- **Goal:** VERA20K runs DeeZire v8.0 cleanly using generic engine fixes plus a minimal, deterministic local prep step.
- **Non-goal:** shipping DeeZire's game files, altering DeeZire's balance or design, or adding DeeZire-specific hacks to VERA20K.
- **Superseded work:** `Mods/deezire20K-old` holds an earlier data-port plan; do not enact it or commit its proposed payload.

## 2. Why we don't redistribute DeeZire's assets

DeeZire v8.0 was released as freeware, but no redistribution or re-packaging licence was found in its shipped documentation. The only rights notice in the release is:

> Trademarks are the property of Electronic Arts Inc. Game content and materials copyright Electronic Arts Inc. All rights reserved. Red Alert 2 DeeZire is not a product of, or affiliated with, Westwood Studios and as such is unsupported by them.

Neither the credits' request to "spread the word" nor `Update.exe`'s embedded `"freeware"` updater string grants permission to redistribute DeeZire's files, and the mod folder also contains EA/Westwood game data.

To be a good citizen and stay within those bounds:

- `Mods/ra2deez80` stays local and is never modified, committed, or published.
- `Mods/deezire20K` tracks **only** documentation, scripts, and compatibility metadata. Its `.gitignore` ignores all generated game payload files at the repo root.
- Scripts read the local source folder and build the runtime payload locally in `Mods/deezire20K`; nothing is uploaded, downloaded, or redistributed.
- Public VERA20K compatibility work lives in the VERA20K engine and synthetic tests—not in DeeZire assets.
- If the original author is ever reached and grants explicit redistribution permission, that can be revisited separately; this canon does not assume permission.

## 3. How compatibility is split

Compatibility is divided into three clean layers so neither VERA20K nor this repo takes on mod-specific baggage:

### Layer 1 — Generic VERA20K engine fixes (preferred)

Engine fixes belong in the main VERA20K repository, with **no** DeeZire-specific checks or hardcoded module names. Anything fixed here helps all RA2/YR mods that use the same `gamemd` keys:

1. **Unit registration & cross-family references**
   - Preserve every registered type and cross-family reference so all unit types remain reachable in build menus, AI, and scenarios.
   - Handle DeeZire-exposed edge cases generically:
     - `[NADEPT] FreeUnit=MECHANIC` where `MECHANIC` is an `InfantryType` (resolve across families instead of misallocating a `VehicleType` or dropping the unit).
     - `[General] SmallVisceroid=VISC_SML` when no explicit `[VISC_SML]` section exists.
     - Types referenced in country/AI lists that aren't separately listed (the historic `ROCK`/`JUMPJET` mismatch is fixed in the local data normaliser, not in the engine).
   - Cover with regression tests verifying the full registry survives loading and expected buildable types appear.
2. **Stock `gamemd` keys missing from VERA's reader**
   - `Doggie=yes` (dog panic/guard behaviour)
   - `DetectionDistance=`
   - `CanBeach=`
   - Any other confirmed stock `gamemd` key missing from VERA; do **not** add non-native typos (`CanPassiveAcquire`, `Solent`, etc.) as engine aliases.
3. **Superweapon compatibility**
   - Support `Type=PsychicGas` and `Action=PsychicGas` for Psychic Beacon mode swaps as a generic superweapon kind/action (or, if native evidence shows `gamemd` treats it as a no-op, document that and test it instead of inventing behaviour).
4. **Presentation & occupancy keys (small, data-dormant)**
   - `SuperAnimFourX/Y`, `ActiveAnimTwoX/Y`, `PreProductionAnim*`, `ProductionAnimZDamagedAdjust`, `UseTurretShadow`, `UseNormalLight`/`UseNormaLight`, `Weapon1TurretLocked`, `ShovelSounds`, `AirDeathFinishSounds`, and extended occupancy slots if native YR supports them.
   - Keep these inert for retail data and covered by synthetic tests.

### Layer 2 — Local deterministic normalizer (`scripts/deezire_compat.py`)

A small Python script in `Mods/deezire20K/scripts/` prepares the local runtime folder from your downloaded copy of DeeZire. It contains no DeeZire assets, never downloads anything, and never edits `Mods/ra2deez80`.

```sh
python3 Mods/deezire20K/scripts/deezire_compat.py \
  --source Mods/ra2deez80 \
  --dest Mods/deezire20K
```

What it does:

- **Defaults:** `--source` defaults to `Mods/ra2deez80`; `--dest` defaults to `Mods/deezire20K`.
- **Copies game payload only:** MIX archives, `ai.ini`, `aimd.ini`, `ra2.csf`, `ra2md.csf`, `deezire.pkt`, and `elocaldeezire.mix` (copied from `elocaldeezire.bak`). Skips Windows `.exe` files, installers, updaters, `.url` shortcuts, and docs.
- **Extracts loose YR INIs:** unpacks the 24 Yuri's Revenge INIs (`rulesmd.ini`, `artmd.ini`, `soundmd.ini`, `evamd.ini`, `thememd.ini`, `mpmodesmd.ini`, mode/theater INIs) from `expandmd02.mix` into the destination root without touching the source archive.
- **Writes `mod.ini`:** generates local mod metadata for VERA20K.
- **Applies minimal text repairs (§4):** deterministic and safe to re-run; only writes into `--dest`.
- **Supports `--check`:** verifies the destination matches the expected output without modifying files.
- **Independent verification:** `scripts/verify_compat.py` checks the generated payload structure and prints `COMPAT OK` on success.
- **Clean Git state:** generated root files and `mod.ini` are `.gitignore`d; only `docs/` and `scripts/` are tracked.

### Layer 3 — User-local optional assets

Some installation choices belong solely to the user's local setup:

- **Custom shroud (`elocaldeezire.bak`):** the normalizer copies `elocaldeezire.bak` to `elocaldeezire.mix` so `shroud.shp` is enabled without modifying `Mods/ra2deez80`.
- **Enhanced audio (`Upgrade.exe` / `LANGMD.MIX`):** DeeZire's optional audio installer patches `LANGMD.MIX` from an external `.wnp` file that is not in `Mods/ra2deez80`. The normalizer never fabricates audio or patches retail `LANGMD.MIX`; any local patched `LANGMD.MIX` or `.wav`/`.opus` files remain user-owned.

## 4. Minimal local data normalisations

Only unambiguous typos and missing registry entries are fixed locally (full details in [patches.md](patches.md)):

| File | Normalisation |
| --- | --- |
| `rulesmd.ini` | `[British] VeteranInfantry=SNIPE,ENGINEER,ROCK` → `...JUMPJET` |
| `rulesmd.ini` | `[SEIS] CanPassiveAcquire=no` → `CanPassiveAquire=no` |
| `rulesmd.ini` | `[CHRP] CanPassiveAcquire=yes` → `CanPassiveAquire=yes` |
| `rulesmd.ini` | `[APOC] Solent=875` → `Soylent=875` |
| `artmd.ini` | `[MECHANIC] StartFireFrame=56` → `StartFiringFrame=56` |
| `soundmd.ini` | Restore `[SoundList] 30=CrazyIvanDeploy` and `[CrazyIvanDeploy]` (`Sounds=icraatta`, `Volume=55`) |
| `soundmd.ini` | Add `[SoundList] 1002=SubMove` and `[SubMove]` (`Sounds=vsqumova vsqumovb`, `Control=random`, `FShift=-10 10`, `Volume=40`) |
| `soundmd.ini` | `[MADTankAttackCommand]` `mcvsmoa` → `vmcsmoa` |
| `aimd.ini` | Trigger typos `FORTESS` → `FORTRESS`, `NAAPWR` → `NAPOWR`, `NATEK` → `NATECH` |

**Left untouched (documented instead):** `JAMR` task-force member, malformed AI trigger, missing AI TeamTypes, missing `GAGAP_A`/`GAGAP_AD` art, missing external audio tokens, and `FreeUnit=MECHANIC` (handled generically by VERA20K).

## 5. Acceptance gates

The local setup and engine patch are ready when all of the following hold:

1. `python3 Mods/deezire20K/scripts/deezire_compat.py --source Mods/ra2deez80 --dest Mods/deezire20K` produces a YR-loadable folder without modifying `Mods/ra2deez80`.
2. `python3 Mods/deezire20K/scripts/verify_compat.py` prints `COMPAT OK` and confirms required files exist, `elocaldeezire.mix` is present (and no `.bak`), no `.exe` files were copied, all §4 normalisations are applied, and `docs/canon.md` + `docs/i-will-investigate.md` exist.
3. `git -C Mods/deezire20K status --short` shows only tracked repo files—never the generated payload.
4. `asset ini-roots --ra2-dir <game> --mod-dir Mods/deezire20K` selects the YR profile and resolves the mod roots from the generated payload.
5. A headless `vera20k-play` / probe run shows the expected registries, build options (including Yuri/Allied defense sets), and superweapon gating.
6. VERA20K engine tests cover the generic compatibility fixes with synthetic rules and pass via the repository's focused Cargo test commands.
