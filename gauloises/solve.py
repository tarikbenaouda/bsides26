#!/usr/bin/env python3
import socket
import re
import ast
import sys
import time

B = 1 << 32
MASK = B - 1
INV17 = pow(17, -1, B)

# inverse tables for odd bytes and odd 16-bit numbers
INV8 = [0] * 256
for x in range(1, 256, 2):
    INV8[x] = pow(x, -1, 256)

INV16 = [0] * 65536
for x in range(1, 65536, 2):
    INV16[x] = pow(x, -1, 65536)

sys.setrecursionlimit(10000)


def solve_limb(i, kp, kq, cp, cq, p_low, q_low, n, w):
    """
    Find all full 32-bit limb solutions (P_i, Q_i, D_i, E_i) for position i,
    given previous carries and lower limbs.
    """

    if i == 0:
        n0 = n & MASK
        n0_8 = n0 & 0xff
        n0_16 = n0 & 0xffff

        # Stage A: low 8 bits of P0 are odd. Check w mod 2^5.
        statesA = []
        for P8 in range(1, 256, 2):
            Q8 = (n0_8 * INV8[P8]) & 0xff
            D8 = ((kp * P8 - cp) * INV17) & 0xff
            E8 = ((kq * Q8 - cq) * INV17) & 0xff

            a = (P8 ^ (D8 >> 3)) & 0x1f
            c = (P8 & Q8) & 0x1f
            if ((a + c) & 0x1f) != (w & 0x1f):
                continue
            statesA.append((P8, Q8))

        # Stage B: next 8 bits. Check w mod 2^13.
        statesB = []
        for P8, Q8 in statesA:
            for hi8 in range(256):
                P16 = P8 | (hi8 << 8)
                Q16 = (n0_16 * INV16[P16]) & 0xffff
                D16 = ((kp * P16 - cp) * INV17) & 0xffff
                E16 = ((kq * Q16 - cq) * INV17) & 0xffff

                a = (P16 ^ (D16 >> 3)) & 0x1fff
                b = ((Q16 ^ E16) & 0x1f) << 8
                c = (P16 & Q16) & 0x1fff
                if ((a + b + c) & 0x1fff) != (w & 0x1fff):
                    continue

                diff = (n0 - P16 * Q16) & MASK
                T0 = (diff >> 16) & 0xffff
                invP = INV16[P16]
                statesB.append((P16, Q16, D16, E16, T0, invP))

        # Stage C: bits 16..18. Check w mod 2^16.
        statesC = []
        for P16, Q16, D16, E16, T0, invP in statesB:
            for hi3 in range(8):
                P19 = P16 | (hi3 << 16)
                D19 = ((kp * P19 - cp) * INV17) & ((1 << 19) - 1)

                a = (P16 ^ (D19 >> 3)) & 0xffff
                b = ((Q16 ^ E16) << 8) & 0xffff
                c = (P16 & Q16) & 0xffff
                if ((a + b + c) & 0xffff) != (w & 0xffff):
                    continue
                statesC.append((P19, Q16, D19, E16, T0, invP, P16))

        # Stage D: bits 19..26. Check w mod 2^24.
        statesD = []
        for P19, Q16, D19, E16, T0, invP, P16 in statesC:
            for hi8 in range(256):
                P27 = P19 | (hi8 << 19)
                P24 = P27 & 0xffffff
                D27 = ((kp * P27 - cp) * INV17) & ((1 << 27) - 1)

                x8 = (P24 >> 16) & 0xff
                y8 = (((T0 & 0xff) - (Q16 & 0xff) * x8) * INV8[P16 & 0xff]) & 0xff
                Q24 = Q16 | (y8 << 16)

                a = (P24 ^ (D27 >> 3)) & 0xffffff
                b = ((Q16 ^ E16) << 8) & 0xffffff
                c = (P24 & Q24) & 0xffffff
                if ((a + b + c) & 0xffffff) != (w & 0xffffff):
                    continue
                statesD.append((P27, Q16, D27, E16, T0, invP, P16, Q24))

        # Stage E: remaining 5 bits. Check full leakage.
        sols = []
        for P27, Q16, D27, E16, T0, invP, P16, Q24 in statesD:
            for hi5 in range(32):
                P32 = P27 | (hi5 << 27)
                x = P32 >> 16
                y = ((T0 - Q16 * x) * invP) & 0xffff
                Q32 = Q16 | (y << 16)

                D32 = ((kp * P32 - cp) * INV17) & MASK
                E32 = ((kq * Q32 - cq) * INV17) & MASK

                if ((P32 ^ (D32 >> 3)) + ((Q32 ^ E32) << 8) + (P32 & Q32)) != w:
                    continue
                sols.append((P32, Q32, D32, E32))
        return sols

    # i >= 1
    pl = p_low & MASK
    ql = q_low & MASK
    T = (((n - p_low * q_low) >> (32 * i)) & MASK)

    invpl = pow(pl, -1, B)
    const = (T * invpl) & MASK
    coef = (-ql * invpl) & MASK

    const8 = const & 0xff
    coef8 = coef & 0xff
    const16 = const & 0xffff
    coef16 = coef & 0xffff
    const24 = const & 0xffffff
    coef24 = coef & 0xffffff

    # Stage A
    statesA = []
    for P8 in range(256):
        Q8 = (const8 + coef8 * P8) & 0xff
        D8 = ((kp * P8 - cp) * INV17) & 0xff
        E8 = ((kq * Q8 - cq) * INV17) & 0xff

        a = (P8 ^ (D8 >> 3)) & 0x1f
        c = (P8 & Q8) & 0x1f
        if ((a + c) & 0x1f) != (w & 0x1f):
            continue
        statesA.append((P8, Q8))

    # Stage B
    statesB = []
    for P8, Q8 in statesA:
        for hi8 in range(256):
            P16 = P8 | (hi8 << 8)
            Q16 = (const16 + coef16 * P16) & 0xffff
            D16 = ((kp * P16 - cp) * INV17) & 0xffff
            E16 = ((kq * Q16 - cq) * INV17) & 0xffff

            a = (P16 ^ (D16 >> 3)) & 0x1fff
            b = ((Q16 ^ E16) & 0x1f) << 8
            c = (P16 & Q16) & 0x1fff
            if ((a + b + c) & 0x1fff) != (w & 0x1fff):
                continue
            statesB.append((P16, Q16, D16, E16))

    # Stage C
    statesC = []
    for P16, Q16, D16, E16 in statesB:
        for hi3 in range(8):
            P19 = P16 | (hi3 << 16)
            D19 = ((kp * P19 - cp) * INV17) & ((1 << 19) - 1)

            a = (P16 ^ (D19 >> 3)) & 0xffff
            b = ((Q16 ^ E16) << 8) & 0xffff
            c = (P16 & Q16) & 0xffff
            if ((a + b + c) & 0xffff) != (w & 0xffff):
                continue
            statesC.append((P19, Q16, D19, E16, P16))

    # Stage D
    statesD = []
    for P19, Q16, D19, E16, P16 in statesC:
        for hi8 in range(256):
            P27 = P19 | (hi8 << 19)
            P24 = P27 & 0xffffff
            D27 = ((kp * P27 - cp) * INV17) & ((1 << 27) - 1)
            Q24 = (const24 + coef24 * P24) & 0xffffff

            a = (P24 ^ (D27 >> 3)) & 0xffffff
            b = ((Q16 ^ E16) << 8) & 0xffffff
            c = (P24 & Q24) & 0xffffff
            if ((a + b + c) & 0xffffff) != (w & 0xffffff):
                continue
            statesD.append((P27, Q16, D27, E16, P16))

    # Stage E
    sols = []
    for P27, Q16, D27, E16, P16 in statesD:
        for hi5 in range(32):
            P32 = P27 | (hi5 << 27)
            Q32 = (const + coef * P32) & MASK
            D32 = ((kp * P32 - cp) * INV17) & MASK
            E32 = ((kq * Q32 - cq) * INV17) & MASK

            if ((P32 ^ (D32 >> 3)) + ((Q32 ^ E32) << 8) + (P32 & Q32)) != w:
                continue

            # On the final limb, enforce the exact equality carry = 0.
            if i == 15:
                if 17 * D32 + cp - kp * P32 != 0:
                    continue
                if 17 * E32 + cq - kq * Q32 != 0:
                    continue

            sols.append((P32, Q32, D32, E32))
    return sols


