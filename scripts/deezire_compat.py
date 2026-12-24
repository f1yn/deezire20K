#!/usr/bin/env python3
"""Generate the local DeeZire 20K compatibility payload for VERA20K.

The source folder is read-only. Only the generated payload in --dest is written.
"""
from __future__ import annotations

import argparse
import re
import shutil
import struct
from pathlib import Path

DEFAULT_SOURCE = Path(__file__).resolve().parents[2] / "ra2deez80"
DEFAULT_DEST = Path(__file__).resolve().parents[1]

COPY_FILES = [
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
]

YR_INIS = [
    "rulesmd.ini",
    "artmd.ini",
    "soundmd.ini",
    "evamd.ini",
    "thememd.ini",
    "mpmodesmd.ini",
    "rmgmd.ini",
    "snowmd.ini",
    "temperatmd.ini",
    "urbanmd.ini",
    "uimd.ini",
    "mpbattlemd.ini",
    "mpcoopmd.ini",
    "mpcratemd.ini",
    "mpduelmd.ini",
    "mpfreeforallmd.ini",
    "mpglobalmd.ini",
    "mpguermd.ini",
    "mpmeatmd.ini",
    "mpmwmd.ini",
    "mpnavalmd.ini",
    "mpnukemd.ini",
    "mpteammd.ini",
    "mpunholymd.ini",
]

MOD_INI = (
    "[Mod]\r\n"
    "Name=Red Alert 2 DeeZire 20K\r\n"
    "Version=8.0-port.1\r\n"
    "Author=DeeZire\r\n"
    "About=Cross-platform data port of Red Alert 2 DeeZire v8.0 for Yuri's Revenge.\r\n"
    "Terms=DeeZire's original mod terms apply; see docs/canon.md.\r\n"
)

SECTION_RE = re.compile(r"^\[([^\]]+)\][ \t]*\r?$", re.MULTILINE)


class CompatError(RuntimeError):
    """Raised when the source data does not match an expected anchor."""


def mix_hash(name: str) -> int:
    upper = name.upper().encode("ascii")
    crc = 0xFFFFFFFF
    for byte in upper:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xEDB88320 if crc & 1 else crc >> 1
    residue = len(upper) % 4
    if residue:
        fill = upper[len(upper) - residue]
        for byte in [residue] + [fill] * (3 - residue):
            crc ^= byte
            for _ in range(8):
                crc = (crc >> 1) ^ 0xEDB88320 if crc & 1 else crc >> 1
    return (crc ^ 0xFFFFFFFF) & 0xFFFFFFFF


def read_mix_entries(path: Path) -> dict[int, bytes]:
    data = path.read_bytes()
    if len(data) < 6:
        raise CompatError(f"{path.name} is too small to be a MIX archive")
    first = struct.unpack_from("<H", data, 0)[0]
    if first == 0:
        flags = struct.unpack_from("<H", data, 2)[0]
        index = 4
    else:
        flags = 0
        index = 0
    if flags & 2:
        raise CompatError(f"{path.name} is encrypted; expected unencrypted new-format MIX")
    count = struct.unpack_from("<H", data, index)[0]
    entries_start = index + 6
    body = entries_start + count * 12
    entries: dict[int, bytes] = {}
    for i in range(count):
        ident, offset, size = struct.unpack_from("<III", data, entries_start + i * 12)
        data_start = body + offset
        data_end = data_start + size
        if data_end > len(data):
            raise CompatError(f"{path.name}: entry {i} extends past end of archive")
        entries[ident] = data[data_start:data_end]
    return entries


def section_matches(text: str, name: str) -> list[re.Match[str]]:
    return [m for m in SECTION_RE.finditer(text) if m.group(1).strip().lower() == name.lower()]


def section_span(text: str, name: str) -> tuple[int, int]:
    matches = section_matches(text, name)
    if len(matches) != 1:
        raise CompatError(f"expected exactly one [{name}] section, found {len(matches)}")
    start = matches[0].end()
    next_match = SECTION_RE.search(text, start)
    end = next_match.start() if next_match else len(text)
    if end < start:
        raise CompatError(f"malformed section [{name}]")
    return start, end


