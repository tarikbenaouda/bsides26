from Crypto.Util.number import long_to_bytes

# Read output.txt
data = {}

with open("dist/output.txt", "r") as f:
    for line in f:
        key, value = line.strip().split(" = ")
        data[key] = int(value)

r = data["r"]
s1 = data["s1"]
s2 = data["s2"]
z1 = data["z1"]
z2 = data["z2"]
n = data["n"]

# Recover the reused nonce
k = ((z1 - z2) * pow(s1 - s2, -1, n)) % n

# Recover the private key
d = ((s1 * k - z1) * pow(r, -1, n)) % n

# Recover the flag
flag = long_to_bytes(d)

print("[+] Recovered nonce k:", hex(k))
print("[+] Recovered private key d:", hex(d))
print("[+] Flag:", flag.decode(errors="replace"))

# Verify the recovered key
assert (s1 * k - z1 - r * d) % n == 0
assert (s2 * k - z2 - r * d) % n == 0

print("[+] Signature equations verified!")
