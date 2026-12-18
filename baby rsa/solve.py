#!/usr/bin/env python3
"""
Solve the close-prime RSA CTF challenge.

Usage:
    python3 solve.py output.txt

The input file should contain lines like:
    n = ...
    e = 65537
    c = ...
"""

import re
import sys
from math import isqrt
from pathlib import Path


def read_values(path):
    text = Path(path).read_text()
    values = {}
    for name in ("n", "e", "c"):
        match = re.search(rf"\b{name}\s*=\s*(\d+)", text)
        if not match:
            raise ValueError(f"Could not find {name} in {path}")
        values[name] = int(match.group(1))
    return values["n"], values["e"], values["c"]


def fermat_factor(n):
    """Factor n when its two prime factors are very close."""
    a = isqrt(n)
    if a * a < n:
        a += 1

    while True:
        b2 = a * a - n
        b = isqrt(b2)
        if b * b == b2:
            p, q = a - b, a + b
            if p * q == n:
                return p, q
        a += 1


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else "output.txt"
    n, e, c = read_values(input_file)

    print("[+] Factoring n with Fermat's method...")
    p, q = fermat_factor(n)
    print("[+] Found factors")
    print(f"p = {p}")
    print(f"q = {q}")

    phi = (p - 1) * (q - 1)
    d = pow(e, -1, phi)
    m = pow(c, d, n)

    flag = m.to_bytes((m.bit_length() + 7) // 8, "big")
    print(f"[+] Plaintext bytes: {flag!r}")
    try:
        print(f"[+] Flag: {flag.decode()}")
    except UnicodeDecodeError:
        print("[!] Plaintext is not valid UTF-8; see bytes above.")


if __name__ == "__main__":
    main()
