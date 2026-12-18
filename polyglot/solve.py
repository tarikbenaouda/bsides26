import base64

tok = "nutqzd7j5qe5xpii"   # change if you reconnect

src = f"""x = 1 // 1 or '''
// 1 rescue nil
//; puts "{tok*2}"; STDOUT.flush; exit!
console.log("{tok.upper()}"); process.exit()
//; '; echo {len(tok)}; exit
//''' ; print("{tok[::-1]}")
"""

print(base64.b64encode(src.encode()).decode())