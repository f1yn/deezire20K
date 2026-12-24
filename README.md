# DeeZire 20K

Local compatibility setup for running **Red Alert 2 DeeZire v8.0** in **VERA20K**.

> **Pending PR:** VERA20K engine compatibility and CrateWars fixes are in review; this note will be updated once the PR is published.

## How it works

DeeZire 20K does not bundle DeeZire v8.0 or EA/Westwood game assets. Instead, it provides documentation and a small local setup script that transforms your own downloaded copy of DeeZire v8.0 into a VERA20K-ready mod folder:

1. You download the original **Red Alert 2 DeeZire v8.0** release into `Mods/ra2deez80`.
2. You run `scripts/deezire_compat.py` to build `Mods/deezire20K` locally.
3. Your original `Mods/ra2deez80` folder stays untouched; the generated folder skips Windows `.exe` files, extracts the loose Yuri's Revenge INIs, and repairs a few INI typos.

Generated game files stay local and are ignored by Git.

## Quick Start

### 1. Get DeeZire v8.0

Download and unpack the original mod into `Mods/ra2deez80` (alongside `Mods/deezire20K`):

| Mod | Download |
| --- | --- |
| Red Alert 2 DeeZire v8.0 | https://www.gamefront.com/games/cnc-red-alert-2/file/ra2-deezire/download |

### 2. Prepare your local mod folder

From the VERA20K root directory, run:

```sh
python3 Mods/deezire20K/scripts/deezire_compat.py
```

If your unpacked DeeZire folder is somewhere else, pass `--source` and `--dest` explicitly:

```sh
python3 Mods/deezire20K/scripts/deezire_compat.py \
  --source /path/to/ra2deez80 \
  --dest Mods/deezire20K
```

The script is deterministic and safe to re-run at any time without modifying your source folder.

### 3. Verify the setup (optional)

```sh
python3 Mods/deezire20K/scripts/verify_compat.py
```

You should see `COMPAT OK`.

## Documentation

- [docs/README.md](docs/README.md) — Overview of the compatibility docs and scripts.
- [docs/canon.md](docs/canon.md) — Architecture, legal boundary, engine vs. local-script split, and acceptance checks.
- [docs/patches.md](docs/patches.md) — Exact list of files copied, INIs extracted, and typos repaired.
- [docs/i-will-investigate.md](docs/i-will-investigate.md) — Detailed investigation notes on DeeZire v8.0 behavior in VERA20K.

## License

The compatibility scripts and documentation in this repository are licensed under the GNU General Public License v3.0 — see [LICENSE](LICENSE).

This license applies **only** to the scripts and documentation in this repository. It does **not** cover *Command & Conquer: Red Alert 2*, *Yuri's Revenge*, or *Red Alert 2 DeeZire v8.0* assets, which are not distributed here and remain under their respective owners' rights.
