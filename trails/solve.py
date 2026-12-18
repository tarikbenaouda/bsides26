# solve.py
# Run with: sage solve.py

from sage.all import *
import random
import secrets
from hashlib import sha256
from Crypto.Util.number import long_to_bytes
from sympy import nextprime

g = 340282366920938463463374607431768211841
e = 65537
LOW, HIGH = 2**78, 2**80

t = [
    1573774622753281292798223,
    208489083042661493832810407294868647962,
    162298418763932843645562192717655660118
]

n = 61448171081179270546059219264325625746683433375261331831808630898170447816727883320094491165562454408811714300208624065104843281864177166441793831037005240087547802352397754162571973003783870077216849073024882751103549639972101671738289822124850677842029455765418393214719079937589692557055570797078464665289
ct = 2193313983829099201212733989366472237624025663360618426640410520363775122179953454535169215376291053916951298888850216765788169457757673541739986210151790315922670260178208486912592241284329400980767337863139875253951713527491060374426580857383813192819923625686832130482833125400826556115981512102512985585


def roots_mod_g(coeffs, mod):
    """
    coeffs: ascending coefficients [c0, c1, ..., cd] of polynomial.
    Returns roots modulo mod using Sage.
    """
    if is_prime(mod):
        R = PolynomialRing(GF(mod), 'X')
        X = R.gen()
        poly = sum(R(c) * X**i for i, c in enumerate(coeffs))
        return [int(r) for r in poly.roots(multiplicities=False)]

    fac = list(factor(mod))

    # Simple fallback for prime powers / general composite.
    if any(exp != 1 for _, exp in fac):
        R = PolynomialRing(Zmod(mod), 'X')
        X = R.gen()
        poly = sum(R(c) * X**i for i, c in enumerate(coeffs))
        return [int(r) for r in poly.roots(multiplicities=False)]

    primes = [int(pr) for pr, _ in fac]
    root_sets = []

    for pr in primes:
        R = PolynomialRing(GF(pr), 'X')
        X = R.gen()
        poly = sum(R(c) * X**i for i, c in enumerate(coeffs))
        root_sets.append([int(r) for r in poly.roots(multiplicities=False)])

    # CRT combination
    combos = [(0, 1)]
    for pr, roots_pr in zip(primes, root_sets):
        new_combos = []
        for a, m in combos:
            for b in roots_pr:
                # x = a mod m, x = b mod pr
                k = ((b - a) * inverse_mod(m, pr)) % pr
                new_combos.append((a + m * k, m * pr))
        combos = new_combos

    return [int(a % mod) for a, _ in combos]


def getPrime(label, x, y, z, bits=512):
    seed = int.from_bytes(sha256(f"{label}_{x}_{y}_{z}".encode()).digest(), "big")
    return int(nextprime(random.Random(seed).getrandbits(bits)))


# Recover x from t[0] = 3x
x = int(t[0] // 3)
assert LOW <= x < HIGH

# Recover p = yz mod g from t[1] = 3x^2 + 6yz
yz_mod = int(((t[1] - 3 * x * x) * inverse_mod(6, g)) % g)

# From t[2] derive cubic for q = y+z:
# q^3 - 3*p*q + x^3 + 6*x*p - t[2]/3 = 0 mod g
inv3 = inverse_mod(3, g)
const = int((x**3 + 6 * x * yz_mod - t[2] * inv3) % g)

# Polynomial Q^3 - 3*p*Q + const
cubic_coeffs = [const, -3 * yz_mod, 0, 1]
q_roots = roots_mod_g(cubic_coeffs, g)

q_candidates = [
    r for r in q_roots
    if 2 * LOW <= r < 2 * HIGH
]

print("[*] x =", x)
print("[*] yz mod g =", yz_mod)
print("[*] q candidates =", q_candidates)

flag = None

for qsum in q_candidates:
    # y and z are roots of Y^2 - q*Y + yz_mod = 0 mod g
    quad_coeffs = [yz_mod, -qsum, 1]
    yz_roots = roots_mod_g(quad_coeffs, g)

    small_roots = [r for r in yz_roots if LOW <= r < HIGH]
    print("[*] small y/z roots =", small_roots)

    if len(small_roots) < 2:
        # If y == z, only one distinct root is returned; handle both equal.
        if len(small_roots) == 1:
            candidates = [(small_roots[0], small_roots[0])]
        else:
            continue
    else:
        candidates = [
            (small_roots[0], small_roots[1]),
            (small_roots[1], small_roots[0]),
        ]

    for y, z in candidates:
        if not (LOW <= y < HIGH and LOW <= z < HIGH):
            continue

        # Check yz congruence
        if (y * z) % g != yz_mod:
            continue

        p_rsa = getPrime("p", x, y, z)
        q_rsa = getPrime("q", x, y, z)

        if p_rsa * q_rsa == n:
            print("[+] Found x, y, z:")
            print("x =", x)
            print("y =", y)
            print("z =", z)

            phi = (p_rsa - 1) * (q_rsa - 1)
            d = inverse_mod(e, phi)
            m = int(pow(ct, d, n))
            flag = long_to_bytes(m)
            print("[+] Flag:", flag)
            break

    if flag is not None:
        break

if flag is None:
    print("[-] Failed to recover flag")