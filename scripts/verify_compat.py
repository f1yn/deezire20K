#!/usr/bin/env python3
"""Independent structural checker for the local DeeZire 20K payload."""
from __future__ import annotations

import sys
from pathlib import Path

PORT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "expand01.mix",
    "expandmd02.mix",
    "ecachedeezire.mix",
    "ecachedeezeez.mix",
    "cache.mix",
    "ai.ini",
    "aimd.ini",
    "ra2.csf",
    "ra2md.csf",
    "deezire.pkt",
    "elocaldeezire.mix",
    "rulesmd.ini",
    "artmd.ini",
    "soundmd.ini",
    "evamd.ini",
]


def parse_ini(path: Path) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    for raw in path.read_text(encoding="latin-1").splitlines():
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = sections.setdefault(line[1:-1].strip(), {})
            continue
        if current is not None and "=" in line:
            key, value = line.split("=", 1)
            current[key.strip()] = value.split(";", 1)[0].strip()
    return sections


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def main() -> int:
    missing = [name for name in REQUIRED_FILES if not (PORT / name).is_file()]
    require(not missing, "missing required files: " + ", ".join(missing))

    require(not list(PORT.glob("*.exe")), "Windows executables present in port root")
    require(not (PORT / "elocaldeezire.bak").exists(), "elocaldeezire.bak present in port root")

    rules = parse_ini(PORT / "rulesmd.ini")
    for section in ("British", "SEIS", "CHRP", "APOC"):
        require(section in rules, f"rulesmd.ini missing section [{section}]")
    require(rules["British"].get("VeteranInfantry") == "SNIPE,ENGINEER,JUMPJET",
            "rulesmd.ini [British] VeteranInfantry is not normalized")
    require(rules["SEIS"].get("CanPassiveAquire") == "no",
            "rulesmd.ini [SEIS] CanPassiveAquire is not normalized")
    require("CanPassiveAcquire" not in rules["SEIS"],
            "rulesmd.ini [SEIS] still contains CanPassiveAcquire")
    require(rules["CHRP"].get("CanPassiveAquire") == "yes",
            "rulesmd.ini [CHRP] CanPassiveAquire is not normalized")
    require("CanPassiveAcquire" not in rules["CHRP"],
            "rulesmd.ini [CHRP] still contains CanPassiveAcquire")
    require(rules["APOC"].get("Soylent") == "875",
            "rulesmd.ini [APOC] Soylent is not normalized")
    require("Solent" not in rules["APOC"],
            "rulesmd.ini [APOC] still contains Solent")

    art = parse_ini(PORT / "artmd.ini")
    require("MECHANIC" in art, "artmd.ini missing section [MECHANIC]")
    require(art["MECHANIC"].get("StartFiringFrame") == "56",
            "artmd.ini [MECHANIC] StartFiringFrame=56 missing")
    require("StartFireFrame" not in art["MECHANIC"],
            "artmd.ini [MECHANIC] still contains StartFireFrame")

    sound = parse_ini(PORT / "soundmd.ini")
    sound_list = sound.get("SoundList", {})
    require(sound_list.get("30") == "CrazyIvanDeploy",
            "soundmd.ini [SoundList] 30=CrazyIvanDeploy missing")
    require(sound_list.get("1002") == "SubMove",
            "soundmd.ini [SoundList] 1002=SubMove missing")
    require(sound.get("CrazyIvanDeploy", {}).get("Sounds") == "icraatta",
            "soundmd.ini [CrazyIvanDeploy] Sounds=icraatta missing")
    require(sound.get("CrazyIvanDeploy", {}).get("Volume") == "55",
            "soundmd.ini [CrazyIvanDeploy] Volume=55 missing")
    sub = sound.get("SubMove", {})
    require(sub.get("Sounds") == "vsqumova vsqumovb", "soundmd.ini [SubMove] Sounds missing")
    require(sub.get("Control") == "random", "soundmd.ini [SubMove] Control=random missing")
    require(sub.get("FShift") == "-10 10", "soundmd.ini [SubMove] FShift missing")
    require(sub.get("Volume") == "40", "soundmd.ini [SubMove] Volume=40 missing")
    madtank_text = (PORT / "soundmd.ini").read_text(encoding="latin-1")
    require("vmcsmoa" in madtank_text, "soundmd.ini missing vmcsmoa")
    require("mcvsmoa" not in madtank_text, "soundmd.ini still contains mcvsmoa")
    require("vmcsmoa" in sound.get("MADTankAttackCommand", {}).get("Sounds", ""),
            "soundmd.ini [MADTankAttackCommand] lacks vmcsmoa")
    require("mcvsmoa" not in sound.get("MADTankAttackCommand", {}).get("Sounds", ""),
            "soundmd.ini [MADTankAttackCommand] still contains mcvsmoa")

    aimd = (PORT / "aimd.ini").read_text(encoding="latin-1")
    for token in ("FORTRESS", "NAPOWR", "NATECH"):
        require(token in aimd, f"aimd.ini missing corrected token {token}")
    for token in ("FORTESS", "NAAPWR", "NATEK"):
        require(token not in aimd, f"aimd.ini still contains {token}")

    for name in ("canon.md", "i-will-investigate.md", "README.md"):
        require((PORT / "docs" / name).is_file(), f"docs/{name} missing")

    print("COMPAT OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
