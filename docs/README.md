# DeeZire 20K — Compatibility Docs

This folder documents how **DeeZire 20K** prepares a local, unmodified **Red Alert 2 DeeZire v8.0** download (`Mods/ra2deez80`) to run under VERA20K without redistributing any game assets.

## Documents

- [canon.md](canon.md) — The compatibility model, legal boundary, engine vs. local-script split, and acceptance checks.
- [patches.md](patches.md) — Exact manifest of copied files, extracted INIs, and text repairs applied by the setup script.
- [i-will-investigate.md](i-will-investigate.md) — Investigation findings on DeeZire v8.0 behavior and compatibility gaps.
- Main repo implementation plan: `.pi/plans/deezire20k-cross-compat.md`.

*(An earlier data-copy plan in `Mods/deezire20K-old` is superseded and should not be used.)*

## Scripts

- `scripts/deezire_compat.py` — Builds (or `--check`s) the local payload from `Mods/ra2deez80`.
- `scripts/verify_compat.py` — Verifies the generated payload structure and INI normalisations.
- `scripts/verify_runtime.py` — Checks VERA20K asset/INI root resolution against the generated payload.
