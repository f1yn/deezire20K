# DeeZire 20K — Investigation Findings (Cross-Compatibility Revision)

## 1. Bottom line

The original unpacked DeeZire v8.0 folder (`Mods/ra2deez80`) already loads and mostly runs in
VERA20K. The remaining problems split cleanly into:

1. **VERA20K engine compatibility gaps** — generic `gamemd` keys/types missing from VERA; these
   should be fixed in VERA source with synthetic tests.
2. **A short list of unambiguous DeeZire data typos/omissions** — these can be repaired by a local,
   deterministic Python normalizer that reads the local `Mods/ra2deez80` folder and produces a
   generated local payload without committing or shipping DeeZire assets.
3. **External/user-local installation state** — the enhanced-audio patch for `LANGMD.MIX` and the
   DCP-controlled `elocaldeezire.bak` naming; these are not engine bugs and must remain user-local
   optional assets.

This replaces the earlier “port/copy DeeZire into a new mod repository” plan, which was moved to
`Mods/deezire20K-old`.

## 2. Licensing constraint

No explicit licence or redistribution grant for DeeZire was found in the mod documentation. The
shipped notices are:

- `RedMe.doc` / `RedMeMD.doc`: *“Trademarks are the property of Electronic Arts Inc. Game content
  and materials copyright Electronic Arts Inc. All rights reserved. Red Alert 2 DeeZire is not a
  product of, or affiliated with, Westwood Studios and as such is unsupported by them.”*
- The credits request “spread the word so others can enjoy it,” which is not a licence.
- `Update.exe` contains an updater string `All rights reserved. This software is freeware.`, which
  is not a DeeZire asset licence.
- No `LICENSE`, `COPYING`, terms-of-use, modification permission, or redistribution permission was
  found in the bundled docs or text files.

Conclusion: DeeZire assets stay local and unmodified. The repository here contains only docs and
scripts; generated payload is ignored by `.gitignore`. Public compatibility work belongs in
VERA20K engine source and synthetic tests, not in a repacked mod.

## 3. Current loading behavior

VERA selects the YR profile because the folder contains YR roots and `expandmd02.mix`:

```text
profile: yr
rules: rulesmd.ini
art: artmd.ini
ai: aimd.ini
sound: soundmd.ini
eva: evamd.ini
themes: thememd.ini
modes: MPModesMD.ini
```

The classic RA2 family in `expand01.mix` is ignored under YR profile; that is expected for the
“Red Alert 2 Yuris Revenge DeeZire” data. The mod's own `rulesmd.ini` identifies itself as that
edition and the recorded test sessions used the Yuri faction.

Loaded runtime counts observed with the mod active:

- 427 effective buildings (428 listed values with duplicate `NAPSYA` collapsed)
- 78 infantry (77 listed plus implicit `VISC_SML` from `[General] SmallVisceroid=VISC_SML`)
- 139 vehicles (137 listed plus implicit `VISC_SML` and `MECHANIC`)
- 21 aircraft
- 878 registered sound definitions
- 486 EVA events
- 250 overlay types
- 14 base superweapon types, 15 after mode merge

## 4. Why the build menu looked incomplete

The underlying content is present; most “missing” items are gated by the mod's own data.

### 4.1 Country/tech gating

`Owner=` is only an eligibility list. `Prerequisite=`, `RequiredHouses=`, `ForbiddenHouses=`,
`TechLevel=`, and `BuildLimit=` still decide whether a house can build a type.

For Yuri (the country recorded in the local replays):

- Available new items: `PRST`, `PCOMMANDO`, `YURIX`, `GNDT`, `MYRI`, `JFISH`, `YAWALL`,
  `NAPSYB`, and `YAPSYA` when superweapons are enabled.
- `VISC_LRG` requires captured `CASLAB`.
- `NAGARD`, `NAADRN`, `VOLKOV`, `MIST`, and `MIST2` list `YuriCountry` in `Owner` but require
  Soviet/Allied prerequisite buildings the Yuri tech tree does not own; they are unavailable
  without captured tech.
- `GAGAP2` is Korea-only; `GAFWLL` is France-only; `GAPOWRUP`/`GAHPAD` are Allied-only;
  `NADCEN` excludes Yuri; `CARRIERB`/`FORTRESS` are American-only; and so on.

