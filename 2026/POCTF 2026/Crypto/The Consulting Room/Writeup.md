# The Consulting Room

AESで暗号化されたカルテ(80byte = IV + 4ブロック)と、パディングが正しいか教えてくれるエンドポイントがある

```
POST /challenges/consulting-room/oracle
{"record": "<hex>"}
→ {"padding": "valid"} / {"padding": "invalid"}
```

はい Padding Oracle Attack

CBC なので、前のブロックを1byteずつ弄って valid になる値を探せば中間値が出て、元の前ブロックとXORすれば平文

```python
for pad in range(1, 17):
    idx = 16 - pad
    crafted = bytearray(16)
    for k in range(idx+1, 16):
        crafted[k] = intermediate[k] ^ pad
    for guess in range(256):
        crafted[idx] = guess
        if is_valid_padding(bytes(crafted), c_target):
            # pad=1 のときはたまたま \x02\x02 とかで通る偽陽性があるので1個前を壊して再確認
            ...
            intermediate[idx] = guess ^ pad
            break
```

ここまではよくあるやつなんだけど、サーバがクソ重い
503 返ってきまくるし、途中で落ちるし

なのでリトライ + バックオフ入れて、ブロック単位とバイト単位で途中経過を保存して再開できるようにした（`padding_oracle-3.py`）

`te.py` で投げ方確認したら、2ブロックだけ送ると 400 で `invalid` 返してくるので、ステータスコードじゃなくて JSON の中身で判定してる

```
[block 1/4] done -> b'POCTF{72.2287.ZC'
...
[block 4/4] done -> b'745TNLDNA}\x06\x06\x06\x06\x06\x06'
plaintext: b'POCTF{72.2287.ZCA2WMH27XKXJX6E.KGP4WP3G33A7DWSDJ745TNLDNA}'
```

1850リクエストくらい　6分かかった　だるい

![alt](./スクリーンショット%202026-11-29%202.54.14.png)

# flag
```
POCTF{72.2287.ZCA2WMH27XKXJX6E.KGP4WP3G33A7DWSDJ745TNLDNA}
```
