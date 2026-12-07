# The Cipher in the Stars

量子鍵配送の盗聴ログ `transcript-2287.json` が渡される

「基底じゃなくて状態のペアを公開する」って書いてあるので BB84 じゃなくて SARG04

SARG04 の sifting はざっくり
- 送信側は送った状態を含む2状態のペアを公開する
- 受信側は自分の基底と測定結果から、ペアのうち片方を否定できたら確定

つまり受信側の (基底, 1-結果) がペアに入ってたら、もう片方が送られた状態　そのビットを拾う

```python
bits = []
for r in d["photon_records"]:
    pair = d["pair_definitions"][r["announcement_id"]]
    excluded = [r["receiver_basis"], 1 - r["receiver_outcome"]]
    if excluded in pair:
        inferred = pair[1 - pair.index(excluded)]
        bits.append(inferred[1])
```

これで受信側の生鍵が出る　先頭256bit使う

で、ノイズありなので誤り訂正で公開されてる parity check 行列 H とシンドローム s を使う
`H·key = s` になるように受信側のビットを直す

H·b と s の差分から、一番効いてるビットを貪欲にひっくり返していくだけ（bit flipping）

```python
res = (H @ b % 2) ^ s
e = np.zeros(256, dtype=int)
while res.any():
    gain = H.T @ (2*res - 1)
    j = int(gain.argmax())
    e[j] ^= 1
    res ^= H[:, j]

key_bits = b ^ e
assert np.array_equal(H @ key_bits % 2, s)
print(np.packbits(key_bits).tobytes().hex())
```

```
213d635a44c3e0d50638a715ac71102ee793526de109a919fabf658034a47aab
```

hex のまま投げたら Correct

![alt](./スクリーンショット%202026-11-29%202.09.40.png)

# flag
```
213d635a44c3e0d50638a715ac71102ee793526de109a919fabf658034a47aab
```
