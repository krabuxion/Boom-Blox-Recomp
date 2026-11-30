# Boom Blox (Wii, PAL RBKP69) decomp - working notes

Status: build reproduces the original main.dol (SHA-1 0e5881d55e484f7c17e3cb0c87d7dda88a58fae8).
Matched/linked from source: 69 objects (14 MSL math + 54 RVL SDK/runtime/MetroTRK + 1 game), 302 functions, 51,376 bytes (0.92%).

## Setup
- orig/RBKP69/sys/main.dol  (from the disc; NOT committed). Verify the SHA-1 above.
- dtk 1.9.0 needs patches/dtk-1.9.0-bss-range-warning.patch for this DOL (header BSS range is not authoritative).
- elf2dol is run with `--ignore .bss` (configure.py: elf2dol_args) to reproduce the original header BSS (0x805E3D00, 0x4770).
- symbols.txt: lbl_805E3160 is marked noreloc (false pointer reloc over data 80 40 40 00).

## Compilers (verified by byte-exact matching against the DOL)
- SDK / runtime / MetroTRK code: Metrowerks GC/3.0a5.2, flags = ogws cflags_rvl (see configure.py cflags_rvl*).
- MSL math (fdlibm: sin/cos/tan/atan/floor/ceil/ldexp/frexp/modf/copysign/atan2/kernels): Wii/0x4201_127, -O4,p -func_align 4.
- Linker: GC/1.3.2 (the Wii/0x4201_127 linker lays out sections differently and breaks the DOL).
- Game code compiler: Wii-family (NOT GC): in game code (e.g. 0x80040958, 0x80100854, 0x8021690c) float->int is `stwu r1,-16(r1); fctiwz; ...`,
  which only the Wii/* compilers emit (GC/3.0a5.2 emits fctiwz first). Function alignment is 4 everywhere (so -func_align 4 with -O4,p).
  The exact Wii version is undetermined: all Wii/* versions are identical on every snippet tried except MSL e_pow (only 0x4201_127 matches).

## Method
- Candidate sources: doldecomp/ogws (Wii Sports, RSPE01) revolution/, runtime/, MSL/, MetroTRK/.
- Compile each file with each compiler, search the DOL's code for byte-exact function matches with relocations masked,
  derive section addresses from relocation operands, verify data bytes, generate splits + symbol renames.
- Known non-matching: MSL e_pow (constant pool has one extra 1.0), bte_logmsg.c (.bss 0x10 smaller), d_common/d_hash/pf_remove (byte diffs),
  OSArena/NANDCheck/OSUtf (symbols referenced from outside the unit).
- runtime.c: DOL has ~0x244 extra bytes between __shl2i and __cvt_dbl_ull (functions missing from ogws source).

## tools/matchfind (the matching harness; paths inside are sandbox-specific, adjust before reuse)
- msl.py: compile + masked byte search of function bytes in the DOL code. sdk.py: sweep over ogws SDK sources per compiler.
- place2.py: derive text/data/bss section addresses from relocations and verify bytes. apply.py: write splits/symbols/configure objects.
- diffmap.py: map differing words in the rebuilt DOL back to units (used to find bad units).

## Not yet handled
- C++ files (homebuttonMiniLib/HBM*.cpp match partly): weak functions (destructors) are placed elsewhere by the linker.
- ~107 SDK files match only partially (source version differs from ogws); ~11 full-match files need layout fixes (extra functions in the DOL).
- RVLFaceLib (Mii) is not in this game.

## Source edits made to match this game's SDK version (vs ogws reference)
- runtime/runtime.c: added __shr2u, __cvt_sll_flt, __cvt_ull_flt, __cvt_dbl_sll (asm, copied from the DOL).
- BASE/PPCArch.c: removed PPCMfwpar (not in this SDK build).
- AX/AXSPB.c: added an empty function after __AXSPBInit; the studio object is a 0x80-byte array (0x78 in reference).
- NWC24/NWC24Mime.c: added NWC24Base64Decode (hand-decompiled; found by brute-forcing local declaration order for exact register allocation).
- IPC/ipcMain.c: added IPCReInit (name guess). DSP/dsp_task.c: one extra string emitted as an explicit array (only the disabled FORCEACTIVE dummy referenced it).
- include/decomp/decomp.h: DECOMP_FORCEACTIVE / FORCELITERAL / FORCEACTIVE_DTOR are no-ops (the dummy functions do not exist in this binary).

## Open leads
- AX/AXAux.c: __AXAuxInit is followed by an extra small function and the Register/Get callbacks are interleaved with other small getters (partly worked out in src/revolution/AX/AXAux.c, not linked).
- NWC24/NWC24Schedule.c: two whole functions (0x15C and 0x1A0 bytes) missing from the reference source. pf_service, vi.c: layout differs.
- .init units (mem_TRK, __ppc_eabi_init, __mem) did not place yet.
- state/place_res3.json = verified placements; state/exclude.json = units that break the hash (do not re-add without fixing).

## Known gaps in the placement tooling
- Units with their own .ctors/.dtors entries (e.g. runtime/global_destructor_chain.c, which puts __destroy_global_chain_reference in .dtors$10) are not modelled; excluded for now.
- Many SDK sources fail to compile standalone (BTE headers) or are not in this game; see state/place_res3.json for verified placements.

## Honest counting
`config/RBKP69/match_status.txt` lists units whose source relies on a matching hack (MATCH-PENDING). `tools/rules_report.py`
prints bytes matched and matched-under-the-rules. Current hacks: AXSPB (0x80-byte storage array for a 0x78-byte struct),
dsp_task (explicit string array only to emit an unreferenced string), NWC24Mime (offset arithmetic on the work area).
Functions that were assembly in the original (CodeWarrior runtime, OS context/interrupt, PPC arch) are not fakematches.

## Credits
- Wii SDK / runtime / MSL / MetroTRK reference code: doldecomp/ogws (Wii Sports, RSPE01), CC0. Only files that verify
  byte-for-byte against this binary are used, with edits listed above.
- Workflow guidance in AGENTS.md is adapted from lemiur/Game-Decompilation-Skill-For-Claude (CC BY 4.0).

## Partial translation units
Nine units are only part of their original file (status PARTIAL-TU in match_status.txt): the DOL's other functions in that file differ from the
reference source (older SDK build) and stay linked from the original bytes. Units whose removed functions share file-local (static) symbols with the
rest of the file cannot be split this way (OSPlayRecord failed to link); placement also rejects any unit that would start inside an existing function.
