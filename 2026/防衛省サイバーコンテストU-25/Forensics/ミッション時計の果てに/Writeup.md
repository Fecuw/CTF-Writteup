# HIMOROGI — Writeup

> 衛星管制システム「ひもろぎ」に紛れ込んだ backdoor を静的解析で暴く問題。
> ミッション時計が上限に達したときだけ動く処理を、到達を待たずに解析し、復元される文字列（FLAG）を報告する。

**FLAG:** `FLAG{predictable_state_breaks_the_key}`

---

## 1. 配布物と概要

- `himorogi` : ELF 64-bit LSB executable, x86-64, **statically linked, stripped**（Windows版と同一ロジック）
- 実行すると衛星の管制画面が表示され、**MISSION CLOCK** が毎秒カウントアップする。
- 問題文より「ミッション時計が上限値に達したときだけ動作する処理」が隠されている。通常運用では到達しない。

```
 TLM-SEQ          : 0xfaa4
 MISSION CLOCK    : 0x00000000054a2fb4
```

---

## 2. カウンタ本体の特定

`MISSION CLOCK` 表示のフォーマット文字列 `0x%016lx`（`0x4780fc`）からコードを辿ると、
カウンタの実体は**レジスタではなくグローバル変数 `0x4a50d8`（.data）**だった。

更新ループ内のインクリメント:

```asm
4017af:  mov   0x4a50d8(%rip),%rax   ; カウンタ load
4017b6:  add   $0x1,%rax             ; +1
4017ba:  mov   %rax,0x4a50d8(%rip)   ; store
4017c1:  mov   0x4a50d8(%rip),%rax
4017c8:  cmp   $0xffffffffffffffff,%rax
4017cc:  jne   0x401740              ; -1 になるまでループ
```

表示時は先頭で `%r12` に読み込まれる（`0x401c1b`）。

---

## 3. backdoor への分岐（肝1）

ループ手前に **ショートカット** がある:

```asm
40172f:  mov   0x4a50d8,%rax         ; ミッション時計
401736:  cmp   $-1,%rax
40173a:  je    0x4017d2              ; == 0xffffffffffffffff なら backdoor へ直行
401740:  [通常ループ本体]            ; それ以外は毎秒ループ
4017d2:  [上限到達時の処理 = 復号ルーチン]
```

→ グローバル `0x4a50d8` を `0xffffffffffffffff` にすれば、2^64 回のループを待たずに処理へ入れる。

`0x4017d2` 以降は、鍵 `0x4a50d0`（TLM-SEQ）を使って `.rodata` の暗号文（`0x47dda0`, 212=0xd4 バイト）を復号し、
スタックバッファ（`r13`）へ平文を書き出して `fwrite` で表示する。

---

## 4. 鍵は「到達時点の TLM-SEQ」（肝2）

ここが本問の核心。単純に時計を上限にしてループを飛ばすと **復号結果が化ける**。

理由：鍵 `0x4a50d0`（TLM-SEQ）は毎 tick 更新され続けるため、
backdoor 到達時の鍵は「初期値を N 回変換した値」になっている。

更新処理（`0x401780`–`0x4017a8`）:

```
f(x) = bit_permute(x) ⊕ K
  ・bit i of x → bit perm[i]   (perm は 0x47de80 の 64 バイト表)
  ・K = 0x3d61108f81f034e3
```

定数:

| 項目 | アドレス | 値 |
|---|---|---|
| TLM-SEQ 初期値 x0 | `0x4a50d0` | `0x1e30cbb2d857f90b` |
| MISSION CLOCK 初期値 C0 | `0x4a50d8` | `0x054a2fb1` |
| XOR 定数 K | — | `0x3d61108f81f034e3` |

適用回数 `N = 0xffffffffffffffff − C0 = 0xfffffffffab5d04e`（≈ 2^64）。

---

## 5. 2^64 回を待たずに最終鍵を求める（肝3）

`f` は **GF(2) 上のアフィン写像** `f(x) = P·x ⊕ K`（P は 64×64 のビット置換行列）。
よって `f^N` は 65 次のアフィン行列の**繰り返し二乗法**で O(log N) で計算できる。

