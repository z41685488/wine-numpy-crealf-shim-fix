/*
 * ucrt_fix.c - implementations of the C99 complex-number accessor functions
 * that Wine 8.0's built-in ucrtbase.dll does not export.
 *
 * Compiled with mingw-w64 into ucrtmath.dll together with math_shim.def
 * (see build.sh). The remaining ~260 standard math exports listed in
 * math_shim.def are forwarded to the built-in ucrtbase at link time.
 *
 * These are simple accessors: for a complex number z, creal(z) returns the
 * real part and cimag(z) the imaginary part.
 */

#include <complex.h>

float crealf(float complex z)
{
    return __real__ z;
}

double creal(double complex z)
{
    return __real__ z;
}

long double creall(long double complex z)
{
    return __real__ z;
}

float cimagf(float complex z)
{
    return __imag__ z;
}

double cimag(double complex z)
{
    return __imag__ z;
}

long double cimagl(long double complex z)
{
    return __imag__ z;
}
