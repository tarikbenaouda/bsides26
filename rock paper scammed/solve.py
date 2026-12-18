import requests, random, sys

BASE = "https://warmup-rock-paper-scammed.challenges.bsides.shellmates.club"   # replace with challenge URL
s = requests.Session()
moves = ["rock", "paper", "scissors"]

while True:
    move = random.choice(moves)
    r = s.post(f"{BASE}/api/play", json={"move": move}, timeout=10)
    data = r.json()

    print(data.get("result"), data.get("streak"), data.get("line"))

    if data.get("flag"):
        print("FLAG:", data["flag"])
        sys.exit(0)

    # A non-win breaks the streak; restart to be safe
    if data.get("result") != "win":
        s.post(f"{BASE}/api/restart", timeout=10)