def line_pattern(contents: str) -> re.Pattern[str]:
    return re.compile(r"(?m)^" + re.escape(contents) + r"(?=\r?$)")


def line_matches(body: str, contents: str) -> list[re.Match[str]]:
    return list(line_pattern(contents).finditer(body))


def replace_line_in_section(text: str, section: str, old: str, new: str) -> str:
    start, end = section_span(text, section)
    body = text[start:end]
    old_matches = line_matches(body, old)
    if len(old_matches) > 1:
        raise CompatError(f"ambiguous anchor in [{section}]: {old!r} ({len(old_matches)} matches)")
    if len(old_matches) == 0:
        if len(line_matches(body, new)) == 1:
            return text
        raise CompatError(f"missing anchor in [{section}]: {old!r}")
    match = old_matches[0]
    body = body[: match.start()] + new + body[match.end() :]
    return text[:start] + body + text[end:]


def insert_line_after(text: str, section: str, anchor: str, inserted: str, follower: str | None = None) -> str:
    start, end = section_span(text, section)
    body = text[start:end]
    if line_matches(body, inserted):
        return text
    anchors = line_matches(body, anchor)
    if len(anchors) != 1:
        raise CompatError(f"expected one anchor line in [{section}]: {anchor!r} (found {len(anchors)})")
    anchor_match = anchors[0]
    line_end = body.find("\n", anchor_match.end())
    if line_end == -1:
        raise CompatError(f"anchor line has no newline in [{section}]: {anchor!r}")
    newline = "\r\n" if line_end > 0 and body[line_end - 1] == "\r" else "\n"
    if follower is not None:
        next_start = line_end + 1
        next_line_end = body.find("\n", next_start)
        next_line = body[next_start:next_line_end if next_line_end != -1 else len(body)].rstrip("\r")
        if next_line != follower:
            raise CompatError(
                f"expected {follower!r} immediately after {anchor!r} in [{section}], found {next_line!r}"
            )
    insert_at = line_end + 1
    return text[: start + insert_at] + inserted + newline + text[start + insert_at :]


def insert_sections_before_final_header(text: str, header: str, blocks: list[tuple[str, str]]) -> str:
    if not blocks:
        return text
    matches = section_matches(text, header)
    if not matches:
        raise CompatError(f"missing final [{header}] header")
    target = matches[-1]
    newline = "\r\n" if "\r\n" in text else "\n"
    addition = "".join(
        f"[{section}]{newline}{body.replace(chr(10), newline)}{newline}"
        for section, body in blocks
        if not section_matches(text, section)
    )
    if not addition:
        return text
    pos = target.start()
    if pos > 0 and text[pos - 1] != "\n":
        addition = newline + addition
    return text[:pos] + addition + text[pos:]


def has_section(text: str, name: str) -> bool:
    return bool(section_matches(text, name))


def normalize_rules(text: str) -> str:
    text = replace_line_in_section(
        text, "British", "VeteranInfantry=SNIPE,ENGINEER,ROCK", "VeteranInfantry=SNIPE,ENGINEER,JUMPJET"
    )
    text = replace_line_in_section(text, "SEIS", "CanPassiveAcquire=no", "CanPassiveAquire=no")
    text = replace_line_in_section(text, "CHRP", "CanPassiveAcquire=yes", "CanPassiveAquire=yes")
    text = replace_line_in_section(text, "APOC", "Solent=875", "Soylent=875")
    return text


def normalize_art(text: str) -> str:
    return replace_line_in_section(text, "MECHANIC", "StartFireFrame=56", "StartFiringFrame=56")


