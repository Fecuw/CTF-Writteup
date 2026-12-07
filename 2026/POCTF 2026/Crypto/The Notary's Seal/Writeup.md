# The Notary's Seal

RSA で e = 3

「The notary is not a careful notary.」とか言ってるし、まあパディング無しで m^3 < n なんでしょ

n が 2048bit くらいあって c が明らかに n より小さいので、mod 取られてない
c の3乗根取るだけ

```python
from sympy import integer_nthroot
from Crypto.Util.number import long_to_bytes

c = 0x7e74fc33f9ee...ab2e65

m, exact = integer_nthroot(c, 3)
print(long_to_bytes(int(m)).decode())
```

そのままflag出てきた

# flag
```
POCTF{75.2287.JKNIVFCMC4PVIVLL.2KASEUXRRWWZY4W6BA2FZNUPL3}
```
