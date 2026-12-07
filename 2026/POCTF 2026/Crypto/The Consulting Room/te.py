import requests

URL = "https://pointeroverflowctf.com/challenges/consulting-room/oracle"
TOKEN = "NCMtKEMaC6u6RpHSGBMXqkc3JPVe21kg"

session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
})

original_hex = "1ce0201d6da0b089b61a46a071f7c6587a462cf98ae09717b7f7fadf5abb3ef65046a721d7140b208d0f26aecdd27a9fd0e7334a3ca2ca90dc429be9a641d9b68e39a0d0c4316abf68456555713261f0"
original = bytes.fromhex(original_hex)

def probe(name, record_bytes):
    r = session.post(URL, json={"record": record_bytes.hex()}, timeout=10)
    print(f"--- {name} ---")
    print("status:", r.status_code)
    print("body:  ", r.text)

# 1. オリジナルの全体(5ブロック)をそのまま送る → 本来 valid になるはず
probe("full original (5 blocks)", original)

# 2. 先頭2ブロックだけ(IV+block1)を送る → これが400になっているはず
probe("first 2 blocks only", original[:32])

# 3. 末尾2ブロックだけ(block3+block4)を送る
probe("last 2 blocks only", original[-32:])

# 4. 3ブロック(IV+block1+block2)を送る
probe("first 3 blocks", original[:48])
