from sage.all import Matrix, ZZ

def solve():
    with open("output.txt", "r") as f:
        ys = [int(line.strip()) for line in f if line.strip()]

    n = len(ys)
    x0 = ys[0]

    # Lattice basis:
    # row0 = [1, x1, x2, ..., x_{n-1}]
    # row_i = [0, ..., -x0 at column i, ..., 0]
    rows = []
    rows.append([1] + ys[1:])

    for i in range(1, n):
        r = [0] * n
        r[i] = -x0
        rows.append(r)

    M = Matrix(ZZ, rows)
    L = M.LLL()

    for v in L.rows():
        if v[0] == 0:
            continue

        b0 = abs(int(v[0]))
        if b0 == 0:
            continue

        # Since c0 < 2^128 < b0, c0 = x0 mod b0
        c0 = x0 % b0
        if c0 >= (1 << 128):
            continue

        a = (x0 - c0) // b0
        if a <= 0:
            continue

        # Verify: every y_i mod a should be the small error c_i
        ok = True
        for y in ys:
            if y % a >= (1 << 128):
                ok = False
                break

        if ok:
            flag = a.to_bytes((a.bit_length() + 7) // 8, "big")
            if b"shellmates{" in flag:
                print(flag.decode())
                return

    print("Flag not found")

if __name__ == "__main__":
    solve()