### 4.2 Superweapons option

All recorded local test replays had `super_weapons = false`. VERA correctly hides buildings with a
`DisableableFromShell=yes` superweapon, including at least:

- `YAPSYA` Psychic Beacon (Defense tab; mode files set `SuperWeapon=SpyPlaneSpecial` with
  `DisableableFromShell=yes`)
- `YAGNTC` / `YAPPET`
- `NADCEN` Soviet Air Control Center
- stock Chronosphere, Weather Control, Iron Curtain, Nuclear Silo

This is expected behaviour, not a loading failure. Superweapons must be enabled to see those
buildings.

### 4.3 Deliberate `TechLevel=-1` / crate / secret / deployed items

These are not normal build-menu entries:

- Infantry: `MECHANIC`, `PBOM`, `BRUTE2`
- Vehicles: `MLAYR2`–`MLAYR6`, `1TNK`–`4TNK`, `FTNK`, `MLRS`, `APC`, `BGGY`, `BIKE`, `REPAIR`,
  `SONIC`, `HMEC`, `HVR`, `STNK`, `M113`, `HUMVEE`, `ART2`, `ARTY`, `TAPC`, `SUBTANK`, `ATRN`,
  `FLATA`, `TRACTOR`, `TRUCK2`
- Aircraft: `TRNSPORT`, `SOVCOPT`, `CIVP2`, `BPLN2`
- Buildings: `NAFIST`, `GAARTY`, `GADPSA`, `GAMINE`–`GAMINE5`, `CAARMR`, `MADDUMMY`, `RADDUMMY`,
  `GAVTEX`, `CAWASH02`, `CACLIFF`, `CAWASH12`, `CAFLAG`

Heroes `CLNT`, `ARND`, `STLN` and `HOVR`/`VISC_LRG` need captured `CASLAB`. Global Dominance mode
(`MPGlobalMD.ini`, mode 14) broadens owners; Battle mode does not.

## 5. Confirmed VERA engine compatibility gaps

These should be fixed generically in VERA20K, with synthetic tests, not by editing DeeZire.

- **Missing unit type registration / cross-family references**
  - `[NADEPT] FreeUnit=MECHANIC`: `MECHANIC` is an InfantryType, but VERA's building reader treats
    `FreeUnit=` as a VehicleType. VERA logs:
    `Object 'MECHANIC' is registered in multiple native type categories`.
  - `[General] SmallVisceroid=VISC_SML` allocates an implicit type without a `[VISC_SML]` section.
  - The mod's `VeteranInfantry=SNIPE,ENGINEER,ROCK` references the art ID `ROCK` instead of
    `JUMPJET`; this is handled in the local data normalizer as a mod typo, but VERA must retain
    every legitimately registered type and expose all types in build/AI lookup.
  - The user observed missing unit types; the engine patch must include a regression check over
    the full registry/projection so no registered type disappears or is mis-bound by cross-family
    references.
- **Generic native key readers not present in VERA**
  - `Doggie=yes` (dog panic/guard/ore behaviour; dormant in retail data, present in `gamemd`
    strings).
  - `DetectionDistance=`.
  - `CanBeach=`.
  - `CanPassiveAcquire`/`Solent`/`StartFireFrame` are **not** engine keys; they are original mod
    typos and belong in the local normalizer.
- **Superweapon compatibility**
  - Mode files use `Type=PsychicGas` and `Action=PsychicGas` for the Psychic Beacon (the mode files
    swap `[SpyPlaneSpecial]`/`[PsychicGasSpecial]` names). VERA's `SuperWeaponKind` has no
    `PsychicGas` kind and `Action` lookup has no `PsychicGas`, so it becomes `NoEffect`.
  - `gamemd.exe` also contains no `PsychicGas` string, so confirm original intent before
    implementing; if supported, add it as a generic superweapon kind/action, otherwise document it
    as no-effect and test that.
- **Small presentation/occupancy readers**
  - `SuperAnimFourX/Y`, `ActiveAnimTwoX/Y`, `PreProductionAnim*`, `ProductionAnimZDamagedAdjust`,
    `UseTurretShadow`, `UseNormalLight`/`UseNormaLight`, `Weapon1TurretLocked`, `ShovelSounds`,
    `AirDeathFinishSounds`, and occupancy slots beyond the current supported limit.
