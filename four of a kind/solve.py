#!/usr/bin/env python3
"""
Solve: find x0,x1,x2,x3 such that H(x0)^H(x1)^H(x2)^H(x3) == 0
where H(x) = first 8 bytes of sha256(salt + x).

Uses:
  - Incremental SHA-256 (state after salt is cached)
  - Wagner's 4-sum / generalized-birthday over GF(2)^64
"""
from pwn import *
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import struct

context.log_level = 'info'
HOST, PORT = 'crypto-four-of-a-kind.challenges.bsides.shellmates.club', 11103


def H(salt, x):
    return int.from_bytes(sha256(salt + x).digest()[:8], 'big')


def gen_list(salt, start_counter, count):
    """Generate `count` hashes of struct.pack('>Q', start_counter + i),
       reusing the SHA-256 state after salt (this is the 'recalculate state' trick)."""
    base = sha256()
    base.update(salt)                       # state right after salt, before padding
    hashes = np.empty(count, dtype=np.uint64)
    for i in range(count):
        h = base.copy()                     # copy intermediate state
        h.update(struct.pack('>Q', start_counter + i))
        hashes[i] = int.from_bytes(h.digest()[:8], 'big')
    return hashes


def gen_all(salt, M):
    with ThreadPoolExecutor(max_workers=4) as ex:      # hashlib releases GIL
        futs = [ex.submit(gen_list, salt, k * M, M) for k in range(4)]
        return [f.result() for f in futs]


def join_pair(La, Lb, M, b1):
    """
    Wagner round-1 join: return all (xor, i_a, i_b) where
       low b1 bits of (La[i_a] ^ Lb[i_b]) == 0.
    Fully vectorised with numpy.
    """
    mask = np.uint64((1 << b1) - 1)

    Lb_low = Lb & mask
    order = np.argsort(Lb_low)                       # sort Lb by low bits
    Lb_low_s = Lb_low[order]
    Lb_h_s = Lb[order]
    Lb_j_s = order.astype(np.uint32)

    La_low = La & mask
    starts = np.searchsorted(Lb_low_s, La_low, side='left')
    ends   = np.searchsorted(Lb_low_s, La_low, side='right')

    lens = ends - starts
    total = int(lens.sum())
    log.info(f"join total = {total}")

    # Build ragged index arrays vectorised
    i_a        = np.repeat(np.arange(M, dtype=np.uint32), lens)
    offsets    = np.cumsum(lens) - lens
    j_local    = np.arange(total, dtype=np.int64) - np.repeat(offsets, lens)
    j_sorted   = np.repeat(starts, lens) + j_local

    i_b = Lb_j_s[j_sorted]
    xor = La[i_a] ^ Lb_h_s[j_sorted]
    return xor, i_a, i_b


def attempt(M=2**21, b1=20):
    r = remote(HOST, PORT)
    line = r.recvline().decode()
    salt_hex = line.split('= ')[1].strip()
    salt = bytes.fromhex(salt_hex)
    log.info(f"salt = {salt_hex}")

    log.info(f"generating 4 x {M} hashes...")
    L0, L1, L2, L3 = gen_all(salt, M)
    log.info("hashes generated")

    log.info("level-1 join (L0,L1)...")
    A_xor, A_i0, A_i1 = join_pair(L0, L1, M, b1)

    log.info("level-1 join (L2,L3)...")
    B_xor, B_i2, B_i3 = join_pair(L2, L3, M, b1)

    log.info("sorting A and searching B ...")
    order_A   = np.argsort(A_xor)
    A_xor_s   = A_xor[order_A]
    A_i0_s    = A_i0[order_A]
    A_i1_s    = A_i1[order_A]

    positions = np.searchsorted(A_xor_s, B_xor, side='left')
    valid     = positions < len(A_xor_s)
    pos_c     = np.where(valid, positions, 0)
    matches   = valid & (A_xor_s[pos_c] == B_xor)
    midx      = np.where(matches)[0]
    log.info(f"{len(midx)} candidate solutions")

    sol = None
    for k in midx:
        p  = positions[k]
        i0 = int(A_i0_s[p]); i1 = int(A_i1_s[p])
        i2 = int(B_i2[k]);  i3 = int(B_i3[k])
        inputs = [struct.pack('>Q', 0 * M + i0),
                  struct.pack('>Q', 1 * M + i1),
                  struct.pack('>Q', 2 * M + i2),
                  struct.pack('>Q', 3 * M + i3)]
        hs = [H(salt, x) for x in inputs]
        if len(set(hs)) == 4 and (hs[0] ^ hs[1] ^ hs[2] ^ hs[3]) == 0:
            sol = inputs
            break

    if sol is None:
        r.close()
        return False

    for x in sol:
        r.sendlineafter(b'> ', x.hex().encode())
    print(r.recvline().decode())
    r.close()
    return True


def main():
    for i in range(4):
        log.info(f"=== attempt {i+1} ===")
        try:
            if attempt():
                return
        except Exception as e:
            log.error(f"attempt failed: {e}")
    log.failure("all attempts failed")


if __name__ == '__main__':
    main()