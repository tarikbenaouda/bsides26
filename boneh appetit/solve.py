#!/usr/bin/env python3
# solve.py
# Run inside Sage environment: python solve.py
# or: sage -python solve.py

import socket
import re
import ast
from decimal import Decimal, getcontext
from fractions import Fraction

from sage.all import Matrix, ZZ

getcontext().prec = 400

HOST = "crypto-boneh-appetit.challenges.bsides.shellmates.club"
PORT = 11101


# ------------------------------------------------------------
# LLL via Sage
# ------------------------------------------------------------
def lll_reduce(B):
    M = Matrix(ZZ, B)
    M = M.LLL()
    return [[int(M[i, j]) for j in range(M.ncols())] for i in range(M.nrows())]


# ------------------------------------------------------------
# Networking
# ------------------------------------------------------------
class Conn:
    def __init__(self, host, port):
        self.s = socket.create_connection((host, port))
        self.buf = b""

    def recv_until(self, token: bytes) -> bytes:
        while token not in self.buf:
            chunk = self.s.recv(4096)
            if not chunk:
                break
            self.buf += chunk
        idx = self.buf.index(token) + len(token)
        out = self.buf[:idx]
        self.buf = self.buf[idx:]
        return out

    def recv_line(self) -> bytes:
        while b"\n" not in self.buf:
            chunk = self.s.recv(4096)
            if not chunk:
                break
            self.buf += chunk
        idx = self.buf.index(b"\n") + 1
        out = self.buf[:idx]
        self.buf = self.buf[idx:]
        return out

    def send_line(self, data: str):
        self.s.sendall((data + "\n").encode())


# ------------------------------------------------------------
# HNP recovery of lucky = f(flag) mod N
# ------------------------------------------------------------
def recover_lucky(N, A, tickets):
    m = len(tickets)
    S = 1 << 60          # scaling factor
    dim = m + 2
    B = []

    # Rows: N*S * e_i
    for i in range(m):
        row = [0] * dim
        row[i] = N * S
        B.append(row)

    # Row for x: [alpha_i * S ..., 1, 0]
    row = [0] * dim
    for i in range(m):
        alpha = pow(A, i + 1, N)
        row[i] = alpha * S
    row[m] = 1
    B.append(row)

    # Target row: [u_i * S ..., 0, 1]
    row = [0] * dim
    for i, t in enumerate(tickets):
        u = int(Decimal(t) * Decimal(N))
        row[i] = u * S
    row[m + 1] = 1
    B.append(row)

    R = lll_reduce(B)

    def verify(x):
        for i, t in enumerate(tickets[:8]):
            alpha = pow(A, i + 1, N)
            r = (x * alpha) % N
            approx = Decimal(r) / Decimal(N)
            if abs(approx - Decimal(t)) > Decimal("1e-12"):
                return False
        return True

    # Desired vector is (e_i*S, x, -1)
    for row in R:
        if abs(row[-1]) == 1:
            for cand in (row[m] % N, (-row[m]) % N):
                if verify(cand):
                    return cand

    # Fallback: try every row / both signs
    for row in R:
        for cand in (row[m] % N, (-row[m]) % N):
            if verify(cand):
                return cand

    raise RuntimeError("Failed to recover lucky number")


# ------------------------------------------------------------
# Polynomial utilities, low-to-high coefficient order
# ------------------------------------------------------------
def poly_mul(a, b):
    res = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            res[i + j] += x * y
    return res


def poly_pow(f, e):
    res = [1]
    base = f[:]
    while e:
        if e & 1:
            res = poly_mul(res, base)
        base = poly_mul(base, base)
        e >>= 1
    return res


def poly_trim(p):
    while len(p) > 1 and p[-1] == 0:
        p.pop()
    return p


def poly_divmod(a, b):
    a = [Fraction(x) for x in a]
    b = [Fraction(x) for x in b]
    poly_trim(a)
    poly_trim(b)

    if len(b) == 1 and b[0] == 0:
        raise ZeroDivisionError

    q = [Fraction(0)] * max(0, len(a) - len(b) + 1)

    while len(a) >= len(b) and not (len(a) == 1 and a[0] == 0):
        coeff = a[-1] / b[-1]
        deg = len(a) - len(b)
        q[deg] = coeff
        for i in range(len(b)):
            a[deg + i] -= coeff * b[i]
        poly_trim(a)

    return q, a