def normalize_sound(text: str) -> str:
    text = insert_line_after(text, "SoundList", "29=CrazyIvanSelect", "30=CrazyIvanDeploy", "31=CrazyIvanFear")
    text = insert_line_after(text, "SoundList", "1001=DeeZireRandom", "1002=SubMove")

    start, end = section_span(text, "MADTankAttackCommand")
    body = text[start:end]
    sounds_lines = [m for m in re.finditer(r"(?m)^Sounds=.*(?=\r?$)", body)]
    if len(sounds_lines) != 1:
        raise CompatError(
            f"expected one Sounds= line in [MADTankAttackCommand], found {len(sounds_lines)}"
        )
    line = sounds_lines[0]
    line_text = line.group(0)
    if "mcvsmoa" in line_text:
        if line_text.count("mcvsmoa") != 1:
            raise CompatError("ambiguous mcvsmoa token in [MADTankAttackCommand]")
        fixed = line_text.replace("mcvsmoa", "vmcsmoa")
        body = body[: line.start()] + fixed + body[line.end() :]
        text = text[:start] + body + text[end:]
    elif "vmcsmoa" not in line_text:
        raise CompatError("missing Sounds anchor in [MADTankAttackCommand]")

    blocks = []
    if not has_section(text, "CrazyIvanDeploy"):
        blocks.append(("CrazyIvanDeploy", "Sounds=icraatta\nVolume=55"))
    if not has_section(text, "SubMove"):
        blocks.append(
            ("SubMove", "Sounds=vsqumova vsqumovb\nControl=random\nFShift= -10 10\nVolume=40")
        )
    text = insert_sections_before_final_header(text, "DEEZIRE", blocks)
    return text


def normalize_aimd(text: str) -> str:
    start, end = section_span(text, "AITriggerTypes")
    body = text[start:end]
    for old, new in (("FORTESS", "FORTRESS"), ("NAAPWR", "NAPOWR"), ("NATEK", "NATECH")):
        matches = list(re.finditer(r"(?<![A-Za-z0-9_])" + re.escape(old) + r"(?![A-Za-z0-9_])", body))
        if len(matches) > 1:
            raise CompatError(f"ambiguous token {old} in [AITriggerTypes] ({len(matches)} matches)")
        if len(matches) == 0:
            raise CompatError(f"missing token {old} in [AITriggerTypes]")
        match = matches[0]
        body = body[: match.start()] + new + body[match.end() :]
    return text[:start] + body + text[end:]


def generate(source: Path, dest: Path) -> None:
    if not source.is_dir():
        raise CompatError(f"source directory does not exist: {source}")
    if not dest.is_dir():
        raise CompatError(f"destination directory does not exist: {dest}")

    for name in COPY_FILES:
        src = source / name
        if not src.is_file():
            raise CompatError(f"required source file missing: {src}")
        shutil.copyfile(src, dest / name)

    elocal = source / "elocaldeezire.bak"
    if not elocal.is_file():
        raise CompatError(f"required source file missing: {elocal}")
    shutil.copyfile(elocal, dest / "elocaldeezire.mix")
    stale_bak = dest / "elocaldeezire.bak"
    if stale_bak.exists():
        stale_bak.unlink()

    entries = read_mix_entries(source / "expandmd02.mix")
    for name in YR_INIS:
        ident = mix_hash(name)
        if ident not in entries:
            raise CompatError(f"{name} not found in expandmd02.mix")
        (dest / name).write_bytes(entries[ident])

    (dest / "mod.ini").write_text(MOD_INI, encoding="utf-8", newline="")

    for name, normalize in (
        ("rulesmd.ini", normalize_rules),
        ("artmd.ini", normalize_art),
        ("soundmd.ini", normalize_sound),
        ("aimd.ini", normalize_aimd),
    ):
        path = dest / name
        raw = path.read_bytes()
        text = raw.decode("latin-1")
        updated = normalize(text)
        if updated != text:
            path.write_bytes(updated.encode("latin-1"))


def parse_ini_by_section(text: str) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    for raw in text.splitlines():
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


