# DeeZire 20K — Local Compatibility Patch Manifest

This document enumerates exactly what `Mods/deezire20K/scripts/deezire_compat.py` copies and changes when preparing a local
VERA20K-compatible payload from an unpacked DeeZire v8.0 source folder. It is a deterministic, local-only transform:
the source folder is read-only, generated payload files stay untracked/ignored, and no engine or mod assets are
redistributed.

## 1. Payload selection

The script copies these files from the source folder to the destination root:

- `expand01.mix`
- `expandmd02.mix`
- `ecachedeezire.mix`
- `ecachedeezeez.mix`
- `cache.mix`
- `ai.ini`
- `aimd.ini`
- `ra2.csf`
- `ra2md.csf`
- `deezire.pkt`

It also copies `elocaldeezire.bak` to `elocaldeezire.mix` (enabling the custom archive without changing the source) and
removes any stale `elocaldeezire.bak` from the destination.

Windows helpers and distribution extras are **not** copied: no `.exe`, `.dll`, `.url`, `.doc`, `.chm`, `.txt`, or `.liu`
files. The source folder is never modified.

## 2. Loose YR INI extraction

The script parses the unencrypted new-format Westwood MIX `expandmd02.mix` using padded CRC-32 name hashes and extracts
these 24 loose YR INIs into the destination root:

- `rulesmd.ini`, `artmd.ini`, `soundmd.ini`, `evamd.ini`, `thememd.ini`, `mpmodesmd.ini`
- `rmgmd.ini`, `snowmd.ini`, `temperatmd.ini`, `urbanmd.ini`, `uimd.ini`
- `mpbattlemd.ini`, `mpcoopmd.ini`, `mpcratemd.ini`, `mpduelmd.ini`, `mpfreeforallmd.ini`, `mpglobalmd.ini`,
  `mpguermd.ini`, `mpmeatmd.ini`, `mpmwmd.ini`, `mpnavalmd.ini`, `mpnukemd.ini`, `mpteammd.ini`, `mpunholymd.ini`

The archive itself remains in the destination for non-INI assets.

## 3. `mod.ini` metadata

The generated destination `mod.ini` contains:

```ini
[Mod]
Name=Red Alert 2 DeeZire 20K
Version=8.0-port.1
Author=DeeZire
About=Cross-platform data port of Red Alert 2 DeeZire v8.0 for Yuri's Revenge.
Terms=DeeZire's original mod terms apply; see docs/canon.md.
```

## 4. Exact INI transformations

Only unambiguous data typos/omissions are repaired here. Generic engine compatibility is handled separately in VERA20K
engine source, not by adding mod-specific branches or non-native engine aliases.

### `rulesmd.ini`

| Section | Before | After | Reason |
| --- | --- | --- | --- |
| `[British]` | `VeteranInfantry=SNIPE,ENGINEER,ROCK` | `VeteranInfantry=SNIPE,ENGINEER,JUMPJET` | `ROCK` is an art/image name, not a rules type; `JUMPJET` is the Rocketeer rules type. |
| `[SEIS]` | `CanPassiveAcquire=no` | `CanPassiveAquire=no` | Native key spelling is `CanPassiveAquire`. |
| `[CHRP]` | `CanPassiveAcquire=yes` | `CanPassiveAquire=yes` | Native key spelling is `CanPassiveAquire`; the source places this key in `[CHRP]`. |
| `[APOC]` | `Solent=875` | `Soylent=875` | Native refund key spelling is `Soylent`. |

### `artmd.ini`

| Section | Before | After | Reason |
| --- | --- | --- | --- |
| `[MECHANIC]` | `StartFireFrame=56` | `StartFiringFrame=56` | Native key spelling is `StartFiringFrame`. |

### `soundmd.ini`

- Insert `30=CrazyIvanDeploy` in `[SoundList]` between `29=CrazyIvanSelect` and `31=CrazyIvanFear`.
- Add section `[CrazyIvanDeploy]` with `Sounds=icraatta` and `Volume=55`.
- Insert `1002=SubMove` in `[SoundList]` after `1001=DeeZireRandom`.
- Add section `[SubMove]` with:
  ```ini
  Sounds=vsqumova vsqumovb
  Control=random
  FShift= -10 10
  Volume=40
  ```
- Insert both new sections immediately before the final `[DEEZIRE]` header.
- In `[MADTankAttackCommand]`, replace the sound token `mcvsmoa` with `vmcsmoa` on the `Sounds=` line.

These restore missing sound registry entries/sections and correct a sound token to an existing registered sound.

### `aimd.ini`

In `[AITriggerTypes]`, correct the exact trigger token typos on their matching trigger lines:

- `FORTESS` → `FORTRESS`
- `NAAPWR` → `NAPOWR`
- `NATEK` → `NATECH`

## 5. Verification

- `scripts/deezire_compat.py --check` validates that all generated files exist, no `.exe` or `elocaldeezire.bak` exists,
  and all transformations above are present.
- `scripts/verify_compat.py` independently rechecks the payload structure and patched values.
- `scripts/verify_runtime.py` uses VERA20K's asset tool to check the YR INI roots, art resolution for key types,
  `elocaldeezire.mix` resolution for `shroud.shp`, and the `Name:CHRP` string lookup.
- Re-running `scripts/deezire_compat.py` is deterministic and idempotent.

## 6. Deliberately not transformed

These original-data defects are documented rather than patched here:

- `JAMR` unknown task-force member
- malformed AI trigger
- missing AI TeamTypes
- missing `GAGAP_A`/`GAGAP_AD` art
- missing external audio tokens
- `[NADEPT] FreeUnit=MECHANIC` (handled generically by the VERA20K engine type-registration fix)

The optional enhanced-audio patch to `LANGMD.MIX` is a user-local asset choice: neither the `.wnp` nor a patched
`LANGMD.MIX` is present, and this process never fabricates audio or patches retail `LANGMD.MIX`.

## 7. Engine-side compatibility boundary

The local payload alone does not supply the generic VERA20K engine behavior for these source-data constructs:

- cross-family `FreeUnit=` resolution (for `FreeUnit=MECHANIC`),
- `Doggie`, `DetectionDistance`, `CanBeach`,
- presentation/art keys such as `UseTurretShadow`, `Weapon1TurretLocked`, damaged Z offsets, and the `UseNormaLight`
  spelling,
- `Type=PsychicGas` / `Action=PsychicGas` parsing and no-effect dispatch,
- the CrateWars crate-regeneration bridge/navigation performance fix.

Those live in the VERA20K engine compatibility PR, linked from the repository `README.md`.
