#!/usr/bin/env python3
import socket
import re
import ast
from hashlib import sha256

from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from Crypto.Util.number import long_to_bytes

# ---------- LLL backend ----------
try:
    from sage.all import matrix, ZZ

    def lll_reduce(rows):
        B = matrix(ZZ, rows)
        B = B.LLL()
        return [[int(x) for x in r] for r in B.rows()]

except ImportError:
    from fpylll import IntegerMatrix, LLL

    def lll_reduce(rows):
        n = len(rows)
        m = len(rows[0])
        A = IntegerMatrix(n, m)
        for i in range(n):
            for j in range(m):
                A[i, j] = int(rows[i][j])
        LLL.reduction(A)
        return [[int(A[i, j]) for j in range(m)] for i in range(n)]


HOST = "crypto-the-rains-of-castamere.challenges.bsides.shellmates.club"
PORT = 11102

def recv_until(s, token=b"> "):
    data = b""
    while not data.endswith(token):
        chunk = s.recv(4096)
        if not chunk:
            break
        data += chunk
    return data


# ---------- connect and get data ----------
s = socket.create_connection((HOST, PORT))
recv_until(s)                    # initial menu

s.sendall(b"1\n")
resp = recv_until(s)

mod = int(re.search(rb"mod = (\d+)", resp).group(1))
M = ast.literal_eval(
    re.search(rb"M = (\[\[.*?\]\])", resp, re.S).group(1).decode()
)
ct_hex = re.search(rb"ciphertext = ([0-9a-fA-F]+)", resp).group(1).decode()
ct = bytes.fromhex(ct_hex)

hints = []
for _ in range(5):
    s.sendall(b"2\n")
    resp = recv_until(s)
    a = ast.literal_eval(
        re.search(rb"a = (\[[^\]]*\])", resp).group(1).decode()
    )
    h = int(re.search(rb"hint = (\d+)", resp).group(1))
    hints.append((a, h))

s.sendall(b"3\n")


# ---------- attack ----------
D = [43, 52, 61, 70]
C = 1 << 31          # lower hidden bits
SCALE2 = pow(2, 37, mod)   # inverse of 2^90 modulo 2^127-1


def try_decrypt(W):
    if not all(0 <= W[j] < (1 << D[j]) for j in range(4)):
        return None

    secret = sum(W[i] << sum(D[:i]) for i in range(4))
    key = sha256(long_to_bytes(secret)).digest()

    pt = AES.new(key, AES.MODE_ECB).decrypt(ct)
    try:
        pt = unpad(pt, 16)
    except ValueError:
        return None
    return pt


def attempt(eq_scale, embed):
    # c_i = a_i * M, so a_i * T = c_i * W
    c = []
    for a, _ in hints:
        cv = []
        for j in range(4):
            cv.append(sum(a[k] * M[k][j] for k in range(4)) % mod)
        c.append(cv)

    scales = [1 << (70 - D[j]) for j in range(4)]

    # Lattice dimension: 4 equations + 4 W-coordinates + 1 embedding
    rows = []

    # modulus rows
    for i in range(4):
        row = [0] * 9
        row[i] = mod * eq_scale
        rows.append(row)

    # W rows
    for j in range(4):
        row = [0] * 9
        for i in range(4):
            cd = (c[i + 1][j] - c[0][j]) % mod
            S = (cd * SCALE2) % mod
            row[i] = S * eq_scale
        row[4 + j] = scales[j]
        rows.append(row)

    # target row: K_i = (h_{i+1} - h_0) * 2^31 * 2^37 mod p
    K = []
    for i in range(4):
        hd = hints[i + 1][1] - hints[0][1]
        Ki = ((hd % mod) * C % mod) * SCALE2 % mod
        K.append(Ki * eq_scale)

    row = [0] * 9
    for i in range(4):
        row[i] = K[i]
    row[8] = embed
    rows.append(row)

    red = lll_reduce(rows)

    for v in red:
        last = v[8]
        if last == 0 or last % embed != 0:
            continue

        coeff = last // embed
        if abs(coeff) > 3:
            continue

        W = []
        ok = True
        for j in range(4):
            if v[4 + j] % scales[j] != 0:
                ok = False
                break
            w_coeff = v[4 + j] // scales[j]
            W.append(-coeff * w_coeff)

        if not ok:
            continue

        pt = try_decrypt(W)
        if pt is not None:
            return pt

    return None


flag = None

for eq_scale in [1, 2, 4, 8, 16]:
    for embed in [1 << 68, 1 << 69, 1 << 70, 1 << 71]:
        flag = attempt(eq_scale, embed)
        if flag is not None:
            break
    if flag is not None:
        break

if flag is None:
    print("[-] Failed to recover flag")
else:
    print("[+] Flag:", flag.decode(errors="replace"))