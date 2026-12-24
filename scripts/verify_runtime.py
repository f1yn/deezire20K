#!/usr/bin/env python3
"""Validate the generated DeeZire 20K payload against VERA20K's asset tool."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MOD_DIR = Path(__file__).resolve().parents[1]
ART_FOR_TYPES = [
    "GAGAP2",
    "NAGARD",
    "NADCEN",
    "NAADRN",
    "YAPSYA",
    "GAPOWRUP",
]
EXPECTED_ROOTS = {
    "profile": "yr",
    "rules": "rulesmd.ini",
    "art": "artmd.ini",
    "ai": "aimd.ini",
    "sound": "soundmd.ini",
    "eva": "evamd.ini",
    "theme": "thememd.ini",
    "modes": "mpmodesmd.ini",
}


class RuntimeCompatError(RuntimeError):
    pass


def parse_game_dir(vera_ini: Path) -> Path | None:
    if not vera_ini.is_file():
        return None
    current = None
    for raw in vera_ini.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip().lower()
            continue
        if current == "paths" and "=" in line:
            key, value = line.split("=", 1)
            if key.strip().lower() == "gamedir":
                value = value.strip().strip('"').strip("'")
                if not value:
                    return None
                path = Path(value).expanduser()
                if not path.is_absolute():
                    path = (vera_ini.parent / path).resolve()
                return path
    return None


def resolve_game_dir(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_absolute():
            path = (Path.cwd() / path).resolve()
        if not path.is_dir():
            raise RuntimeCompatError(f"game directory does not exist: {path}")
        return path
    for candidate in (REPO_ROOT / "VERA.INI", Path.cwd() / "VERA.INI"):
        path = parse_game_dir(candidate)
        if path is not None:
            if not path.is_dir():
                raise RuntimeCompatError(
                    f"VERA.INI GameDir does not exist: {path} (from {candidate})"
                )
            return path
    raise RuntimeCompatError(
        "no --game-dir given and no [Paths] GameDir found in VERA.INI"
    )


def is_executable(path: Path) -> bool:
    return path.is_file() and (path.stat().st_mode & 0o111) != 0


def find_asset_binary() -> Path:
    target = REPO_ROOT / "target"
    candidates: list[Path] = []
    for name in ("debug", "release", "fast"):
        candidates.append(target / name / "asset")
    if target.is_dir():
        for pattern in (
            "owned-worktrees/*/debug/asset",
            "owned-worktrees/*/release/asset",
            "owned-worktrees/*/fast/asset",
        ):
            candidates.extend(sorted(target.glob(pattern)))
    for candidate in candidates:
        if is_executable(candidate):
            return candidate
    try:
        resolved = subprocess.run(
            [
                sys.executable,
                "-m",
                "tools.cargo_run",
                "--resolve",
                "asset",
                "--profile",
                "debug",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        resolved = None
    if resolved is not None and resolved.returncode == 0:
        for line in reversed(resolved.stdout.splitlines()):
            path = Path(line.strip())
            if is_executable(path):
                return path
    raise RuntimeCompatError(
        "VERA asset binary is not available under target/.../asset or via "
        "`python3 -m tools.cargo_run --resolve asset --profile debug`; "
        "build the asset tool before running verify_runtime.py"
    )


def run_asset(asset: Path, args: list[str], game_dir: Path, mod_dir: Path) -> dict:
    command = [
        str(asset),
        *args,
        "--ra2-dir",
        str(game_dir),
        "--mod-dir",
        str(mod_dir),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeCompatError(
            "command failed:\n"
            f"  {command}\n"
            f"exit: {result.returncode}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeCompatError(
            f"command did not return JSON: {command}\n{exc}\nstdout:\n{result.stdout}"
        ) from exc


def check_ini_roots(asset: Path, game_dir: Path, mod_dir: Path) -> None:
    data = run_asset(asset, ["ini-roots"], game_dir, mod_dir)
    roots = data.get("ini_roots", {})
    for key, expected in EXPECTED_ROOTS.items():
        actual = roots.get(key)
        if not isinstance(actual, str) or actual.lower() != expected.lower():
            raise RuntimeCompatError(
                f"ini-roots {key}: expected {expected!r}, got {actual!r}"
            )
    sources = data.get("sources", [])
    mod_sources = {
        str(source.get("logical_name", "")).lower(): str(source.get("source_archive", ""))
        for source in sources
    }
    for logical in ("rulesmd.ini", "artmd.ini", "aimd.ini"):
        archive = mod_sources.get(logical, "")
        if not archive.startswith("loose:"):
            raise RuntimeCompatError(
                f"ini-roots source for {logical} is not the loose mod file: {archive!r}"
            )


def check_art_for(asset: Path, game_dir: Path, mod_dir: Path) -> None:
    for type_id in ART_FOR_TYPES:
        data = run_asset(asset, ["art-for", type_id], game_dir, mod_dir)
        candidates = (
            data.get("shp_candidates", [])
            + data.get("cameo_candidates", [])
            + data.get("voxel_candidates", [])
        )
        if not any(row.get("exists") for row in candidates):
            raise RuntimeCompatError(
                f"art-for {type_id}: no mod/retail asset candidate resolved"
            )
        for warning in data.get("warnings", []):
            lowered = str(warning).lower()
            if "no candidate resolved" in lowered or "missing body" in lowered:
                raise RuntimeCompatError(f"art-for {type_id}: {warning}")


def check_find_shroud(asset: Path, game_dir: Path, mod_dir: Path) -> None:
    data = run_asset(asset, ["find", "shroud.shp"], game_dir, mod_dir)
    if not data.get("found"):
        raise RuntimeCompatError("find shroud.shp: asset was not found")
    winner = data.get("winner") or {}
    archive = str(winner.get("archive", ""))
    if archive.lower() != "elocaldeezire.mix":
        raise RuntimeCompatError(
            f"find shroud.shp: winner archive is {archive!r}, expected 'elocaldeezire.mix'"
        )


def check_csf(asset: Path, game_dir: Path, mod_dir: Path) -> None:
    data = run_asset(asset, ["csf-get", "NAME:CHRP"], game_dir, mod_dir)
    entries = data.get("entries", [])
    values = [str(entry.get("value", "")) for entry in entries]
    if "Chrono Prison" not in values:
        raise RuntimeCompatError(
            f"csf-get NAME:CHRP: expected 'Chrono Prison', got {values!r}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", default=None)
    parser.add_argument("--mod-dir", type=Path, default=DEFAULT_MOD_DIR)
    args = parser.parse_args()
    try:
        game_dir = resolve_game_dir(args.game_dir)
        mod_dir = args.mod_dir
        if not mod_dir.is_absolute():
            mod_dir = (Path.cwd() / mod_dir).resolve()
        if not mod_dir.is_dir():
            raise RuntimeCompatError(f"mod directory does not exist: {mod_dir}")
        asset = find_asset_binary()
        check_ini_roots(asset, game_dir, mod_dir)
        check_art_for(asset, game_dir, mod_dir)
        check_find_shroud(asset, game_dir, mod_dir)
        check_csf(asset, game_dir, mod_dir)
    except RuntimeCompatError as exc:
        print(f"RUNTIME COMPAT FAILED: {exc}")
        return 1
    print("RUNTIME COMPAT OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