def dfs(i, p_low, q_low, cp, cq, kp, kq, n, w):
    if i == 16:
        if cp != 0 or cq != 0:
            return None
        if p_low * q_low != n:
            return None
        return p_low, q_low

    sols = solve_limb(i, kp, kq, cp, cq, p_low, q_low, n, w[i])
    shift = 32 * i

    for P, Q, D, E in sols:
        cp2 = (17 * D + cp - kp * P) // B
        cq2 = (17 * E + cq - kq * Q) // B

        res = dfs(
            i + 1,
            p_low + (P << shift),
            q_low + (Q << shift),
            cp2,
            cq2,
            kp,
            kq,
            n,
            w,
        )
        if res is not None:
            return res

    return None


def recover(n, w):
    n17 = n % 17

    # k -> (1 - k^{-1}) mod 17
    res_to_k = {}
    for k in range(1, 17):
        r = (1 - pow(k, -1, 17)) % 17
        res_to_k[r] = k

    candidates = []
    for kp in range(1, 17):
        rp = (1 - pow(kp, -1, 17)) % 17
        if rp == 0:
            continue
        rq = (n17 * pow(rp, -1, 17)) % 17
        kq = res_to_k.get(rq)
        if kq is not None:
            candidates.append((kp, kq))

    for kp, kq in candidates:
        res = dfs(0, 0, 0, kp - 1, kq - 1, kp, kq, n, w)
        if res is not None:
            p, q = res
            if p * q == n:
                return p, q

    return None


def recv_until(sock, marker, timeout=10):
    sock.settimeout(timeout)
    data = b""
    while marker not in data:
        chunk = sock.recv(4096)
        if not chunk:
            break
        data += chunk
    return data


def recv_all(sock, timeout=5):
    sock.settimeout(timeout)
    data = b""
    while True:
        try:
            chunk = sock.recv(4096)
            if not chunk:
                break
            data += chunk
        except socket.timeout:
            break
    return data


def main():
    host = "crypto-gauloises.challenges.bsides.shellmates.club"
    port = 11104

    sock = socket.create_connection((host, port), timeout=10)
    data = recv_until(sock, b"p = ")

    m = re.search(rb"n\s*=\s*(\d+)", data)
    n = int(m.group(1))

    m = re.search(rb"w\s*=\s*(\[[^\]]*\])", data)
    w = ast.literal_eval(m.group(1).decode())

    t0 = time.time()
    res = recover(n, w)
    if res is None:
        print("recovery failed")
        return
    p, q = res
    assert p * q == n
    # print(f"recovered in {time.time() - t0:.3f}s", file=sys.stderr)

    sock.sendall(str(p).encode() + b"\n")
    recv_until(sock, b"q = ")
    sock.sendall(str(q).encode() + b"\n")

    out = recv_all(sock)
    print(out.decode(errors="ignore"))


if __name__ == "__main__":
    main()