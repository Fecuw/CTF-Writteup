
import json
import numpy as np

with open("transcript-2287.json") as f:
    d = json.load(f)

# SARG04 sifting
bits = []

for r in d["photon_records"]:
    pair = d["pair_definitions"][r["announcement_id"]]

    excluded = [
        r["receiver_basis"],
        1 - r["receiver_outcome"]
    ]

    if excluded in pair:
        inferred = pair[1 - pair.index(excluded)]
        bits.append(inferred[1])

print("[+] Conclusive bits:", len(bits))

b = np.array(bits[:256], dtype=int)

# Construct parity-check matrix
H = np.zeros((128, 256), dtype=int)

for i, row in enumerate(d["parity_check_rows"]):
    H[i, row] = 1

# Decode public syndrome
s = np.unpackbits(
    np.frombuffer(
        bytes.fromhex(d["syndrome_hex"]),
        dtype=np.uint8
    )
)

# Syndrome difference
res = (H @ b % 2) ^ s
e = np.zeros(256, dtype=int)

# Greedy bit-flipping decoder
while res.any():
    gain = H.T @ (2 * res - 1)
    j = int(gain.argmax())

    if gain[j] <= 0:
        raise RuntimeError("Decoding stalled")

    e[j] ^= 1
    res ^= H[:, j]

# Recover shared key
key_bits = b ^ e

assert np.array_equal(H @ key_bits % 2, s)

key = np.packbits(key_bits).tobytes().hex()

print("[+] Error positions:", np.where(e)[0])
print("[+] Shared key:", key)
print("NVR{" + key + "}")

