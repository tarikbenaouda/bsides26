import re
import math

with open("dist/output.txt", "r") as f:
    data = f.read()

# Extract A, S, den from:
# k*x = (A + sqrt(S)) / den
m = re.search(r"\(\s*(\d+)\s*\+\s*sqrt\(\s*(\d+)\s*\)\s*\)\s*/\s*(\d+)", data)
if not m:
    nums = re.findall(r"\d+", data)
    A, S, den = map(int, nums[-3:])
else:
    A = int(m.group(1))
    S = int(m.group(2))
    den = int(m.group(3))

q = den // 2
assert den % 2 == 0

# k is in [2^19, 2^20)
found = None
for k in range(1 << 19, 1 << 20):
    if A % k != 0:
        continue

    kk = k * k
    if S % kk != 0:
        continue

    a = A // k                  # a = p - Q
    D = S // kk                 # D = a^2 + 4*P*q

    num = D - a * a
    if num % (4 * q) != 0:
        continue

    P = num // (4 * q)
    if P <= 0:
        continue

    # Determinant is p*Q - P*q = +/-1
    # p = Q + a, so Q^2 + aQ - Pq = +/-1
    for s in (1, -1):
        disc = D + 4 * s
        t = math.isqrt(disc)
        if t * t != disc:
            continue
        if (t - a) % 2 != 0:
            continue

        Q = (t - a) // 2
        if Q < 0:
            continue

        p = a + Q
        if p * Q - P * q != s:
            continue

        found = (k, p, P, q, Q)
        break

    if found:
        break

if not found:
    raise SystemExit("Could not recover k / convergents")

k, p, P, q, Q = found

# Invert the continued-fraction recurrence to recover the flag bytes.
bytes_rev = []
while P != 0:
    b = p // P

    p_prev = P
    q_prev = Q
    P_prev = p - b * P
    Q_prev = q - b * Q

    bytes_rev.append(b)

    p, P, q, Q = p_prev, P_prev, q_prev, Q_prev

flag = bytes(reversed(bytes_rev))
print(flag.decode())