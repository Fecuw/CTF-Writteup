# Signal and Noise

LWE

```
n = 15, m = 30, q = 1601, B = 3
b = A·s + e (mod q)
s, e ∈ {-3, ..., 3}
```

次元15で誤差も秘密も ±3 とかいう雑魚パラメータ
こんなん格子に入れたら一瞬

s, e が両方小さいので埋め込み法でいく

```
L = [ I_n   A^T   0 ]
    [ 0     q·I_m 0 ]
    [ 0     b     1 ]
```

(s, -e, -1) みたいな短いベクトルが入ってるので LLL して、最後が ±1 かつ全部 |x| ≤ 3 のやつを探す

```python
A = Matrix(ZZ, A)
b = vector(ZZ, b)
L = block_matrix(ZZ, [
    [identity_matrix(ZZ, n), A.T, zero_matrix(ZZ, n, 1)],
    [zero_matrix(ZZ, m, n), q * identity_matrix(ZZ, m), zero_matrix(ZZ, m, 1)],
    [zero_matrix(ZZ, 1, n), matrix(ZZ, [list(b)]), matrix(ZZ, [[1]])]
])

for v in L.LLL().rows():
    if abs(v[-1]) != 1:
        continue
    if v[-1] == 1:
        v = -v
    s = vector(ZZ, v[:n])
    if any(abs(x) > B for x in s):
        continue
    e = vector(ZZ, [(x + q//2) % q - q//2 for x in b - A*s])
    if all(abs(x) <= B for x in e):
        print(list(s))
        break
```

```
[3, -3, -2, 3, -3, -3, 3, -3, 3, -2, -3, 1, 3, -2, -3]
```

JSONで投げたら通った

![alt](./スクリーンショット%202026-11-29%203.26.24.png)

# flag
```
POCTF{76.2287.3XW5KNDMEBJYU6AI.H4WCIKIGLSXYRAPFZXLBN73YCR}
```