```python
perm=[31,23,48,46,43,37,12,14,57,44,24,4,55,16,8,56,62,27,63,26,25,59,21,17,
      51,39,61,3,41,11,47,33,54,38,58,9,35,7,29,19,34,2,60,0,40,22,50,5,13,32,
      36,30,1,20,18,6,45,10,42,28,52,53,15,49]
K  = 0x3d61108f81f034e3
x0 = 0x1e30cbb2d857f90b
N  = (1<<64)-1 - 0x54a2fb1          # = 0xfffffffffab5d04e

# 線形部 P : 出力 bit perm[i] = 入力 bit i
P=[0]*64
for i in range(64): P[perm[i]] |= (1<<i)
def matvec(M,x):
    y=0
    for j in range(64):
        if bin(M[j]&x).count("1")&1: y|=1<<j
    return y
def matmul(A,B):
    R=[0]*64
    for j in range(64):
        acc=0; a=A[j]; k=0
        while a:
            if a&1: acc^=B[k]
            a>>=1; k+=1
        R[j]=acc
    return R

# アフィン写像 (M,c): y=M*x^c を N 乗（base=f=(P,K), 単位元=(I,0)）
I=[1<<j for j in range(64)]
M,c=I[:],0
bM,bc=P[:],K
n=N
while n:
    if n&1:
        c=matvec(bM,c)^bc; M=matmul(bM,M)       # acc = base ∘ acc
    bc=matvec(bM,bc)^bc; bM=matmul(bM,bM)
    n>>=1
final = matvec(M,x0)^c
print(hex(final))   # => 0x7e32aacd8b4db88f
```

**最終 TLM-SEQ = `0x7e32aacd8b4db88f`**

---

## 6. 復号は angr に黒箱で走らせる

復号ルーチンの中身を手で解く必要はない。
正しい鍵を `0x4a50d0` に注入し、`0x4017d2`→`0x4018fa`（復号ループ終了）まで実行してバッファを読む。

```python
import angr, logging
logging.getLogger('angr').setLevel('ERROR')

proj = angr.Project("./himorogi", auto_load_libs=False)
proj.hook(0x40b490, angr.SIM_PROCEDURES['stubs']['ReturnUnconstrained']())  # バナー puts を潰す

DECODE, DONE = 0x4017d2, 0x4018fa
state = proj.factory.blank_state(addr=DECODE,
        add_options={angr.options.ZERO_FILL_UNCONSTRAINED_MEMORY,
                     angr.options.ZERO_FILL_UNCONSTRAINED_REGISTERS})
state.mem[0x4a50d0].uint64_t = 0x7e32aacd8b4db88f    # 到達時点の TLM-SEQ を注入

simgr = proj.factory.simulation_manager(state)
simgr.explore(find=DONE)
s = simgr.found[0]
data = s.solver.eval(s.memory.load(s.regs.r13, 0xd4), cast_to=bytes)
print(data.split(b"\x00")[0].decode())
```

### ハマりどころ
- **鍵が初期値のまま** → 化ける（§4,5 が必要）。
- blank_state の未初期化レジスタ（`cc_ndep`）がシンボリック埋めされる
  → `ZERO_FILL_UNCONSTRAINED_{MEMORY,REGISTERS}` を付けて解消。

---

## 7. 復号結果

```
>> 受信指令 [優先度: 最上位]
>>   1. 全送信系を停止せよ
>>   2. 地上局認証鍵を消去せよ
>>   3. 姿勢制御を無効化せよ
>> 認証符号: FLAG{predictable_state_breaks_the_key}
```

backdoor は「全送信停止・認証鍵消去・姿勢制御無効化」を指令する破壊コマンドだった。

---

## 8. まとめ

- 時計上限で発火する処理への分岐は `cmp $-1` のショートカットで強制できる。
- だが鍵（TLM-SEQ）は決定論的に前進する状態量で、到達時点の値でないと復号できない。
- その状態遷移が **GF(2) アフィン写像＝予測可能** なので、2^64 回を待たず行列累乗で一撃。
- フラグの `predictable_state_breaks_the_key` はまさにこの構図を指している。

**FLAG{predictable_state_breaks_the_key}**
