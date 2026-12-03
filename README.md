# Boom Blox (Wii, PAL) — decompilation

Work-in-progress matching decompilation of **Boom Blox** (Wii, European release, game ID `RBKP69`),
built on [decomp-toolkit](https://github.com/encounter/decomp-toolkit) (`dtk`) and the
[dtk-template](https://github.com/encounter/dtk-template).

The build reproduces the original `main.dol` byte for byte
(SHA-1 `0e5881d55e484f7c17e3cb0c87d7dda88a58fae8`). Code is matched object by object and linked in
place of the original bytes; everything not yet decompiled is linked from the dtk-split original.

## Status

| | |
|---|---|
| Objects linked from source | 82 (14 MSL math, 67 Wii SDK / runtime / MetroTRK, 1 game) |
| Functions matched | 348 of 34,087 |
| Code matched (bytes, hash-gated) | ~60.6 KB of 5.56 MB (≈ 1.09 %) |
| Matched under the rules | ~57.4 KB (≈ 1.03 %) — 2 units rely on matching hacks and are listed as `MATCH-PENDING` in `config/RBKP69/match_status.txt`; 23 units are partial translation units |

Most matched code so far is library code taken from the public
[doldecomp/ogws](https://github.com/doldecomp/ogws) project (CC0), checked byte for byte against this binary.
Game code (the `Lion*` engine, `PQRS::` classes, Havok integration) is essentially untouched.

## What this repo does **not** contain

No game files and no compilers. You need:

1. **Your own `main.dol`** from a PAL Boom Blox disc, placed at `orig/RBKP69/sys/main.dol`.
   Check it: `sha1sum orig/RBKP69/sys/main.dol` must print `0e5881d55e484f7c17e3cb0c87d7dda88a58fae8`.
   (`nodtool extract -p data game.rvz out/` extracts `sys/main.dol` from an RVZ/ISO.)
2. **Metrowerks compilers** (proprietary, not distributed here) in `build/compilers/`
   (the `compilers_20251118` pack the template downloads from `files.decomp.dev`).
3. Tools in `build/tools/` and `build/binutils/`: `wibo`, `sjiswrap.exe`, `objdiff-cli`,
   [gc-wii-binutils](https://github.com/encounter/gc-wii-binutils), and a **patched dtk** (below).

## Patched dtk

`dtk` v1.9.0 rejects this DOL because its header BSS range (`0x805E3D00` + `0x4770`) is smaller than
the real BSS cleared at startup. `patches/dtk-1.9.0-bss-range-warning.patch` turns that check into a warning.
Build it with Rust ≥ 1.88 and place the binary at `build/tools/dtk-patched`.

## Building

```sh
./build.sh          # configures with explicit tool paths, then runs ninja
```

The build ends with a check that the rebuilt DOL matches `config/RBKP69/build.sha1`.
(`build.sh` passes the tool paths explicitly because the template would otherwise try to re-download them.)

## Compilers (determined by byte-exact matching)

| Code | Compiler |
|---|---|
| Wii SDK, runtime, MetroTRK | Metrowerks `GC/3.0a5.2` (ogws flags) |
| MSL math library (fdlibm) | `Wii/0x4201_127`, `-O4,p -func_align 4` |
| Game code | Wii-family (float→int scheduling matches `Wii/*`, not `GC/*`); exact version not yet determined |
| Linker | `GC/1.3.2` (the Wii linker lays out sections differently) |

See [`NOTES.md`](NOTES.md) for the method, the source edits needed to match this SDK build, known non-matching
units, and open leads. `tools/matchfind/` contains the scripts used to find matches (paths are sandbox-specific).

## Credits

- Wii SDK / runtime / MSL / MetroTRK reference code comes from [doldecomp/ogws](https://github.com/doldecomp/ogws) (Wii Sports), CC0.
  Only files that verify byte for byte against this binary are used, with the edits listed in `NOTES.md`.
- The workflow in [`AGENTS.md`](AGENTS.md) is adapted from
  [lemiur/Game-Decompilation-Skill-For-Claude](https://github.com/lemiur/Game-Decompilation-Skill-For-Claude) (CC BY 4.0).

## Contributing

Read [`AGENTS.md`](AGENTS.md) first. Pick a function, write the source, `ninja`, and check the diff with `objdiff-cli`/`objdiff`.
Do not commit game files, `build/`, or compilers.

## License

CC0 (see `LICENSE`), matching the template and ogws. Boom Blox, Havok and the Wii SDK are the property of
their respective owners; this project ships no game assets.