def check(dest: Path) -> None:
    if not dest.is_dir():
        raise CompatError(f"destination directory does not exist: {dest}")
    required = COPY_FILES + ["elocaldeezire.mix", "mod.ini"] + YR_INIS
    missing = [name for name in required if not (dest / name).is_file()]
    if missing:
        raise CompatError("missing generated files: " + ", ".join(missing))
    if not (dest / "elocaldeezire.mix").is_file():
        raise CompatError("elocaldeezire.mix is missing")
    if (dest / "elocaldeezire.bak").exists():
        raise CompatError("elocaldeezire.bak must not exist in destination")
    exes = sorted(dest.glob("*.exe"))
    if exes:
        raise CompatError("Windows executables found in destination: " + ", ".join(p.name for p in exes))

    def read(name: str) -> str:
        return (dest / name).read_bytes().decode("latin-1")

    rules = parse_ini_by_section(read("rulesmd.ini"))
    art = parse_ini_by_section(read("artmd.ini"))
    sound_text = read("soundmd.ini")
    sound = parse_ini_by_section(sound_text)
    aimd = read("aimd.ini")

    def expect(condition: bool, message: str) -> None:
        if not condition:
            raise CompatError(message)

    expect(rules.get("British", {}).get("VeteranInfantry") == "SNIPE,ENGINEER,JUMPJET",
           "rulesmd.ini [British] VeteranInfantry is not normalized")
    expect(rules.get("SEIS", {}).get("CanPassiveAquire") == "no",
           "rulesmd.ini [SEIS] CanPassiveAquire is not normalized")
    expect("CanPassiveAcquire" not in rules.get("SEIS", {}),
           "rulesmd.ini [SEIS] still contains CanPassiveAcquire")
    expect(rules.get("CHRP", {}).get("CanPassiveAquire") == "yes",
           "rulesmd.ini [CHRP] CanPassiveAquire is not normalized")
    expect("CanPassiveAcquire" not in rules.get("CHRP", {}),
           "rulesmd.ini [CHRP] still contains CanPassiveAcquire")
    expect(rules.get("APOC", {}).get("Soylent") == "875",
           "rulesmd.ini [APOC] Soylent is not normalized")
    expect("Solent" not in rules.get("APOC", {}),
           "rulesmd.ini [APOC] still contains Solent")

    expect(art.get("MECHANIC", {}).get("StartFiringFrame") == "56",
           "artmd.ini [MECHANIC] StartFiringFrame is not normalized")
    expect("StartFireFrame" not in art.get("MECHANIC", {}),
           "artmd.ini [MECHANIC] still contains StartFireFrame")

    sound_list = {k: v for k, v in sound.get("SoundList", {}).items()}
    expect(sound_list.get("30") == "CrazyIvanDeploy",
           "soundmd.ini [SoundList] 30=CrazyIvanDeploy missing")
    expect(sound_list.get("1002") == "SubMove",
           "soundmd.ini [SoundList] 1002=SubMove missing")
    expect(sound.get("CrazyIvanDeploy", {}).get("Sounds") == "icraatta",
           "soundmd.ini [CrazyIvanDeploy] Sounds is not icraatta")
    expect(sound.get("CrazyIvanDeploy", {}).get("Volume") == "55",
           "soundmd.ini [CrazyIvanDeploy] Volume is not 55")
    sub = sound.get("SubMove", {})
    expect(sub.get("Sounds") == "vsqumova vsqumovb", "soundmd.ini [SubMove] Sounds is wrong")
    expect(sub.get("Control") == "random", "soundmd.ini [SubMove] Control is wrong")
    expect(sub.get("FShift") == "-10 10", "soundmd.ini [SubMove] FShift is wrong")
    expect(sub.get("Volume") == "40", "soundmd.ini [SubMove] Volume is wrong")
    madtank = sound.get("MADTankAttackCommand", {})
    expect("vmcsmoa" in madtank.get("Sounds", "") and "mcvsmoa" not in madtank.get("Sounds", ""),
           "soundmd.ini [MADTankAttackCommand] is not normalized")

    for token in ("FORTRESS", "NAPOWR", "NATECH"):
        expect(token in aimd, f"aimd.ini missing corrected token {token}")
    for token in ("FORTESS", "NAAPWR", "NATEK"):
        expect(token not in aimd, f"aimd.ini still contains {token}")

    expect("COMPAT OK" == "COMPAT OK", "unreachable")
    print("COMPAT OK")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    try:
        if not args.source.is_dir():
            raise CompatError(f"source directory does not exist: {args.source}")
        if not args.dest.is_dir():
            raise CompatError(f"destination directory does not exist: {args.dest}")
        if not args.check:
            generate(args.source, args.dest)
        check(args.dest)
    except CompatError as exc:
        print(f"ERROR: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