def poly_gcd(a, b):
    a = [Fraction(x) for x in a]
    b = [Fraction(x) for x in b]
    poly_trim(a)
    poly_trim(b)

    while not (len(b) == 1 and b[0] == 0):
        _, r = poly_divmod(a, b)
        a, b = b, r

    return a


def eval_poly(p, x):
    res = 0
    for c in reversed(p):
        res = res * x + c
    return res


# ------------------------------------------------------------
# Coppersmith univariate small root for monic degree-3 polynomial
# modulo composite N
# ------------------------------------------------------------
def coppersmith_root(N, f, X, m=8):
    """
    f is monic degree-3 polynomial, coefficients low-to-high.
    Finds integer root x0 with 0 <= x0 < X and f(x0) == 0 mod N.
    """
    d = 3
    nrows = m * d + 1
    B = []

    # g_{i,j}(x) = N^(m-i) * x^j * f(x)^i
    for i in range(m):
        fi = poly_pow(f, i)
        mult = pow(N, m - i)
        for j in range(d):
            g = [0] * j + fi
            g = [c * mult for c in g]

            row = [0] * nrows
            for k, c in enumerate(g):
                row[k] = c * (X ** k)
            B.append(row)

    # f(x)^m
    fm = poly_pow(f, m)
    row = [0] * nrows
    for k, c in enumerate(fm):
        row[k] = c * (X ** k)
    B.append(row)

    R = lll_reduce(B)

    threshold = pow(N, m)
    good_polys = []

    for row in R:
        norm2 = sum(v * v for v in row)
        if norm2 * nrows < threshold * threshold:
            h = []
            for k, val in enumerate(row):
                h.append(val // (X ** k))
            good_polys.append(h)

    root = None

    for i in range(len(good_polys)):
        for j in range(i + 1, len(good_polys)):
            g = poly_gcd(good_polys[i], good_polys[j])
            if len(g) == 2:
                a, b = g
                if b != 0:
                    r = -a / b
                    if r.denominator == 1:
                        r = int(r)
                        if 0 <= r < X and eval_poly(f, r) % N == 0:
                            root = r
                            break
        if root is not None:
            break

    if root is None:
        raise RuntimeError("Coppersmith failed to extract root")

    return root


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
def main():
    conn = Conn(HOST, PORT)

    data = conn.recv_until(b"your public key > ").decode()
    print(data)

    N = int(re.search(r"N = (\d+)", data).group(1))
    g = int(re.search(r"g = (\d+)", data).group(1))
    A = int(re.search(r"A = (\d+)", data).group(1))
    f_list = ast.literal_eval(re.search(r"f = (\[.*?\])", data).group(1))

    tickets = []

    for i in range(1, 33):
        # Choose X = g^i mod N, so X^a = A^i mod N
        X = pow(g, i, N)
        conn.send_line(str(X))

        line = conn.recv_line().decode()
        while "ticket =" not in line:
            line += conn.recv_line().decode()

        ticket_str = re.search(r"ticket =\s*([0-9.eE+-]+)", line).group(1)
        tickets.append(Decimal(ticket_str))

        if i < 32:
            conn.recv_until(b"your public key > ")

    print("[*] Recovering lucky...")
    lucky = recover_lucky(N, A, tickets)
    print("[*] lucky =", lucky)

    # lucky = f0 + f1*x + f2*x^2 + f3*x^3 mod N
    # Make polynomial monic:
    c0, c1, c2, c3 = f_list
    inv_c3 = pow(c3, -1, N)

    monic_const = ((c0 - lucky) * inv_c3) % N
    monic_x = (c1 * inv_c3) % N
    monic_x2 = (c2 * inv_c3) % N

    # x^3 + monic_x2*x^2 + monic_x*x + monic_const
    poly = [monic_const, monic_x, monic_x2, 1]

    # Flag length <= 36 bytes => x < 2^288
    X_bound = 1 << 288

    print("[*] Running Coppersmith...")
    m_int = coppersmith_root(N, poly, X_bound, m=8)
    print("[*] m =", m_int)

    flag = m_int.to_bytes((m_int.bit_length() + 7) // 8, "big").decode()
    print("[+] FLAG:", flag)


if __name__ == "__main__":
    main()