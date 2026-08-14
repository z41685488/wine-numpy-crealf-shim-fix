# Wine numpy crealf shim fix

Fixes `import numpy` crashes under **Wine 8.0** (Debian 12) when a Windows numpy
wheel's `_multiarray_umath.pyd` imports the C99 complex-number helpers
`crealf` / `creal` / `creall` / `cimagf` / `cimag` / `cimagl` that Wine's
built-in `ucrtbase.dll` does **not** export.

Verified with **numpy 2.4.6** and **MetaTrader5 5.0.6090** (Windows embeddable
Python 3.11 under Wine), 2026-08.

## Problem

- Wine 8.0 ships a built-in `ucrtbase.dll` that lacks the `crealf`/`cimag`
  family of complex-number accessors.
- numpy's `_multiarray_umath.pyd` imports them through the API-set
  `api-ms-win-crt-math-l1-1-0.dll`.
- Result: `import numpy` crashes immediately (missing symbol), which blocks
  `import MetaTrader5` and any downstream numeric/trading code.

## Why the obvious fixes don't work

1. **`WINEDLLOVERRIDES=ucrtbase=n`** (force native Microsoft UCRT globally)
   breaks Wine itself: Wine's 32-bit subsystem cannot load the 64-bit native
   `ucrtbase.dll`, and other Wine system DLLs depend on the built-in one.
2. **Overriding the api-set name** (e.g. `api-ms-win-crt-math-l1-1-0.dll=n`)
   has no effect: Wine resolves api-set names through its own built-in path.

Environment fact that makes the fix possible: both Wine prefixes'
`system32/ucrtbase.dll` are the **real Microsoft UCRT** (4.1 MB, 2486 exports,
including `crealf`/`creal`/`cimag`) — Wine just chooses the built-in copy by
default. The shim therefore only needs to cover the *built-in* exports.

## The fix (two steps)

1. **Build a tiny shim DLL `ucrtmath.dll` (~99 KB)** that
   - implements the 6 missing complex functions itself (`ucrt_fix.c`), and
   - **forwards the standard C math exports** (≈170 in the bundled
     `math_shim.def`; run `gen_math_shim.py` against your real ucrtbase for
     the full ~260-entry list) to the built-in `ucrtbase`.
2. **Patch the import table** of `_multiarray_umath.pyd`: rewrite the
   DLL-name string `api-ms-win-crt-math-l1-1-0.dll` → `ucrtmath.dll`
   (`patch_imports.py`), then copy `ucrtmath.dll` next to the `.pyd`
   (or into `system32`).

A scan of every `.pyd` in the environment showed only
`_multiarray_umath.pyd` needs `crealf` — the patch is one byte-string
replacement at a single offset (historically `0x343c4e`).

## Build

```bash
# Debian 12
apt install -y mingw-w64

./build.sh            # runs gen_math_shim.py (if ucrtbase.dll is present),
                      # compiles ucrt_fix.c + math_shim.def -> ucrtmath.dll
```

`build.sh` needs a Windows `ucrtbase.dll` to regenerate the exact forwarding
list; a pre-generated `math_shim.def` covering the standard C math functions
is included so the shim compiles out of the box.

## Patch and verify (inside the Wine prefix)

```bash
# find the offending pyd (adjust for your site-packages)
PYD="C:/py311/Lib/site-packages/numpy/core/_multiarray_umath.pyd"
python patch_imports.py "$PYD"
# copy shim next to the pyd (or to system32)
cp ucrtmath.dll <wineprefix>/drive_c/py311/Lib/site-packages/numpy/core/

wine python -c "import numpy; print(numpy.__version__)"   # works now
wine python -c "import MetaTrader5; print(MetaTrader5.__version__)"
```

## Files

| File | Purpose |
|---|---|
| `ucrt_fix.c` | implementations of `crealf/creal/creall/cimagf/cimag/cimagl` |
| `gen_math_shim.py` | self-contained PE export parser; generates `math_shim.def` forwarding entries from a real `ucrtbase.dll` |
| `math_shim.def` | pre-generated `.def`: 6 implemented complex functions + ~170 `name = ucrtbase.name` forwarders |
| `patch_imports.py` | rewrites the import-table DLL name inside a PE file (`api-ms-win-crt-math-l1-1-0.dll` → `ucrtmath.dll`) |
| `build.sh` | mingw-w64 build wrapper |

## Notes / pitfalls

- The same shim technique generalises to **other Wine + Python dependency
  problems**: instead of fighting `WINEDLLOVERRIDES`, compile a small
  forwarding DLL for exactly the missing exports and point the import table
  at it.
- Wine Python scripts that print non-ASCII can hit encoding errors; keep
  diagnostic output pure ASCII.
- Keep the shim DLL architecture (x86-64) matching the Python build (64-bit).

## License

MIT
