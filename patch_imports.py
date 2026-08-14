#!/usr/bin/env python3
"""
patch_imports.py - rewrite a DLL name inside a PE file's import table.

Used by the Wine numpy fix to point numpy's _multiarray_umath.pyd at the
ucrtmath.dll shim instead of the api-set name it cannot resolve:

    python patch_imports.py path/to/_multiarray_umath.pyd

It replaces the first occurrence of the byte string
"api-ms-win-crt-math-l1-1-0.dll" with "ucrtmath.dll" + NUL, leaving the
rest of the original bytes untouched. Because PE import names are
NUL-terminated strings referenced by RVA, the loader reads "ucrtmath.dll"
and stops at the NUL; the leftover bytes before the next name string are
simply not referenced.

After patching, copy ucrtmath.dll next to the .pyd (or into system32):

    cp ucrtmath.dll <wineprefix>/drive_c/py311/Lib/site-packages/numpy/core/

Safety: refuses to run if the target name is not found, and prints a scan
of how many occurrences existed (expect exactly 1 for numpy's pyd).
"""

import shutil
import sys

TARGET = b"api-ms-win-crt-math-l1-1-0.dll"
REPLACEMENT = b"ucrtmath.dll\x00"  # shorter, NUL-terminated


def patch(path, dry_run=False):
    with open(path, "rb") as f:
        data = bytearray(f.read())

    count = data.count(TARGET)
    print(f"found {count} occurrence(s) of {TARGET.decode()} in {path}")
    if count == 0:
        print("nothing to patch")
        return False
    if count > 1:
        print("WARNING: multiple occurrences, patching only the first")

    idx = data.index(TARGET)
    if dry_run:
        print(f"would patch at byte offset 0x{idx:x}")
        return True

    data[idx:idx + len(REPLACEMENT)] = REPLACEMENT
    with open(path, "wb") as f:
        f.write(data)
    print(f"patched at byte offset 0x{idx:x} -> {REPLACEMENT.rstrip(b'\\0').decode()}")
    return True


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    dry = "--dry-run" in sys.argv
    # keep a backup next to the original
    if not dry:
        shutil.copy2(path, path + ".bak")
    ok = patch(path, dry_run=dry)
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
