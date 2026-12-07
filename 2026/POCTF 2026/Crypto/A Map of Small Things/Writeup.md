# A Map of Small Things

楕円曲線で `Q = K·G` の K を求めろ　つまりECDLP

```
p = 17759930830448937043
a = 1, b = 0     # y^2 = x^3 + x
G = (2, 2130375071143573863)
Q = (16647407186595411614, 8252629392229455033)
```

p が 64bit しかない　ちっちゃ

しかも `y^2 = x^3 + x` で p ≡ 3 (mod 4) なので超特異曲線、位数が p+1 になるやつ
位数が細かく割れるならPohlig-Hellmanで終わり

sage に丸投げ

```python
p = 17759930830448937043
E = EllipticCurve(GF(p), [1, 0])
G = E(2, 2130375071143573863)
Q = E(16647407186595411614, 8252629392229455033)

n = G.order()
print(factor(n))
K = discrete_log(Q, G, ord=n, operation='+')
print(K)
```

```
K = 15821181201035387511
```

投げたら通った

# flag
```
POCTF{73.2287.B3476KVY4XW2VQMG.6JFFUAPCPO3QFBBYKBD7QSLGEV}
```
