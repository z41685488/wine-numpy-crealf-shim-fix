#!/usr/bin/env python3
"""
gen_math_shim.py - generate math_shim.def forwarding entries from a real
Windows ucrtbase.dll (or any PE DLL).

The built-in Wine ucrtbase.dll lacks the crealf/cimag family. The shim DLL
(ucrtmath.dll) implements those 6 functions itself (ucrt_fix.c) and forwards
every standard C math export to the built-in ucrtbase via .def forwarding
entries of the form:

    EXPORTS
        acos = ucrtbase.acos
        acosf = ucrtbase.acosf
        ...

Usage:
    python gen_math_shim.py /path/to/ucrtbase.dll > math_shim.def

The script is self-contained: it parses the PE export directory directly
(no pefile dependency) and filters the exports down to the standard C math
function family (base names plus the f/l variant suffixes).
"""

import struct
import sys

# Standard C math function base names (double precision). Variants with
# 'f' (float) and 'l' (long double) suffixes are added automatically.
MATH_BASE_NAMES = [
    "acos", "acosh", "asin", "asinh", "atan", "atan2", "atanh",
    "cbrt", "ceil", "copysign", "cos", "cosh", "erf", "erfc",
    "exp", "exp2", "expm1", "fabs", "fdim", "floor", "fma", "fmax",
    "fmin", "fmod", "frexp", "hypot", "ilogb", "ldexp", "lgamma",
    "llrint", "llround", "log", "log10", "log1p", "log2", "logb",
    "lrint", "lround", "modf", "nan", "nearbyint", "nextafter",
    "nexttoward", "pow", "remainder", "remquo", "rint", "round",
    "scalbln", "scalbn", "sin", "sinh", "sqrt", "tan", "tanh",
    "tgamma", "trunc",
]

SUFFIXES = ["", "f", "l"]

KNOWN = {
    f"{base}{suffix}"
    for base in MATH_BASE_NAMES
    for suffix in SUFFIXES
}
# functions that exist without the plain double variant
KNOWN |= {"atan2f", "atan2l", "fmaf", "fmal", "frexpf", "frexpl",
          "hypotf", "hypotl", "ldexpf", "ldexpl", "modff", "modfl",
          "nanf", "nanl", "nextafterf", "nextafterl", "nexttowardf",
          "nexttowardl", "remquof", "remquol", "scalblnf", "scalblnl",
          "scalbnf", "scalbnl"}


def read_file(path):
    with open(path, "rb") as f:
        return f.read()


def rva_to_offset(data, sections):
    """Convert an RVA to a file offset using the PE section table."""
    for virt_addr, virt_size, raw_ptr in sections:
        if virt_addr <= rva < virt_addr + max(virt_size, 1):
            return raw_ptr + (rva - virt_addr)
    return None


def parse_exports(data):
    """Return the sorted list of exported function names of a PE DLL."""
    if data[:2] != b"MZ":
        raise ValueError("not a PE file (bad DOS header)")
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_off:pe_off + 4] != b"PE\0\0":
        raise ValueError("not a PE file (bad PE signature)")

    machine = struct.unpack_from("<H", data, pe_off + 4)[0]
    opt_off = pe_off + 24
    magic = struct.unpack_from("<H", data, opt_off)[0]
    if magic == 0x10B:  # PE32
        dd_off = opt_off + 96
    elif magic == 0x20B:  # PE32+
        dd_off = opt_off + 112
    else:
        raise ValueError(f"unknown optional header magic 0x{magic:x}")

    num_sections = struct.unpack_from("<H", data, pe_off + 6)[0]
    sec_off = opt_off + struct.unpack_from("<H", data, pe_off + 20)[0]
    sections = []
    for i in range(num_sections):
        off = sec_off + i * 40
        virt_addr = struct.unpack_from("<I", data, off + 12)[0]
        virt_size = struct.unpack_from("<I", data, off + 8)[0]
        raw_ptr = struct.unpack_from("<I", data, off + 20)[0]
        sections.append((virt_addr, virt_size, raw_ptr))

    # data directory index 0 = export table
    exp_rva, exp_size = struct.unpack_from("<II", data, dd_off)
    if exp_rva == 0:
        raise ValueError("DLL has no export table")

    exp_off = rva_to_offset(data, sections, exp_rva)
    num_names = struct.unpack_from("<I", data, exp_off + 24)[0]
    names_rva = struct.unpack_from("<I", data, exp_off + 32)[0]
    names_off = rva_to_offset(data, sections, names_rva)

    names = []
    for i in range(num_names):
        name_rva = struct.unpack_from("<I", data, names_off + i * 4)[0]
        name_off = rva_to_offset(data, sections, name_rva)
        end = data.index(b"\0", name_off)
        names.append(data[name_off:end].decode("ascii", "replace"))
    return names


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    data = read_file(sys.argv[1])
    exports = parse_exports(data)

    fwd = sorted(n for n in exports if n in KNOWN)

    print("LIBRARY ucrtmath")
    print("EXPORTS")
    print("    crealf")
    print("    creal")
    print("    creall")
    print("    cimagf")
    print("    cimag")
    print("    cimagl")
    for name in fwd:
        print(f"    {name} = ucrtbase.{name}")
    sys.stderr.write(f"# forwarded {len(fwd)} math exports\n")


if __name__ == "__main__":
    main()