- **Already supported** (no change needed): `CloakGenerator`, `CloakRadiusInCells`,
  `GapRadiusInCells`, `SuperGapRadiusInCells`, `Armory`, `Hospital`, `SuperWeapon2`, and common
  prerequisite/house keys.

## 6. Local data normalizations (not engine fixes)

The local Python normalizer reads `Mods/ra2deez80` and produces a generated payload in
`Mods/deezire20K` without touching or redistributing the source.

- Enable `elocaldeezire.bak` as `elocaldeezire.mix`; it contains a custom `shroud.shp` (differs
  from retail checksum) and must not remain `.bak`.
- Exclude Windows helpers (`DCP.exe`, `Upgrade.exe`, `Update.exe`, `Uninstal.exe`, docs binaries,
  `.url`).
- Extract the YR INIs from `expandmd02.mix` to loose overrides and apply:
  - `rulesmd.ini`: `ROCK` → `JUMPJET`, `CanPassiveAcquire` → `CanPassiveAquire` on `SEIS`/`CHRP`,
    `Solent` → `Soylent`.
  - `artmd.ini`: `StartFireFrame` → `StartFiringFrame` on `[MECHANIC]`.
  - `soundmd.ini`: restore `CrazyIvanDeploy` and `SubMove` registry/sections; fix `mcvsmoa` →
    `vmcsmoa`.
  - `aimd.ini`: fix unmistakable trigger target typos `FORTESS` → `FORTRESS`, `NAAPWR` →
    `NAPOWR`, `NATEK` → `NATECH`.
- Leave original defects documented rather than inventing fixes: `JAMR` unknown task-force member,
  malformed AI trigger, missing TeamType references, missing `GAGAP_A`/`GAGAP_AD` art, and
  `FreeUnit=MECHANIC` (handled by the engine patch above).

## 7. Audio and external assets

DeeZire's optional enhanced-audio installer is `Upgrade.exe` (WinPatch Apply 1.2): it patches the
user's `LANGMD.MIX` with an external `.wnp` file. No `.wnp` and no patched `LANGMD.MIX` are present
in `Mods/ra2deez80`.

Missing tokens in the unpatched local assets:

- Sound sections: `GattlingPowerOn`/`bgatpowup`, `GattlingPowerOff`/`bgatpowdn`,
  `TanyaSabotage`/`itanate`, `SealFear`/`iseafea`, `SealSabotage`/`iseaexd`,
  `EinsteinIdle`/`ieinsef`+`ieinseg`, `BorisIdle`/`iborsef`, `GIIdle`/`igiatg`,
  `VolkovIdle`/`iromsef`, `PropagandaTruck`/`aprotr1`–`aprotr5`,
  `TanyaPrimeFear`/`itanfea`; `MADTankAttackCommand`/`mcvsmoa` is fixed by the normalizer to the
  existing `vmcsmoa`.
- EVA: `EVA_Countdown`/`ceva034`+`csof034`+`cyur034`.

These are external user-local assets. The normalizer must not fabricate clips or patch the retail
`LANGMD.MIX`. VERA should accept locally supplied loose `.wav`/`.opus` clips or a locally patched
`LANGMD.MIX`; all other missing cues degrade to silence without breaking the match.

## 8. Implementation approach

1. Keep `Mods/ra2deez80` untouched as the local reference source.
2. Implement the local Python compatibility normalizer in `Mods/deezire20K/scripts/` with a main
   `deezire_compat.py` (source/dest arguments, idempotent copy/extract/transform, `--check`) and a
   `verify_compat.py` assertion script. Generated payload remains gitignored.
3. Apply the minimal VERA20K engine patch separately in the main repository:
   - registry/type-preservation fixes, including `FreeUnit` cross-family handling;
   - generic `Doggie`, `DetectionDistance`, `CanBeach` readers;
   - `PsychicGas` superweapon/action compatibility (or documented no-effect test);
   - presentation/occupancy readers;
   - focused synthetic tests.
4. Verify with the generated local payload using `asset`, `vera20k-play` headless `build_options`,
   and focused Cargo tests.
5. Keep the compatibility dossier and findings in this folder; do not copy DeeZire assets into
   git or publish a derivative mod.
